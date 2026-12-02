import pandas as pd
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
from io import BytesIO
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
database = os.getenv('DB_DATABASE')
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

Extrato_de_Caixa2022 = pd.read_sql("""
select DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where b.[Data de Compensação] BETWEEN '20220101' AND '20221231' 
""", conn)
                           
                           
Extrato_de_Caixa2023 = pd.read_sql("""        
select DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where b.[Data de Compensação] BETWEEN '20230101' AND '20231231'      
 """,conn) 
 
       
Extrato_de_Caixa2024 = pd.read_sql("""        
  select DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where b.[Data de Compensação] BETWEEN '20240101' AND '20241231'      
  """,conn)  
     
       
Extrato_de_Caixa2025 = pd.read_sql("""        
  select DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where b.[Data de Compensação] BETWEEN '20250101' AND '20251231'      
  """,conn) 


Extrato_de_Caixa2026 = pd.read_sql("""        
  select DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where b.[Data de Compensação] BETWEEN '20260101' AND '20261231'      
  """,conn)           
         
   
compensacao_pendente = pd.read_sql("""        
 select  DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where
-- b.[Data de Compensação] BETWEEN '20220101' AND '20221231'   
b.[Data de Compensação] is  null
order by [Data de Compensação]
  """,conn)

conn.close()

output = BytesIO()

with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
  Extrato_de_Caixa2022.to_excel(writer, sheet_name='2022', index=False)  
  Extrato_de_Caixa2023.to_excel(writer, sheet_name='2023', index=False)
  Extrato_de_Caixa2024.to_excel(writer, sheet_name='2024', index=False)
  Extrato_de_Caixa2025.to_excel(writer, sheet_name='2025', index=False)
  Extrato_de_Caixa2026.to_excel(writer, sheet_name='2026', index=False)
  compensacao_pendente.to_excel(writer, sheet_name='Compensacão_Pendente', index=False)

output.seek(0)

nomeDoArquivo = 'Extrato_de_Caixa.xlsx'

sp_fam.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/1 - Central de Atividades/1 - Periodico/1 - Financeiro/11 - Extrato de Caixa'
)

sp_crefisa.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/01 - Financeiro/11 - Extrato de Caixa'
)