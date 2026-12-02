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

cursor = conn.cursor()

cursor.execute(f"{database}..SP_GI_ACORDOS_RODRIGO")

cursor.close()

acordo2026 = pd.read_sql(f"""      
select DISTINCT
a.ID_ACORDO,
a.TEMPLATE_ACORDO,
a.CURSO,
a.CODPERLET,
a.RA,
a.NOME,
a.CODCLIFOR,
a.CLIFOR,
a.CODCONTRATO,
a.PARCELA,
a.DTVENCIMENTO,
a.TIPOPARCELA,
a.CODTDO,
a.IDLAN,
h.FORMADEPAGAMENTO,
a.VALORORIGINAL,
a.DOCUMENTO,
a.STATUS_LCTO,
a.CODPLANOPGTO,
a.VALORD9,
h.VALOR_BAIXADO VALORBAIXA,
a.VALOROP4,
a.PERC4,
a.VALOROP7,
a.PERC7,
a.CODFILIAL,
a.MATRICULA,
a.DATA_EMISSAO,
a.BAIXA,
a.IDPERLET
 
from {database}..TB_GI_ACORDOS_PBI a (NOLOCK)
inner join {database}..TB_GI_HISTORICO_BAIXAS_2025_v2 h (NOLOCK)
    on a.ID_ACORDO = h.ID_ACORDO 
    and a.IDPERLET = h.IDPERLET
    and a.RA COLLATE DATABASE_DEFAULT = h.RA COLLATE DATABASE_DEFAULT
    and h.IDLAN = a.IDLAN
where 
DATA_EMISSAO like '%2026%'   
--h.ID_ACORDO = '147929'
order by a.ID_ACORDO,a.CODCONTRATO, a.IDLAN
""", conn)

juracordo2026 = pd.read_sql(f"""                               
select 
ID_ACORDO,
TEMPLATE_ACORDO,
CURSO,
CODPERLET,
RA,
NOME,
CODCLIFOR,
CLIFOR,
CODCONTRATO,
PARCELA,
DTVENCIMENTO,
TIPOPARCELA,
CODTDO,
IDLAN,
FORMADEPAGAMENTO,
replace(cast(VALORORIGINAL as decimal(10,2)),'.',',') VALORORIGINAL,
DOCUMENTO,
STATUS_LCTO,
CODPLANOPGTO,
replace(cast(VALORD9  as decimal(10,2)),'.',',') VALORD9,
replace(cast(VALORBAIXA as decimal(10,2)),'.',',') VALORBAIXA,
replace(cast(VALOROP4  as decimal(10,2)),'.',',') VALOROP4,
replace(cast(PERC4  as decimal(10,2)),'.',',') PERC4,
replace(cast(VALOROP7  as decimal(10,2)),'.',',') VALOROP7,
replace(cast(PERC7  as decimal(10,2)),'.',',') PERC7,
CODFILIAL,
MATRICULA,
DATA_EMISSAO,
BAIXA

from {database}..TB_GI_ACORDOS_PBI WITH (NOLOCK)
where DATA_EMISSAO like '%2026%' 
AND TEMPLATE_ACORDO = 'Acordo Jurídico'
""",conn)

conn.close()

sp_fam.salvar_dataframe(acordo2026, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/13 - Acordo Financeiro', 'Acordos.xlsx')
sp_fam.salvar_dataframe(juracordo2026, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/13 - Acordo Financeiro', 'Acordo_jur.xlsx')

sp_crefisa.salvar_dataframe(acordo2026, '/01 - Financeiro/13 - Acordo Financeiro', 'Acordos.xlsx')
sp_crefisa.salvar_dataframe(juracordo2026, '/01 - Financeiro/13 - Acordo Financeiro', 'Acordo_jur.xlsx')