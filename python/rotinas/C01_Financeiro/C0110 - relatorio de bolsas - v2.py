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

bolsas2026 = pd.read_sql("""      
select * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_BOLSAS_PBI
where PERIODO_LETIVO like '%2026%'
""", conn)    

bolsas2025 = pd.read_sql("""      
select * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_BOLSAS_PBI
where PERIODO_LETIVO like '%2025%'
""", conn)    

bolsas2024 = pd.read_sql("""
select * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_BOLSAS_PBI
where PERIODO_LETIVO like '%2024%'
""", conn)    

bolsas2023 = pd.read_sql("""     
select * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_BOLSAS_PBI
where PERIODO_LETIVO like '%2023%'
""", conn)
                                                          
bolsas2022 = pd.read_sql("""         
select * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_BOLSAS_PBI
where PERIODO_LETIVO like '%2022%'
""", conn)
                                   
                                   
bolsas2021 = pd.read_sql("""   
select * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_BOLSAS_PBI
where PERIODO_LETIVO like '%2021%'            
""", conn)
  
conn.close()

nomeDoArquivo = 'Bolsas.xlsx'

output = BytesIO()

with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
    bolsas2026.to_excel(writer, sheet_name='2026', index=False)
    bolsas2025.to_excel(writer, sheet_name='2025', index=False)
    bolsas2024.to_excel(writer, sheet_name='2024', index=False)
    bolsas2023.to_excel(writer, sheet_name='2023', index=False)
    bolsas2022.to_excel(writer, sheet_name='2022', index=False)
    bolsas2021.to_excel(writer, sheet_name='2021', index=False)
    

output.seek(0)

sp_fam.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/1 - Central de Atividades/1 - Periodico/1 - Financeiro/10 - Bolsas'
)

sp_crefisa.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/01 - Financeiro/10 - Bolsas'
)