# -*- coding: utf-8 -*-
"""
Created on Tue Mar 26 11:02:12 2024

@author: 221135
"""
 
import pandas as pd
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings

def definir_prioridade(nivel="NORMAL"):
    p = psutil.Process(os.getpid())
    if nivel == "ALTA":
        p.nice(psutil.HIGH_PRIORITY_CLASS)
    elif nivel == "BAIXA":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        
definir_prioridade("ALTA")

os.environ['CURL_CA_BUNDLE'] = ''

base_path = Path(__file__).resolve().parent.parent

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True) 

from _utils.sharepoint_connector import ConectorSharePoint
sp_crefisa = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_CREFISA'),
    client_secret=os.getenv('CLIENT_SECRET_CREFISA'),
    tenant_id=os.getenv('TENANT_ID_CREFISA'),
    host=os.getenv('SHAREPOINT_HOST_CREFISA'),
    site_path=os.getenv('SITE_PATH_CREFISA')
)
sp_fam = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    host=os.getenv('SHAREPOINT_HOST_FAM'),
    site_path=os.getenv('SITE_PATH_FAM')
)

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_FAM')
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

# Validação estrita: O script aborta caso falte alguma credencial de banco
if not all([server, database, username, password]):
    raise SystemExit("Erro: Faltam variáveis de ambiente do banco de dados. Verifique o arquivo .env.")

# Montagem da string de conexão (ODBC Driver 17)
# Montagem da string de conexão (ODBC Driver 17)
conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}"

def processar_etl():
    try:
        # Abre a conexão com o banco
        with pyodbc.connect(conn_str, timeout=60) as conn:
            
            # PARTE 1: Execução das SPs de Preparação (Apenas se precisar descomentar)
            with conn.cursor() as cursor:
                cursor.execute(f"EXEC {database}..SP_GI_STATUS_JUR")
                cursor.execute(f"EXEC {database}..SP_GI_FAM_MAILING_GENERICO_SMS_PONTUAL")
                cursor.execute(f"EXEC {database}..SP_GI_COLCHAO_QUEBRA_NOVO")
                # cursor.execute(f"EXEC {database}..SP_GI_MAILING_FUNIL")
                conn.commit() 
            
            # PARTE 2: Query Unificada (Setup + Extração + Limpeza)
            query = f"""
                SET NOCOUNT ON;
                
                -- ========================================================================================
                -- 0. Preparação e Extração Local
                -- ========================================================================================
                IF OBJECT_ID('tempdb..#TempPessoa') IS NOT NULL DROP TABLE #TempPessoa;

                SELECT CPF, ESTADO, CIDADE, SEXO, DTNASCIMENTO, TELEFONE1, TELEFONE2
                INTO #TempPessoa
                FROM OPENQUERY([DTOTVS02], 'SELECT DISTINCT CPF, ESTADO, CIDADE, SEXO, DTNASCIMENTO, TELEFONE1, TELEFONE2 FROM PPESSOA (NOLOCK)');

                CREATE CLUSTERED INDEX CIX_TempPessoa_CPF ON #TempPessoa(CPF);
                
                -- ========================================================================================
                -- 1. Regras de Negócio e Agregação
                -- ========================================================================================
                WITH CTE_Matricula_Recente AS (
                    SELECT 
                        CPF, 
                        STATUS, 
                        CODPERLET,
                        ROW_NUMBER() OVER (PARTITION BY CPF ORDER BY DTMATRICULA DESC) AS RN
                    FROM {database}..TB_BI_MATRICULAS_FAM_GI (NOLOCK)
                )
                SELECT DISTINCT      
                    dbo.FN_LIMPA_TELEFONE(t.TELEFONE) AS TELEFONE,       
                    LEFT(t.NOME, CHARINDEX(' ', t.NOME + ' ') - 1) AS PRI_NOME,      
                    t.CPF,  
                    t.var_1 AS AUX1,   
                    t.EMAIL AS AUX2,   
                    IIF(t.var4 = 'MEDICINA', 'MEDICINA', t.var2) AS AUX3,    
                    t.var3 AS AUX4,   
                    t.var4 AS AUX5,      
                    t.var5 AS AUX6,   
                    p.ESTADO COLLATE DATABASE_DEFAULT AS ESTADO,  
                    p.CIDADE COLLATE DATABASE_DEFAULT AS CIDADE,  
                    DATEDIFF(YEAR, p.DTNASCIMENTO, GETDATE()) AS IDADE, 
                    p.SEXO COLLATE DATABASE_DEFAULT AS SEXO,
                    t.periodo_max AS PERIODO_CURSO,
                    'FAM COBRANÇA_' + CONVERT(VARCHAR(10), GETDATE(), 112) AS LISTA,
                    m.RA,
                    m_rec.STATUS AS STATUS, 
                    m_rec.CODPERLET AS PERIODO,
                    CASE 
                        WHEN historica.ID_ACORDO > 0 
                            AND NOT EXISTS (
                                SELECT 1 
                                FROM TB_GI_COB_COLCHAO_ACORDOS_FAM q (NOLOCK) 
                                WHERE q.idacordo = quebra.idacordo 
                                AND q.cpf COLLATE DATABASE_DEFAULT = quebra.cpf COLLATE DATABASE_DEFAULT
                                AND q.cpf COLLATE DATABASE_DEFAULT = historica.CPF COLLATE DATABASE_DEFAULT
                            ) THEN 3 
                        WHEN quebra.status_acordo IN ('QUebrado', 'OUTROS') THEN 1
                        WHEN quebra.status_acordo = 'Em andamento' THEN 2 
                        ELSE 0 
                    END AS HISTORICO_ACORDO,
                    PSLEAD.CONSULTORORIGEM AS CONSULTORORIGEM,  
                    SUBSTRING(t.CPF, 6, 2) AS RDG     
                FROM {database}..TB_GI_MAILING_GENERICO t (NOLOCK)
                LEFT JOIN #TempPessoa p 
                    ON p.CPF COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT
                LEFT JOIN {database}..TB_BI_MATRICULAS_FAM_GI m (NOLOCK)
                    ON m.cpf COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT
                LEFT JOIN CTE_Matricula_Recente m_rec 
                    ON m_rec.CPF COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT 
                    AND m_rec.RN = 1
                LEFT JOIN {database}..TB_GI_COB_COLCHAO_ACORDOS_FAM quebra (NOLOCK)
                    ON quebra.cpf COLLATE DATABASE_DEFAULT = t.cpf COLLATE DATABASE_DEFAULT
                LEFT JOIN {database}..TB_GI_COB_HISTORICO_BAIXAS_FAM historica (NOLOCK)
                    ON historica.cpf COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT
                LEFT JOIN DBPSFAM..PSINSCRICAO (NOLOCK)
                    ON PSINSCRICAO.RA COLLATE DATABASE_DEFAULT = m.RA COLLATE DATABASE_DEFAULT 
                    AND PSINSCRICAO.IDPERLET = m.IDPERLET
                LEFT JOIN DBPSFAM..PSLEAD (NOLOCK)
                    ON PSLEAD.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
                WHERE  
                    LEN(t.TELEFONE) >= 11
                    AND dbo.FN_VALIDA_CELULAR(t.TELEFONE) <> 0;
                    
                -- ========================================================================================
                -- 2. Limpeza de Memória do SQL Server
                -- ========================================================================================
                IF OBJECT_ID('tempdb..#TempPessoa') IS NOT NULL DROP TABLE #TempPessoa;
            """
            
            # Carrega direto para o dataframe com segurança de escopo
            df_smsCobranca = pd.read_sql(query, conn)

    except pyodbc.Error as e:
        print(f"Erro: Falha na execução da query ou Stored Procedures.\nDetalhes: {e}", file=sys.stderr)
        sys.exit(1)

    # ==============================================================================
    # EXPORTAÇÃO E CARGA DE ARQUIVOS (SHAREPOINT)
    # ==============================================================================
    try:
        sp_crefisa.salvar_dataframe(df_smsCobranca, '/04 - Toscana/04 - Cobrança/06 - SMS INAD', 'sms_inad.csv')
    except Exception as e:
        print(f"Erro de Integração: Falha ao salvar arquivo no SharePoint (Crefisa).\nDetalhes: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        sp_fam.salvar_dataframe(df_smsCobranca, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/6 - SMS INAD', 'sms_inad.csv')
    except Exception as e:
        print(f"Erro de Integração: Falha ao salvar arquivo no SharePoint (FAM).\nDetalhes: {e}", file=sys.stderr)
        sys.exit(1)

# Ponto de entrada padrão: só roda a extração se o script não for importado como módulo
if __name__ == "__main__":
    processar_etl()