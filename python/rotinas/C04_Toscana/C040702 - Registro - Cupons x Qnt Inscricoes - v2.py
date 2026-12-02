import pandas as pd
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'C040702'
status_execucao = 0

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

server = os.getenv('DB_SERVER_PRD2')
database = 'OCR'
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

try:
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
            conn.timeout = 1800
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")

    cursor = conn.cursor()

    query_origem = f""" 
    SELECT
        Protocolo,
        Canal_Atendimento,
        Campanha,
        CPF,
        Assunto_atendimento,
        Pergunta,
        Inicio_atendimento,
        Fim_atendimento,
        Cliente,
        Telefone_cli1,
        Telefone_cli2,
        Telefone_cli3
    FROM OCR..Vw_Atendimentos_OpFAM (NOLOCK)
    WHERE Fim_atendimento > '2025-01-01' 
    """

    OCR = pd.read_sql(query_origem, conn, dtype={
        'Protocolo': str,
        'CPF': str,
        'Telefone_cli1': str,
        'Telefone_cli2': str,
        'Telefone_cli3': str
    })

    cursor.close()
    conn.close()

    # --- 2. TRATAMENTO DE DADOS (VETORIZADO E PROTEGIDO) ---

    # 1. Datas: Forçar limite do SQL Server (1753-01-01)
    data_minima = datetime(1753, 1, 1)
    for col in ['Inicio_atendimento', 'Fim_atendimento']:
        if col in OCR.columns:
            OCR[col] = pd.to_datetime(OCR[col], errors='coerce')
            # Se a data for menor que 1753, vira NaT (que vira None no SQL)
            OCR.loc[OCR[col] < data_minima, col] = pd.NaT
            OCR[col] = OCR[col].dt.floor('s')

    # 2. Textos: Garantir que não existam strings de nulos e limpar espaços
    cols_texto = [
        'Protocolo', 'Canal_Atendimento', 'Campanha', 'CPF', 
        'Assunto_atendimento', 'Pergunta', 'Cliente', 
        'Telefone_cli1', 'Telefone_cli2', 'Telefone_cli3'
    ]

    for col in cols_texto:
        if col in OCR.columns:
            # Garante string, remove .0 e remove espaços
            OCR[col] = OCR[col].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
            # Se após o replace sobrou algo que o Pandas entende como nulo, vira None
            OCR[col] = OCR[col].replace(['nan', 'None', 'NaT', 'NaN', '<NA>', ''], None)

    # 3. Corte de segurança para a coluna Pergunta
    OCR['Pergunta'] = OCR['Pergunta'].str.slice(0, 210)

    # 4. O "Pulo do Gato": Garantir que o Python envie None real em vez de objetos do Pandas (NaN)
    # Isso evita o erro de "Numeric value out of range" em colunas numéricas
    dados_lista = [
        tuple(None if pd.isna(item) else item for item in row) 
        for row in OCR.values
    ]

    # --- 3. CONEXÃO DESTINO E CARGA ---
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
                f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}"
            )
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")

    cursor = conn.cursor()

    # Limpando a tabela de destino
    cursor.execute(f"TRUNCATE TABLE {database}..TB_GI_FAM_OCR_ATENDIMENTOS")
    cursor.commit()

    query_insert = f"""
    INSERT INTO {database}..TB_GI_FAM_OCR_ATENDIMENTOS (
        Protocolo, Canal_Atendimento, Campanha, CPF, Assunto_atendimento, 
        Pergunta, Inicio_atendimento, Fim_atendimento, Cliente, 
        Telefone_cli1, Telefone_cli2, Telefone_cli3
    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """

    # Alta performance: fast_executemany + Lotes (Batch)
    cursor.fast_executemany = True
    dados_lista = [
        tuple(None if pd.isna(item) else item for item in row) 
        for row in OCR.values
    ]
    batch_size = 10000

    for i in range(0, len(dados_lista), batch_size):
        batch = dados_lista[i:i + batch_size]
        cursor.executemany(query_insert, batch)
        cursor.commit()

    cursor.close()

    # --- 4. QUERY FINAL E EXPORTAÇÃO ---
    query_final = f"""
    SELECT 
        CONVERT(DATE, DATA_INSCRICAO_COMPLETA, 103) AS DATA_INSC,
        MATRICULA,
        ISNULL(CANAL,'NAO_IDENTIFICADO') AS CANAL,
        CODPERLET,
        SUM(CASE WHEN MODALIDADE = 'PRESENCIAL' THEN 1 ELSE 0 END) AS PRESENCIAL,
        SUM(CASE WHEN MODALIDADE = 'EAD' THEN 1 ELSE 0 END) AS EAD,
        SUM(CASE WHEN MODALIDADE = 'SEMI' THEN 1 ELSE 0 END) AS SEMI
    FROM (
        SELECT *, B.CPF AS DOC,
        CASE
            WHEN CODPSINSCRICAO IS NULL THEN 'INCOMPLETA'
            WHEN APROVADO IS NULL THEN 'COMPLETA'
            ELSE 'APROVADA'
        END STATUS_INSC,
        CASE
            WHEN CUPOM_PROMOCIONAL LIKE '%280%'
            THEN SUBSTRING(CUPOM_PROMOCIONAL, CHARINDEX('280',CUPOM_PROMOCIONAL),7)
            ELSE 'GLOBAL'
        END MATRICULA
        FROM (
            SELECT DISTINCT
                PSLEAD.CODPSLEAD, PSLEAD.CODPSINSCRICAO, PSLEAD.NOME, PSLEAD.CELULAR, PSLEAD.EMAIL,
                PSSTATUSINSCRICAO.NOME AS STATUS, PSSTATUSAPROVACAO.DESCRICAO AS APROVADO,
                SPLETIVO.CODPERLET, SPLETIVO.IDPERLET,
                CONVERT(VARCHAR(10),PSLEAD.RECCREATEDON,103) AS DATA_INSC_INCOMPLETA,
                CONVERT(VARCHAR(10),PSINSCRICAO.RECCREATEDON,103) AS DATA_INSCRICAO_COMPLETA,
                ISNULL(PSLEAD.CONSULTORORIGEM,PSINSCRICAO.IDCONSULTOR) CUPOM_PROMOCIONAL,
                CASE
                    WHEN SPLETIVO.IDPERLET IN ('527','552') THEN 'PRESENCIAL' 
                    WHEN SPLETIVO.IDPERLET IN ('556','555') THEN 'EAD'                   
                    WHEN SPLETIVO.IDPERLET IN ('553','554') THEN 'SEMI'
                    ELSE 'POS'
                END AS MODALIDADE
            FROM dbpsfam..PSLEAD (NOLOCK)
            LEFT JOIN DBPSFAM..PSLEADPREFERENCIA (NOLOCK) ON PSLEADPREFERENCIA.CODPSLEAD = PSLEAD.CODPSLEAD
            LEFT JOIN DBPSFAM..PSINSCRICAO (NOLOCK) ON PSINSCRICAO.CODPSINSCRICAO = PSLEAD.CODPSINSCRICAO
            LEFT JOIN OPENQUERY([DTOTVS02],'select * from SPLETIVO WITH (NOLOCK)') SPLETIVO ON SPLETIVO.IDPERLET = PSLEADPREFERENCIA.IDPERLET
            LEFT JOIN DBPSFAM..PSSTATUSINSCRICAO (NOLOCK) ON PSSTATUSINSCRICAO.CODPSSTATUSINSCRICAO = PSINSCRICAO.CODPSSTATUSINSCRICAO
            LEFT JOIN DBPSFAM..PSAPROVACAO (NOLOCK) ON PSAPROVACAO.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
            LEFT JOIN DBPSFAM..PSSTATUSAPROVACAO (NOLOCK) ON PSSTATUSAPROVACAO.CODPSSTATUSAPROVACAO = PSAPROVACAO.CODPSSTATUSAPROVACAO
            WHERE SPLETIVO.CODPERLET LIKE '%2026/2%' AND PSLEAD.CODCOLIGADA = 1
        ) AS A
        LEFT JOIN (
            SELECT CPF, CODPSINSCRICAO AS NUMERO_INSCRICAO, SCURSO.NOME AS CURSO
            FROM DBPSFAM..PSINSCRICAO (NOLOCK)
            LEFT JOIN DBPSFAM..PSPESSOA (NOLOCK) ON PSPESSOA.CODPSPESSOA = PSINSCRICAO.CODPSPESSOA
            LEFT JOIN OPENQUERY([DTOTVS02],'SELECT * FROM SCURSO WITH (NOLOCK)') SCURSO ON SCURSO.CODCURSO = PSINSCRICAO.CODCURSO
            LEFT JOIN OPENQUERY([DTOTVS02],'SELECT * FROM SPLETIVO WITH (NOLOCK)') SPL ON SPL.IDPERLET = PSINSCRICAO.IDPERLET
            WHERE SPL.CODPERLET LIKE '%2026/2%'
        ) AS B ON A.CODPSINSCRICAO = B.NUMERO_INSCRICAO
        LEFT JOIN (
            SELECT DISTINCT X.CPF AS NUMCPF,
            CASE
                WHEN X.ASSUNTO_ATENDIMENTO LIKE '%FAM - Receptivo Candidato%' THEN 'VOZ'
                WHEN X.ASSUNTO_ATENDIMENTO LIKE '%FAM - Ativo Candidato%' THEN 'VOZ'
                WHEN X.ASSUNTO_ATENDIMENTO LIKE '%FAM ATIVO - CANDIDATO%' THEN 'VOZ'
                WHEN X.ASSUNTO_ATENDIMENTO LIKE '%FAM -  RECEPTIVO WHATSAPP CANDIDATO%' THEN 'WHATSAPP'
                WHEN X.ASSUNTO_ATENDIMENTO LIKE '%FAM - ATIVO WHATSAPP%' THEN 'WHATSAPP'
                ELSE 'NAO_IDENTIFICADO'
            END AS CANAL
            FROM {database}..TB_GI_FAM_OCR_ATENDIMENTOS (NOLOCK) X
            INNER JOIN (
                SELECT CPF AS NUM_CPF, MAX(Inicio_atendimento) Inicio_atendimento
                FROM {database}..TB_GI_FAM_OCR_ATENDIMENTOS (NOLOCK)
                WHERE ASSUNTO_ATENDIMENTO LIKE '%FAM -  RECEPTIVO WHATSAPP CANDIDATO%'
                OR ASSUNTO_ATENDIMENTO LIKE '%FAM - ATIVO WHATSAPP%'
                OR ASSUNTO_ATENDIMENTO LIKE '%FAM ATIVO - CANDIDATO%'
                OR ASSUNTO_ATENDIMENTO LIKE '%FAM - Ativo Candidato%'
                OR ASSUNTO_ATENDIMENTO LIKE '%FAM - Receptivo Candidato%'
                GROUP BY CPF
            ) Y ON X.CPF = Y.NUM_CPF AND X.Inicio_atendimento = Y.Inicio_atendimento
        ) AS TAB ON B.CPF COLLATE SQL_Latin1_General_CP1_CI_AS = TAB.NUMCPF COLLATE SQL_Latin1_General_CP1_CI_AS
    ) AS INSCRICOES
    WHERE CURSO <> 'MEDICINA' AND STATUS_INSC <> 'INCOMPLETA' AND STATUS IN ('COMPLETA')
    GROUP BY DATA_INSCRICAO_COMPLETA, MATRICULA, CANAL, CODPERLET
    """

    Fam_Toscana = pd.read_sql(query_final, conn)

    conn.close()

    sp_fam.salvar_dataframe(Fam_Toscana,'/1 - Central de Atividades/1 - Periodico/4 - Toscana/7 - Inscrições e Matrículas','FAM_INSCRICOES_TOSCANA_2026.2.xlsx')
    sp_crefisa.salvar_dataframe(Fam_Toscana,'/04 - Toscana/07 - Inscrições e Matrículas/02 - Inscrições','FAM_INSCRICOES_TOSCANA_2026.2.xlsx')

    status_execucao = 1

except Exception as e:
    print(f"Erro durante a execução principal: {e}")
    status_execucao = 0

finally:
    dt_termino = datetime.now()
    
    try:
        if server and database and username and password:
            conn_log = pyodbc.connect(
                f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}",
                timeout=30
            )
            cursor_log = conn_log.cursor()
            
            cursor_log.execute("""
                INSERT INTO DB_INFO_GERENCIAIS_FAM..TB_GI_LOG_ROTINA (CODROTINA, STATUS, DTEXECUSAO, DTTERMINO)
                VALUES (?, ?, ?, ?)
            """, (codigo_rotina, str(status_execucao), dt_execucao, dt_termino))
            
            conn_log.commit()
            conn_log.close()
            
    except Exception as e_log:
        print(f"Alerta: Falha ao gravar o log de execução no banco - {e_log}")