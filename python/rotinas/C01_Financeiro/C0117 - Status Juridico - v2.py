# # Importe de biblioteca

# In[]:

import pandas as pd
import sys
import os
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

lancamentos_inad = pd.read_sql(f"""
SELECT DISTINCT  
    H.CODCFO,
    I.referencia,
    H.NOME,
    H.CGCCFO,
    H.RA,
    I.dias_atraso,
    ISNULL(I.valor_aberto, 0) AS valor_aberto,
    H.STATUSJUR,
    H.DESCRICAO,
    H.CODFILIAL,
    H.DATA_ULT_ALTERACAO,
    H.MAT_USUARIO,
    H.CODCCUSTO
FROM OPENQUERY ([DTOTVS02],'
SELECT DISTINCT
    FCFO.CODCFO,
    FCFO.NOME,
    FCFO.CGCCFO,
    SALUNO.RA,
    SHABILITACAOFILIAL.CODCCUSTO,
    FCFOCOMPL.STATUSJUR,
    GCONSIST.DESCRICAO,
    SHABILITACAOFILIAL.CODFILIAL,
    FCFOCOMPL.RECMODIFIEDON as DATA_ULT_ALTERACAO,
    FCFOCOMPL.RECCREATEDBY as MAT_USUARIO
FROM FCFO (NOLOCK)
	INNER JOIN FCFOCOMPL (NOLOCK)
		ON FCFOCOMPL.CODCOLIGADA = FCFO.CODCOLIGADA
		AND FCFOCOMPL.CODCFO = FCFO.CODCFO
	LEFT JOIN SALUNO (NOLOCK)
		ON SALUNO.CODCOLCFO = FCFO.CODCOLIGADA
		AND SALUNO.CODCFO = FCFO.CODCFO
	LEFT JOIN SHABILITACAOALUNO (NOLOCK)
		ON SALUNO.CODCOLIGADA = SHABILITACAOALUNO.CODCOLIGADA
		AND SALUNO.RA = SHABILITACAOALUNO.RA
	LEFT JOIN SHABILITACAOFILIAL (NOLOCK)
		ON SHABILITACAOALUNO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
		AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
	LEFT JOIN GCONSIST (NOLOCK)
		ON FCFOCOMPL.STATUSJUR = GCONSIST.CODCLIENTE
		AND GCONSIST.CODTABELA = ''JURIDICO''
WHERE FCFOCOMPL.STATUSJUR IS NOT NULL
	AND FCFO.CODCOLIGADA = 1
') H
LEFT JOIN {database}..TB_gi_lancamentos_inad_py_2023v2 i (NOLOCK)
	on i.CODCFO collate Latin1_General_CI_AS  = H.CODCFO collate Latin1_General_CI_AS
""", conn)

conn.close()

lancamentos_inad = lancamentos_inad.astype({
    'CODFILIAL':'str',
    'CODCCUSTO':'str'
})
lancamentos_inad = lancamentos_inad.fillna({
    'CODFILIAL':'0',
    'CODCCUSTO':'0'
}) 

df3 = lancamentos_inad.groupby(
    ['CODCFO','NOME','CGCCFO','STATUSJUR','CODFILIAL','DATA_ULT_ALTERACAO','CODCCUSTO']
).agg({
    'valor_aberto': 'sum',
    'referencia': 'max',
    'dias_atraso': 'max',
    'RA':'max',
    'DESCRICAO' :'max'
}).reset_index()

arq = pd.DataFrame(data=df3,columns=[
'CODCFO',
'NOME',
'CGCCFO',
'RA',
'STATUSJUR',
'DESCRICAO',
'valor_aberto',
'referencia',
'DATA_ULT_ALTERACAO',
'MAT_USUARIO',
'CODCCUSTO'
])

sp_fam.salvar_dataframe(arq,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/17 - Status Juridico','Status_Jurídico.xlsx')
sp_crefisa.salvar_dataframe(arq,'/01 - Financeiro/17 - Status Juridico','Status_Jurídico.xlsx')