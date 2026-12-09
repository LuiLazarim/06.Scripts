# -*- coding: utf-8 -*-
"""
Created on Fri Feb 14 11:48:34 2025

@author: 221884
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
        
definir_prioridade("BAIXA")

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

# # Configurações globais

# In[]:


pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format

# # Pré-processamento dos dados

# ### Configuração de conexões

# In[]:

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_FAM')
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

if not username:
    print(f"Erro: arquivo não foi encontrato ou a variável DB_USER está vazia.")
elif not all([server, database, username, password]):
    raise ValueError("Faltam variáveis de ambiente. Verifique o arquivo .env")
else:
    try:
        conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}",
            timeout=60
        )
    except Exception as e:
        print(f"Erro ao conectar no banco: {e}")

ano = 2026
mes = 10
mes_ajustado = '0' + str(mes) if mes <= 9 else str(mes)
data_atual = pd.to_datetime(f"{ano}-{mes_ajustado}-01")
data_seguinte = data_atual + pd.DateOffset(months=1)

data_inicio = data_atual.strftime('%Y-%m-%d')
data_fim = data_seguinte.strftime('%Y-%m-%d')

cursor = conn.cursor()

cursor.execute(f'{database}..SP_GI_ATUALIZA_BI_MATRICULAS')
cursor.execute(f'{database}..SP_GI_PARCELAS_Financeiro')
cursor.commit()

cursor.close()

df_parceiros = pd.read_sql(f"""
SET NOCOUNT ON;

-- ========================================================================================
-- Bloco 0 - Execusão de Procedures
-- ========================================================================================

--EXEC SP_GI_ATUALIZA_BI_MATRICULAS
--EXEC SP_GI_PARCELAS_Financeiro

-- ========================================================================================
-- Bloco 1 - Extração de Dados Externos (Isolando o OPENQUERY)
-- ========================================================================================
IF OBJECT_ID('tempdb..#SALUNO') IS NOT NULL DROP TABLE #SALUNO;
IF OBJECT_ID('tempdb..#CONTACAIXA') IS NOT NULL DROP TABLE #CONTACAIXA;

-- Extrai apenas as colunas estritamente necessárias
SELECT 
    RA COLLATE DATABASE_DEFAULT AS RA, 
    RECCREATEDON 
INTO #SALUNO 
FROM OPENQUERY([DTOTVS02], 'SELECT RA, RECCREATEDON FROM SALUNO (NOLOCK)');

SELECT 
    FORMAPAGTO COLLATE DATABASE_DEFAULT AS FORMAPAGTO, 
    CODCXA 
INTO #CONTACAIXA 
FROM OPENQUERY([DTOTVS02], '
SELECT DISTINCT TFORMAPAGTO.DESCFORMAPAGTO AS FORMAPAGTO, FXCX.CODCXA 
FROM TFORMAPAGTO (NOLOCK) LEFT JOIN FXCX (NOLOCK) ON FXCX.IDFORMAPAGTO = TFORMAPAGTO.IDFORMAPAGTO AND FXCX.CODCOLIGADA = TFORMAPAGTO.CODCOLIGADA
WHERE FXCX.CODCXA IN (''10000'',''11000'',''13069'',''13070'',''13106'',''13110'',''13151'',''13174'',''13175'',''13176'',''11200'')
');

-- Índice para garantir o Join local imediato
CREATE CLUSTERED INDEX CIX_SALUNO_RA ON #SALUNO(RA);

-- ========================================================================================
-- Bloco 2 - Processamento e Agregação via CTEs
-- ========================================================================================
WITH CTE_BASE_PARCELAS AS (
    SELECT DISTINCT
        M.RA COLLATE DATABASE_DEFAULT AS RA,
        M.NOME COLLATE DATABASE_DEFAULT AS NOME,
        M.CODPERLET COLLATE DATABASE_DEFAULT AS CODPERLET,
        M.CURSO COLLATE DATABASE_DEFAULT AS CURSO,
        M.TIPO_CURSO COLLATE DATABASE_DEFAULT AS TIPO_CURSO,
        M.TIPOMATRICULA COLLATE DATABASE_DEFAULT AS TIPOMATRICULA,
        ISNULL(PSLEAD.CONSULTORORIGEM, PSINSCRICAO.IDCONSULTOR) COLLATE DATABASE_DEFAULT AS IDCONSULTOR,
        PSLEAD.CONSULTORORIGEM COLLATE DATABASE_DEFAULT AS CONSULTORORIGEM,
        SA.RECCREATEDON AS DTMATRICULA,
        CAST(P.BAIXA AS DATETIME) AS DATA_BAIXA,
        P.IDLAN,
        ISNULL(P.VALORBAIXA, 0) AS VALORBAIXA,
        -- Classificação de Planos centralizada
        CASE 
            WHEN P.DOCUMENTO IN ('EAD - Mensalidade', 'SEMI - Mensalidade', 'Mensalidade', 'Adiantamento Cliente', 'SMP - Mensalidade', 'SMD - Mensalidade', 'Mensalidade Medicina') THEN 'Mensalidade'
            WHEN P.DOCUMENTO IN ('Antecipação de Matricula', 'Antecipação de Mensalidade', 'EAD - Antecipação de Matrícula', 'EAD - Antecipação de Mensalidade', 'SEMI - Antecipação de Matrícula', 'SEMI - Antecipação de Mensalidade', 'SMP - Antecipação de Mensalidade', 'SMP - Antecipação de Matrícula') 
                 AND M.TIPOMATRICULA IN ('matricula', 'matrícula') THEN 'Matricula'
            WHEN P.DOCUMENTO IN ('Antecipação de Matricula', 'Antecipação de Mensalidade', 'EAD - Antecipação de Matrícula', 'EAD - Antecipação de Mensalidade', 'SEMI - Antecipação de Matrícula', 'SEMI - Antecipação de Mensalidade', 'SMP - Antecipação de Mensalidade', 'SMP - Antecipação de Matrícula') 
                 AND M.TIPOMATRICULA IN ('Rematricula', 'Rematrícula') THEN 'Rematricula'
            WHEN P.DOCUMENTO IN ('Acordos', 'EAD - Acordos', 'SEMI - Acordos', 'SMD - Acordos', 'Acordo Judicial', 'Acordos - Ao pagar primeira Parcela') THEN 'Acordo'
            ELSE 'Outros'
        END AS RESUMO_PLANOS
    FROM DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS M WITH (NOLOCK)
    INNER JOIN #SALUNO SA 
        ON SA.RA = M.RA COLLATE DATABASE_DEFAULT
    INNER JOIN DB_INFO_GERENCIAIS_FAM..TB_PARCELAS_INFO_GER P WITH (NOLOCK)
        ON P.RA COLLATE DATABASE_DEFAULT = M.RA COLLATE DATABASE_DEFAULT 
        AND P.CODPERLET COLLATE DATABASE_DEFAULT = M.CODPERLET COLLATE DATABASE_DEFAULT 
        AND P.CODFILIAL = M.CODFILIAL 
        AND P.CURSO COLLATE DATABASE_DEFAULT = M.CURSO COLLATE DATABASE_DEFAULT
	INNER JOIN #CONTACAIXA CX
		ON CX.FORMAPAGTO COLLATE DATABASE_DEFAULT = P.FORMADEPAGAMENTO
    LEFT JOIN DBPSFAM..PSINSCRICAO PSINSCRICAO WITH (NOLOCK) 
        ON PSINSCRICAO.RA COLLATE DATABASE_DEFAULT = M.RA COLLATE DATABASE_DEFAULT 
        AND PSINSCRICAO.CODFILIAL = M.CODFILIAL 
    LEFT JOIN DBPSFAM..PSLEAD PSLEAD WITH (NOLOCK) 
        ON PSLEAD.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
    INNER JOIN DBPSFAM..PSCONTRATO WITH (NOLOCK) 
        ON PSCONTRATO.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
    WHERE P.DOCUMENTO IN (
        'Mensalidade', 'Antecipação de Matricula', 'Antecipação de Mensalidade', 'Antecipação de Parcelas', 
        'EAD - Antecipação de Matrícula', 'EAD - Mensalidade', 'SEMI - Mensalidade', 'Mensalidade Medicina',
        'SEMI - Antecipação de Matrícula', 'Acordos', 'EAD - Acordos', 'SEMI - Acordos',
        'Acordo Judicial', 'Acordos - Ao pagar primeira Parcela', 
		'SMP - Mensalidade', 'SMP - Antecipação de Mensalidade', 'SMD - Acordos', 'SMP - Antecipação de Matrícula', 'SMD - Mensalidade'
    ) AND P.STATUS_LCTO = 'BAIXADO'
    AND CAST(P.BAIXA AS DATETIME) >= '{data_inicio}' AND CAST(P.BAIXA AS DATETIME) < '{data_fim}'
    AND PSLEAD.CONSULTORORIGEM LIKE '%PROGRAMA-PARCEIRO_Parceiro%' 
    AND PSCONTRATO.APTOINTEGRACAO = 1 
    AND REPLACE(REPLACE(REPLACE(REPLACE(M.CODPERLET, 'E', ''), 'S', ''), 'P', ''), 'SP', '') IN ('2024/1', '2024/2', '2025/1', '2025/2', '2026/1', '2026/2', '2027/1')
),

CTE_AGREGADA AS (
    SELECT 
        B.RA,
        B.NOME,
        MAX(B.CODPERLET) AS CODPERLET,
        B.CURSO,
        B.TIPO_CURSO,
        MAX(B.TIPOMATRICULA) AS TIPOMATRICULA,
        B.IDCONSULTOR,
        B.CONSULTORORIGEM,
        CAST(MAX(B.DATA_BAIXA) AS DATE) AS DATA_ULT_BAIXA,
        B.DTMATRICULA,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Matricula' THEN B.VALORBAIXA ELSE 0.00 END) AS Matricula,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Mensalidade' THEN B.VALORBAIXA ELSE 0.00 END) AS Mensalidade,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Acordo' THEN B.VALORBAIXA ELSE 0.00 END) AS Acordo,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Rematricula' THEN B.VALORBAIXA ELSE 0.00 END) AS Rematricula,
		SUM(B.VALORBAIXA) AS Total,
        PARC.CNPJ,
        PARC.RAZAOSOCIAL,
        B.IDLAN
    FROM CTE_BASE_PARCELAS B
    -- Padronização na quebra de ID do Consultor para cruzamento
    LEFT JOIN DBPSFAM..PSCONSULTORPARCEIRO CP WITH (NOLOCK) 
        ON LTRIM(RTRIM(SUBSTRING(CP.IDCONSULTOR, CHARINDEX('_', CP.IDCONSULTOR) + 1, 100))) COLLATE DATABASE_DEFAULT = 
           LTRIM(RTRIM(SUBSTRING(ISNULL(B.CONSULTORORIGEM, B.IDCONSULTOR), CHARINDEX('_', ISNULL(B.CONSULTORORIGEM, B.IDCONSULTOR)) + 1, 100))) COLLATE DATABASE_DEFAULT
    LEFT JOIN DBPSFAM..PSPROGRAMAPARCEIRO PARC WITH (NOLOCK) 
        ON PARC.CODPSPROGRAMAPARCEIRO = CP.CODPSPROGRAMAPARCEIRO
    GROUP BY 
        B.RA, B.NOME, B.CURSO, B.TIPO_CURSO, B.IDCONSULTOR, B.CONSULTORORIGEM, B.DTMATRICULA, PARC.CNPJ, PARC.RAZAOSOCIAL, B.IDLAN
),

CTE_DEDUP AS (
    -- Flag de deduplicação mantendo a regra do script original
    SELECT *,
        ROW_NUMBER() OVER(
            PARTITION BY RA, NOME, CURSO, IDCONSULTOR, CONSULTORORIGEM, DTMATRICULA, IDLAN 
            ORDER BY CNPJ DESC
        ) AS [ROW]
    FROM CTE_AGREGADA
)

-- ========================================================================================
-- Bloco 3 - Consolidação Final
-- ========================================================================================
SELECT 
    RA,
    NOME,
    MAX(CODPERLET) AS CODPERLET,
    CURSO,
    TIPO_CURSO,
    MAX(TIPOMATRICULA) AS TIPOMATRICULA,
    IDCONSULTOR,
    CONSULTORORIGEM,
    MAX(DATA_ULT_BAIXA) AS DATA_ULT_BAIXA,
    DTMATRICULA,
    SUM(Matricula) AS Matricula,
    SUM(Mensalidade) AS Mensalidade,
    SUM(Acordo) AS Acordo,
    SUM(Rematricula) AS Rematricula,
	SUM(Total) AS Total,
    CNPJ,
    RAZAOSOCIAL
FROM CTE_DEDUP
WHERE [ROW] < 2 
AND Total > 0 
--AND RA = 'E0551421'
GROUP BY 
    RA,
    NOME,
    CURSO,
    TIPO_CURSO,
    IDCONSULTOR,
    CONSULTORORIGEM,
    DTMATRICULA,
    CNPJ,
    RAZAOSOCIAL
ORDER BY 2

OPTION (RECOMPILE); -- Garante que o plano de execução não armazene cache sujo de parâmetros

-- Limpeza
IF OBJECT_ID('tempdb..#SALUNO') IS NOT NULL DROP TABLE #SALUNO;
IF OBJECT_ID('tempdb..#CONTACAIXA') IS NOT NULL DROP TABLE #CONTACAIXA;      
""", conn)

conn.close()

nome_arquivo = f'Faturamento_parcelas_parceiros_{ano}_{mes_ajustado}'

sp_crefisa.salvar_dataframe(df_parceiros, '/03 - Comercial/02 - Parceiros', f'{nome_arquivo}.xlsx')
sp_fam.salvar_dataframe(df_parceiros, '/1 - Central de Atividades/1 - Periodico/3 - Comercial/2 - Parceiros', f'{nome_arquivo}.xlsx')

