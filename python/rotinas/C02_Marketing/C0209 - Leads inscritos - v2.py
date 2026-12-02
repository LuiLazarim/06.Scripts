import pandas as pd
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings
from datetime import datetime

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'C0209'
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

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_FAM')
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
            conn.timeout = 600
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")


    leads = pd.read_sql("""
    select distinct

    CODPSLEAD,
    NOME,
    CELULAR,
    EMAIL,
    case when ACEITEPOLITICADEPRIVACIDADE = 1 then 'SIM'else 'Não' END as ACEITEPOLITICADEPRIVACIDADE,
    case when ACEITEPOLITICADEUSODEDADOS  = 1 then 'SIM'else 'Não' END as ACEITEPOLITICADEUSODEDADOS,
    case when ACEITENOTIFICACOESPROMOEMAIL  = 1 then 'SIM'else 'Não' END as ACEITENOTIFICACOESPROMOEMAIL,
    case when ACEITENOTIFICACOESPROMOFONE  = 1 then 'SIM'else 'Não' END as ACEITENOTIFICACOESPROMOFONE,
    UTMSOURCE,
    UTMCAMPAIGN,
    RECCREATEDON DATA_LEAD,
    TELEFONE,
    CODPSINSCRICAO,
    CODPSSISTEMA,
    IDCONSULTOR,
    CONSULTORORIGEM,
    CAMPANHA,
    UTMMEDIUM,
    LINKORIGEM

    from DBPSFAM..PSLEAD leads WITH (NOLOCK)
    where leads.CODPSINSCRICAO is null

    and convert(date,leads.reccreatedon,103) >= '2024-08-29 00:00:00'


    and leads.NOME collate Latin1_General_CI_AS not in (
    select distinct NOME from DBPSFAM..PSINSCRICAO m (NOLOCK)
    where m.CODPSINSCRICAO = leads.CODPSINSCRICAO)
    """,conn)

    conn.close()

    sp_crefisa.salvar_dataframe(leads, '/02 - Marketing/09 - FAM Inscritos Leads', 'Fam_inscritos_leads.xlsx')

    sp_fam.salvar_dataframe(leads, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/9 - FAM Inscritos Leads', 'Fam_inscritos_leads.xlsx')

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
