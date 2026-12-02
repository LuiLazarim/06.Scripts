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
        

fechament_cob = pd.read_sql("""
SELECT * FROM OPENQUERY([DTOTVS02], '
SELECT DISTINCT
    flan.CODCFO,
    FACORDO.IDACORDO AS [ID_Acordo],
    FACORDO.RECCREATEDON AS [Data_do_Acordo],
    FLAN.USUARIOCRIACAO AS [Matricula_Usuario_Criacao],
    CASE WHEN FLAN.USUARIOCRIACAO = (
        SELECT TOP 1 GUSRPERFIL.CODUSUARIO FROM GUSRPERFIL
        WHERE (GUSRPERFIL.CODPERFIL = ''1040 - PFOperII'' OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'')
        AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO
    ) THEN GUSUARIO.NOME ELSE ''Não Toscana'' END AS [Usuario_de_Criacao],
    CASE WHEN FLAN.USUARIOCRIACAO = (
        SELECT TOP 1 GUSRPERFIL.CODUSUARIO FROM GUSRPERFIL
        WHERE (GUSRPERFIL.CODPERFIL = ''1040 - PFOperII'' OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'')
        AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO
    ) THEN ''Produção Toscana'' ELSE ''produção Não Toscana'' END AS [Tipo_Producao],
    FLAN.DATABAIXA AS [Data_Baixa],
    CAST(FLAN.VALORORIGINAL AS FLOAT) AS [Valor],
    FTEMPLATEACORDO.DESCRICAO AS [Template_Acordo],
    ''BAIXADOS'' AS TIPO_PROCESSO
FROM FLAN WITH (NOLOCK)
INNER JOIN FACORDOREL WITH (NOLOCK) ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA AND FLAN.IDLAN = FACORDOREL.IDLAN AND FACORDOREL.CLASSIFICACAO = 2
INNER JOIN FACORDO WITH (NOLOCK) ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA AND FACORDOREL.IDACORDO = FACORDO.IDACORDO
INNER JOIN FTEMPLATEACORDO WITH (NOLOCK) ON FACORDO.CODCOLIGADA = FTEMPLATEACORDO.CODCOLIGADA AND FACORDO.IDTEMPLATEACORDO = FTEMPLATEACORDO.IDTEMPLATEACORDO
INNER JOIN GUSUARIO WITH (NOLOCK) ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO
INNER JOIN FCFO WITH (NOLOCK) ON FCFO.CODCFO = FLAN.CODCFO AND FLAN.CODCOLCFO = FCFO.CODCOLIGADA
INNER JOIN FLANBAIXA WITH (NOLOCK) ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA AND FLAN.IDLAN = FLANBAIXA.IDLAN AND FLANBAIXA.STATUS <> 1
WHERE FLAN.DATABAIXA >= ''2024-12-01 00:00:00.000''
AND NOT EXISTS (
    SELECT 1 FROM FFAT FAT_CONTROLE WITH (NOLOCK)
    INNER JOIN FLAN LAN_CONTROLE WITH (NOLOCK) ON FAT_CONTROLE.CODCOLIGADA = LAN_CONTROLE.CODCOLIGADA AND FAT_CONTROLE.IDFAT = LAN_CONTROLE.IDFAT
    WHERE LAN_CONTROLE.NFOUDUP = 1 AND LAN_CONTROLE.CODCOLIGADA = FLAN.CODCOLIGADA AND LAN_CONTROLE.IDLAN = FLAN.IDLAN
) AND FLANBAIXA.CODEVENTOBAIXA = 39
GROUP BY FACORDO.IDACORDO, FACORDO.RECCREATEDON, FLAN.USUARIOCRIACAO, GUSUARIO.NOME, FLAN.DATABAIXA, FLAN.DATAPAG, FLAN.VALORORIGINAL, FTEMPLATEACORDO.DESCRICAO, FLANBAIXA.CODEVENTOBAIXA, FLAN.IDLAN, flan.CODCFO
') h
UNION
SELECT * FROM OPENQUERY([DTOTVS02], '
SELECT DISTINCT 
    flan.CODCFO,
    FACORDO.IDACORDO AS [ID_Acordo],
    FACORDO.RECCREATEDON AS [Data_do_Acordo],
    FLAN.USUARIOCRIACAO AS [Matricula_Usuario_Criacao],
    CASE WHEN FLAN.USUARIOCRIACAO = (
        SELECT TOP 1 GUSRPERFIL.CODUSUARIO FROM GUSRPERFIL WITH (NOLOCK)
        WHERE (GUSRPERFIL.CODPERFIL = ''1040 - PFOperII'' OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'')
        AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO
    ) THEN GUSUARIO.NOME ELSE ''Não Toscana'' END AS [Usuario_de_Criacao],
    CASE WHEN FLAN.USUARIOCRIACAO = (
        SELECT TOP 1 GUSRPERFIL.CODUSUARIO FROM GUSRPERFIL
        WHERE (GUSRPERFIL.CODPERFIL = ''1040 - PFOperII'' OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'')
        AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO
    ) THEN ''Produção Toscana'' ELSE ''produção Não Toscana'' END AS [Tipo_Producao],
    TAB_FATURA.DATAEMISSAO,
    CAST(TAB_FATURA.[Valor Original] AS FLOAT) AS [Valor],
    FTEMPLATEACORDO.DESCRICAO AS [Template_Acordo],
    ''FATURADOS'' AS TIPO_PROCESSO
FROM FLAN (NOLOCK)
INNER JOIN FACORDOREL (NOLOCK) ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA AND FLAN.IDLAN = FACORDOREL.IDLAN AND FACORDOREL.CLASSIFICACAO = 2
INNER JOIN FACORDO (NOLOCK) ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA AND FACORDOREL.IDACORDO = FACORDO.IDACORDO
INNER JOIN FTEMPLATEACORDO (NOLOCK) ON FACORDO.CODCOLIGADA = FTEMPLATEACORDO.CODCOLIGADA AND FACORDO.IDTEMPLATEACORDO = FTEMPLATEACORDO.IDTEMPLATEACORDO
INNER JOIN GUSUARIO (NOLOCK) ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO
INNER JOIN (
    SELECT FFAT.CODCOLIGADA, FFAT.IDFAT, FFAT.DATAEMISSAO, SUM(FLAN.VALORORIGINAL) [Valor Original]
    FROM FFAT (NOLOCK) INNER JOIN FLAN (NOLOCK) ON FFAT.CODCOLIGADA = FLAN.CODCOLIGADA AND FFAT.IDFAT = FLAN.IDFAT
    WHERE FLAN.NFOUDUP = 2
    GROUP BY FFAT.CODCOLIGADA, FFAT.IDFAT, FFAT.DATAEMISSAO
) TAB_FATURA ON FLAN.CODCOLIGADA = TAB_FATURA.CODCOLIGADA AND FLAN.IDFAT = TAB_FATURA.IDFAT
INNER JOIN FCFO (NOLOCK) ON FCFO.CODCFO = FLAN.CODCFO AND FLAN.CODCOLCFO = FCFO.CODCOLIGADA
WHERE NFOUDUP = 1 AND TAB_FATURA.DATAEMISSAO >= ''2024-12-01 00:00:00.000''
') w
""",conn)

conn.close()

sp_fam.salvar_dataframe(fechament_cob,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/18 - Cobrança Toscana','Cobrança Toscana.xlsx')
sp_crefisa.salvar_dataframe(fechament_cob,'/01 - Financeiro/18 - Cobrança Toscana','Cobrança Toscana.xlsx')