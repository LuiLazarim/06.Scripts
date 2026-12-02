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

Parcelas2024 = pd.read_sql(f"""
select DISTINCT
    CURSO,
    CODPERLET,
    p.RA,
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
    VALORORIGINAL,
    DOCUMENTO,
    STATUS_LCTO,
    CODPLANOPGTO,
    replace(cast(VALORBAIXA as decimal(10,2)),'.',',') VALORBAIXA,
    replace(cast(VALORD9 as decimal(10,2)),'.',',') VALORD9,
    replace(cast(VALOROP4 as decimal(10,2)),'.',',') VALOROP4,
    replace(cast(PERC4 as decimal(10,2)),'.',',') PERC4,
    replace(cast(VALOROP7 as decimal(10,2)),'.',',') VALOROP7,
    replace(cast(PERC7 as decimal(10,2)),'.',',') PERC7,
    p.CODFILIAL,
    MATRICULA,
    BAIXA,
    psi.FOLHAPAG,
    PERIODO_MAT,
    CODCCUSTO
from {database}..VW_TB_GI_COB_PARCELAS_FAM p WITH (NOLOCK)
    inner join openquery([DTOTVS02],'SELECT * FROM SHABILITACAOALUNOCOMPL WITH (NOLOCK)') psi  on  psi.RA collate SQL_Latin1_General_CP1_CI_AI = p.RA and p.IDHABILITACAOFILIAL = psi.IDHABILITACAOFILIAL
where CODPERLET like '%2024%'
""",conn)

Parcelas2025 = pd.read_sql(f"""
select DISTINCT
    CURSO,
    CODPERLET,
    p.RA,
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
    VALORORIGINAL,
    DOCUMENTO,
    STATUS_LCTO,
    CODPLANOPGTO,
    replace(cast(VALORBAIXA as decimal(10,2)),'.',',') VALORBAIXA,
    replace(cast(VALORD9 as decimal(10,2)),'.',',') VALORD9,
    replace(cast(VALOROP4 as decimal(10,2)),'.',',') VALOROP4,
    replace(cast(PERC4 as decimal(10,2)),'.',',') PERC4,
    replace(cast(VALOROP7 as decimal(10,2)),'.',',') VALOROP7,
    replace(cast(PERC7 as decimal(10,2)),'.',',') PERC7,
    p.CODFILIAL,
    MATRICULA,
    BAIXA,
    psi.FOLHAPAG,
    PERIODO_MAT,
    CODCCUSTO
from {database}..VW_TB_GI_COB_PARCELAS_FAM p WITH (NOLOCK)
    inner join openquery([DTOTVS02],'SELECT * FROM SHABILITACAOALUNOCOMPL WITH (NOLOCK)') psi  on  psi.RA collate SQL_Latin1_General_CP1_CI_AI = p.RA and p.IDHABILITACAOFILIAL = psi.IDHABILITACAOFILIAL
where CODPERLET like '%2025%'
""",conn)

Parcelas2026 = pd.read_sql(f"""
select DISTINCT
    CURSO,
    CODPERLET,
    p.RA,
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
    VALORORIGINAL,
    DOCUMENTO,
    STATUS_LCTO,
    CODPLANOPGTO,
    replace(cast(VALORBAIXA as decimal(10,2)),'.',',') VALORBAIXA,
    replace(cast(VALORD9 as decimal(10,2)),'.',',') VALORD9,
    replace(cast(VALOROP4 as decimal(10,2)),'.',',') VALOROP4,
    replace(cast(PERC4 as decimal(10,2)),'.',',') PERC4,
    replace(cast(VALOROP7 as decimal(10,2)),'.',',') VALOROP7,
    replace(cast(PERC7 as decimal(10,2)),'.',',') PERC7,
    p.CODFILIAL,
    MATRICULA,
    BAIXA,
    psi.FOLHAPAG,
    PERIODO_MAT,
    CODCCUSTO
from {database}..VW_TB_GI_COB_PARCELAS_FAM p WITH (NOLOCK)
    inner join openquery([DTOTVS02],'SELECT * FROM SHABILITACAOALUNOCOMPL WITH (NOLOCK)') psi  on  psi.RA collate SQL_Latin1_General_CP1_CI_AI = p.RA and p.IDHABILITACAOFILIAL = psi.IDHABILITACAOFILIAL
where CODPERLET like '%2026%'
""",conn)

nomeDoArquivo = 'Parcelas.xlsx'

output = BytesIO()

with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
    Parcelas2026.to_excel(writer, sheet_name='2026', index=False)
    Parcelas2025.to_excel(writer, sheet_name='2025', index=False)
    Parcelas2024.to_excel(writer, sheet_name='2024', index=False)

output.seek(0)

sp_fam.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/1 - Central de Atividades/1 - Periodico/1 - Financeiro/12 - Parcelas Financeiro'
)

sp_crefisa.upload_buffer(
    output,
    nome_arquivo=nomeDoArquivo,
    pasta_sharepoint='/01 - Financeiro/12 - Parcelas Financeiro'
)