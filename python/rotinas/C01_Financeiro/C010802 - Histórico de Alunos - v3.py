# # Importe de biblioteca

# In[]:

import pandas as pd
import sys
import os
from io import BytesIO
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
        
df_historico_alunos = pd.read_sql("""
SELECT * FROM OPENQUERY([DTOTVS02],'
    SELECT DISTINCT 
        FCFO.CODCFO,
        SALUNO.RA,
        PPESSOA.NOME,
        SPLETIVO.CODPERLET,
        SCURSO.CODCURSO,
        SCURSO.NOME + '' - Habilitação: '' + SHABILITACAO.NOME AS CURSO,
        SHABILITACAOFILIAL.CODGRADE,
        STURNO.NOME AS TURNO,
        SSTATUS.DESCRICAO,
        SMATRICPL.PERIODO,
        SMATRICPL.CODTIPOMAT AS COD_MATRICULA,
        stm.DESCRICAO AS TIPO_MATRICULA,
        SHABILITACAOALUNO.CODTIPOINGRESSO AS TIPO_INGRESSO,
        SMATRICPL.DTSOLICITACAOALTERACAO,  
        sti.DESCRICAO AS FORMA_INGRESSO,
        SLOGPLETIVO.DTALTERACAO,
        SHABILITACAOFILIAL.CODCCUSTO AS ''CENTRO DE CUSTOS'',
        SMATRICPL.CODFILIAL,
        SMATRICPLCOMPL.CODCARTEIRINHA,
        SHABILITACAOALUNO.DTINGRESSO,
        SMATRICPL.DTMATRICULA,
        SHABILITACAOALUNO.CODCAMPUS,
        SCAMPUS.DESCRICAO AS ''CAMPUS'',
        ISNULL(SM_ORIG.FIRST_IDPERLET, NULL) AS IDPERLET_ORIGEM,
        SMATRICPL.NUMEROINSCRICAO AS NUMERO_INSCRICAO,
        PPESSOA.SEXO,
        DATEDIFF(YEAR, PPESSOA.DTNASCIMENTO, GETDATE()) AS IDADE,
        DATEDIFF(YEAR, FCFO.DTNASCIMENTO, GETDATE()) AS IDADE_RESPONSAVEL
    FROM SALUNO WITH (NOLOCK)
        INNER JOIN PPESSOA WITH (NOLOCK) 
            ON SALUNO.CODPESSOA = PPESSOA.CODIGO
        INNER JOIN SMATRICPL WITH (NOLOCK) 
            ON SALUNO.CODCOLIGADA = SMATRICPL.CODCOLIGADA 
            AND SALUNO.RA = SMATRICPL.RA
        INNER JOIN SMATRICPLCOMPL WITH (NOLOCK) 
            ON SMATRICPLCOMPL.CODCOLIGADA = SMATRICPL.CODCOLIGADA 
            AND SMATRICPLCOMPL.IDPERLET = SMATRICPL.IDPERLET 
            AND SMATRICPLCOMPL.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL 
            AND SMATRICPLCOMPL.RA = SMATRICPL.RA
        INNER JOIN SSTATUS WITH (NOLOCK) 
            ON SMATRICPL.CODCOLIGADA = SSTATUS.CODCOLIGADA 
            AND SMATRICPL.CODSTATUS = SSTATUS.CODSTATUS
        INNER JOIN SPLETIVO WITH (NOLOCK) 
            ON SMATRICPL.CODCOLIGADA = SPLETIVO.CODCOLIGADA 
            AND SMATRICPL.IDPERLET = SPLETIVO.IDPERLET
        INNER JOIN SHABILITACAOFILIAL WITH (NOLOCK) 
            ON SMATRICPL.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA 
            AND SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
        INNER JOIN SCURSO WITH (NOLOCK) 
            ON SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA 
            AND SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
        INNER JOIN STURNO WITH (NOLOCK) 
            ON SHABILITACAOFILIAL.CODCOLIGADA = STURNO.CODCOLIGADA 
            AND SHABILITACAOFILIAL.CODTURNO = STURNO.CODTURNO
        INNER JOIN SHABILITACAOALUNO WITH (NOLOCK) 
            ON SMATRICPL.RA = SHABILITACAOALUNO.RA 
            AND SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOALUNO.IDHABILITACAOFILIAL
        INNER JOIN SHABILITACAO WITH (NOLOCK) 
            ON SHABILITACAO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA 
            AND SHABILITACAO.CODCURSO = SHABILITACAOFILIAL.CODCURSO 
            AND SHABILITACAO.CODHABILITACAO = SHABILITACAOFILIAL.CODHABILITACAO
		LEFT JOIN (
            SELECT CODCOLIGADA, RA, MIN(IDPERLET) AS FIRST_IDPERLET
            FROM SMATRICPL (NOLOCK)
            GROUP BY CODCOLIGADA, RA
        ) SM_ORIG 
            ON SALUNO.CODCOLIGADA = SM_ORIG.CODCOLIGADA 
            AND SALUNO.RA = SM_ORIG.RA
        LEFT JOIN (
            SELECT CODCOLIGADA, IDPERLET, IDHABILITACAOFILIAL, RA, Max(IDLOGPLETIVO) IDLOG
            FROM SLOGPLETIVO WITH (NOLOCK)
            GROUP BY CODCOLIGADA, IDPERLET, IDHABILITACAOFILIAL, RA
        ) LOGP 
            ON SMATRICPL.RA = LOGP.RA 
            AND SMATRICPL.IDPERLET = LOGP.IDPERLET 
            AND SMATRICPL.IDHABILITACAOFILIAL = LOGP.IDHABILITACAOFILIAL 
            AND SMATRICPL.CODCOLIGADA = LOGP.CODCOLIGADA
        LEFT JOIN SLOGPLETIVO WITH (NOLOCK) 
            ON LOGP.RA = SLOGPLETIVO.RA 
            AND LOGP.IDPERLET = SLOGPLETIVO.IDPERLET 
            AND LOGP.IDHABILITACAOFILIAL = SLOGPLETIVO.IDHABILITACAOFILIAL 
            AND LOGP.CODCOLIGADA = SLOGPLETIVO.CODCOLIGADA 
            AND LOGP.IDLOG = SLOGPLETIVO.IDLOGPLETIVO
        INNER JOIN STIPOMATRICULA stm WITH (NOLOCK) 
            ON stm.CODTIPOMAT = SMATRICPL.CODTIPOMAT
        LEFT JOIN STIPOINGRESSO sti WITH (NOLOCK) 
            ON sti.CODTIPOINGRESSO = SHABILITACAOALUNO.CODTIPOINGRESSO
        LEFT JOIN SCAMPUS WITH (NOLOCK) 
            ON SHABILITACAOALUNO.CODCAMPUS = SCAMPUS.CODCAMPUS
        INNER JOIN FCFO 
            ON SALUNO.CODCOLCFO = FCFO.CODCOLIGADA 
            AND SALUNO.CODCFO = FCFO.CODCFO
    WHERE SALUNO.CODCOLIGADA = 1
        AND (
            SPLETIVO.CODPERLET LIKE ''%2027%''
            OR SPLETIVO.CODPERLET LIKE ''%2026%''
            OR SPLETIVO.CODPERLET LIKE ''%2025%''
            OR SPLETIVO.CODPERLET LIKE ''%2024%''
            OR SPLETIVO.CODPERLET LIKE ''%2023%''
            OR SPLETIVO.CODPERLET LIKE ''%2022%''
		)
')
""", conn)

conn.close()

df_historico_2022 = df_historico_alunos.query('CODPERLET.str.contains("2022")')
df_historico_2023 = df_historico_alunos.query('CODPERLET.str.contains("2023")')
df_historico_2024 = df_historico_alunos.query('CODPERLET.str.contains("2024")')
df_historico_2025 = df_historico_alunos.query('CODPERLET.str.contains("2025")')
df_historico_2026 = df_historico_alunos.query('CODPERLET.str.contains("2026")')
df_historico_2027 = df_historico_alunos.query('CODPERLET.str.contains("2027")')

output = BytesIO()

with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
    df_historico_2027.to_excel(writer, sheet_name='2027', index=False)
    df_historico_2026.to_excel(writer, sheet_name='2026', index=False)
    df_historico_2025.to_excel(writer, sheet_name='2025', index=False)
    df_historico_2024.to_excel(writer, sheet_name='2024', index=False)
    df_historico_2023.to_excel(writer, sheet_name='2023', index=False)
    df_historico_2022.to_excel(writer, sheet_name='2022', index=False)

output.seek(0)

nomeDoArquivo = 'ALUNOS.xlsx'

sp_fam.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/1 - Central de Atividades/1 - Periodico/1 - Financeiro/8 - Power BI/2 - DIversos Financeiro'
)

sp_crefisa.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/01 - Financeiro/08 - Power BI/02 - Diversos Financeiro'
)