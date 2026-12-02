# # Importe de biblioteca

# In[]:

import pandas as pd
import sys
import os
import psutil
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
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

Reembolso = pd.read_sql("""
SELECT
	M.IDMOV AS Identificador,
	M.CODTMV AS [Tipo do Movtº],
	M.CODFILIAL AS Filial,
	M.DATAEMISSAO AS [Data Emissão],
	M.NUMEROMOV AS [Nº do Movimento],
	M.CODCFO AS Fornecedor,
	CF.NOMEFANTASIA AS [Nome Fantasia Cli/For],
	CF.CGCCFO AS [CPF/CNPJ],
	CF.CODETD AS [UF Cli/For],
	M.CODCCUSTO AS [Centro de Custo], 
	M.CODTB1FAT AS [Cod. Classif. Contabil],
	CC.DESCRICAO AS [Classif. Contabil],
	M.USUARIOCRIACAO AS [Usuário de Criação],
	CASE M.STATUS 
		 WHEN 'C' THEN 'Cancelado'
		 WHEN 'A' THEN 'Pendente'
		 WHEN 'F' THEN 'Recebido'
		 WHEN 'G' THEN 'Parcialmente Recebido'
	END AS [Status],
	M.VALORBRUTO AS [Valor Bruto Original],
	C.NOME AS [Centro de Custo],
	T.NOME AS [Tipo de Movimento]
FROM DTOTVS02.CKGWZO_170332_RM_PD.DBO.TMOV M with (NOLOCK)
	INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.FCFO CF with (NOLOCK) ON M.CODCOLCFO = CF.CODCOLIGADA AND M.CODCFO = CF.CODCFO
	INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.TTB1 CC with (NOLOCK) ON M.CODCOLIGADA = CC.CODCOLIGADA AND M.CODTB1FAT = CC.CODTB1FAT
	INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.GCCUSTO C with (NOLOCK) ON M.CODCOLIGADA = C.CODCOLIGADA AND M.CODCCUSTO = C.CODCCUSTO
	INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.TTMV T with (NOLOCK) ON M.CODCOLIGADA = T.CODCOLIGADA AND M.CODTMV = T.CODTMV
WHERE M.CODCOLIGADA = 1
	AND M.CODTMV = '1.1.16'
""",conn)

conn.close()

sp_fam.salvar_dataframe(Reembolso,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/19 - Reembolso','Reembolso.xlsx')
sp_crefisa.salvar_dataframe(Reembolso,'/01 - Financeiro/19 - Reembolso','Reembolso.xlsx')