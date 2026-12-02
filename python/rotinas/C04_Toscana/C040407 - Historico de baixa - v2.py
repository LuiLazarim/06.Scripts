# # Importe de biblioteca

# In[]:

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
database = os.getenv('DB_DATABASE_CREFISA')
username = os.getenv('DB_USER_GI_CREFISA')
password = os.getenv('DB_PASSWORD_GI_CREFISA')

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

cursor = conn.cursor()

# ### Extração dos dados

#cursor.execute(f"EXEC {database}..PRC_GI_FAT_CONTROLE")
print("ATUALIZADO FAT CONTROLE")

#cursor.execute(f"EXEC {database}..sp_gi_atualiza_tb_gi_fam_acr")
print("ATUALIZADO FAM_OCR")

#cursor.execute(f"EXEC {database}..sp_gi_atualiza_tb_gi_fam_qtd")
print("ATUALIZADO FAM_QTD")

#cursor.execute(f"EXEC {database}..SP_GI_ATUALIZA_TB_GI_TAB_FATURA")
print("ATUALIZADO TB_FATURA")

#cursor.execute(f"EXEC {database}..SP_GI_ATUALIZA_BI_MATRICULAS")
print("ATUALIZADO BI")

#cursor.execute(f"EXEC {database}..SP_GI_TB_GI_HISTORICO_BAIXAS_2025_v2")
print("ATUALIZADO HISTORICO DE BAIXA")

cursor.close()

df_Historico_Baixas = pd.read_sql(f"""
SELECT DISTINCT
ra,
CURSO,
ID_ACORDO,
TEMPLATE_ACORDO,
SIT_ACORDO,
STATUS_ACORDO,
DATA_ACORDO,
MES_CRIACAO,
NOME,
USUARIOCRIACAO2,
USUARIO_CRIACAO,
TP_PRODUCAO,
IDFAT,
DATA_BAIXA,
[DATA COMPENSA],
MES_BAIXA,
VALOR_BAIXADO,
VALOR_ORIGINAL,
MES_ATUAL,
TP_BAIXA,
IDLAN,
DATAVENCIMENTO,
LOGIN_USUARIO,
PARCELA,
Modalidade,
CPF,
Dias_Atraso,
[CONSIDERAR EXCECAO],
ATIVIDADE,
FORMADEPAGAMENTO,
IDPERLET,
DTINICIO,
DTFIM,
DATA_INVALIDACAO_PERIODO,
DT_ALT_PERIODO,
IDHABILITACAOFILIAL,
IDHABILITACAOFILIAL2 AS IDHABILITACAOFILIAL1
--IDHABILITACAOFILIAL1

FROM {database}..TB_GI_HISTORICO_BAIXAS_2025_v2 (NOLOCK)
""",conn)

conn.close()

sp_crefisa.salvar_dataframe(df_Historico_Baixas, '/04 - Toscana/04 - Cobrança/07 - Histórico de Baixa', 'Historico_Baixas.xlsx')
sp_crefisa.salvar_dataframe(df_Historico_Baixas, '/01 - Financeiro/05 - Histórico Baixa', 'Historico_Baixas.xlsx')

sp_fam.salvar_dataframe(df_Historico_Baixas, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/7 - Histórico de Baixa', 'Historico_Baixas.xlsx')
sp_fam.salvar_dataframe(df_Historico_Baixas, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/5 - Histórico Baixa', 'Historico_Baixas.xlsx')