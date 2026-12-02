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
        
definir_prioridade("BAIXA")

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
        

Fechament_cob_2 = pd.read_sql("""        
SELECT * FROM OPENQUERY([DTOTVS02],'
WITH 
BASE AS (
	SELECT distinct
		  _LAN.IDLAN
		, _LAN.CODCFO AS CODCFO
		, _LAN.CODMOVIMENTO AS CODMOVIMENTO
		, _LAN.CPF AS CPF
		, _LAN.CODFILIAL AS CODFILIAL
		, _LAN.NOME	AS NOME
		, _LAN.ENDERECO	AS ENDERECO
		, _LAN.BAIRRO AS BAIRRO
		, _LAN.CIDADE AS CIDADE
		, _LAN.ESTADO AS ESTADO
		, _LAN.CEP AS CEP
		, _LAN.DATAVENCIMENTO AS DATAVENCIMENTO
		, _OPERACAO.DESCRICAO AS OPERACAO
		, _OCORRENCIA.DESCRICAO AS OCORRENCIA
		, _MOVIMENTOOCORRENCIA.DATAMOVIMENTO AS DATAMOVIMENTO
		, _REMESSA.ARQUIVOREMESSA AS ARQUIVOREMESSA
		, _REMESSA.ARQUIVORETORNO AS ARQUIVORETORNO
		,row_number() over(partition by _LAN.IDLAN,_LAN.CODCFO,_LAN.CPF order by _OCORRENCIA.DESCRICAO desc) new
	FROM ZMDSCPC_LAN AS _LAN (NOLOCK)
		INNER JOIN ZMDSCPC_MOVIMENTO AS _MOVIMENTO  (NOLOCK)
			ON _LAN.CODMOVIMENTO = _MOVIMENTO.CODMOVIMENTO
			AND _LAN.CODCOLIGADA = _MOVIMENTO.CODCOLIGADA
		INNER JOIN ZMDSCPC_REMESSA AS _REMESSA  (NOLOCK)
			ON _REMESSA.CODREMESSA = _MOVIMENTO.CODREMESSA
			AND _REMESSA.CODCOLIGADA = _MOVIMENTO.CODCOLIGADA
		INNER JOIN ZMDSCPC_OPERACAO AS _OPERACAO  (NOLOCK)
			ON _OPERACAO.CODOPERACAO = _MOVIMENTO.CODOPERACAO
		INNER JOIN ZMDSCPC_MOVIMENTOOCORRENCIA AS _MOVIMENTOOCORRENCIA  (NOLOCK)
			ON _MOVIMENTOOCORRENCIA.CODMOVIMENTO = _MOVIMENTO.CODMOVIMENTO
			AND _MOVIMENTOOCORRENCIA.CODREMESSA = _REMESSA.CODREMESSA
		INNER JOIN ZMDSCPC_OCORRENCIA AS _OCORRENCIA  (NOLOCK)
			ON _OCORRENCIA.CODOCORRENCIA = _MOVIMENTOOCORRENCIA.CODOCORRENCIA
),
MAIOR AS (
	SELECT distinct
		_LAN.CODCFO, 
		MAX(_MOVIMENTOOCORRENCIA.DATAMOVIMENTO) AS DATAMOVIMENTO
	FROM ZMDSCPC_LAN AS _LAN (NOLOCK)
		INNER JOIN ZMDSCPC_MOVIMENTO AS _MOVIMENTO (NOLOCK) ON _LAN.CODMOVIMENTO = _MOVIMENTO.CODMOVIMENTO AND _LAN.CODCOLIGADA	= _MOVIMENTO.CODCOLIGADA
		INNER JOIN ZMDSCPC_MOVIMENTOOCORRENCIA AS _MOVIMENTOOCORRENCIA (NOLOCK) ON _MOVIMENTOOCORRENCIA.CODMOVIMENTO = _MOVIMENTO.CODMOVIMENTO AND _MOVIMENTOOCORRENCIA.CODREMESSA = _MOVIMENTO.CODREMESSA
	GROUP BY _LAN.CODCFO
),
RA1 AS (
	SELECT IDLAN, RA
	FROM SPARCELA P (NOLOCK)
		LEFT JOIN SLAN L (NOLOCK) ON P.CODCOLIGADA=L.CODCOLIGADA AND P.IDPARCELA=L.IDPARCELA
),
RA2 AS (
	SELECT DISTINCT _LAN.CODCFO, SALUNO.RA
	FROM ZMDSCPC_LAN AS _LAN (NOLOCK)
		INNER JOIN ZMDSCPC_MOVIMENTO AS _MOVIMENTO (NOLOCK) ON _LAN.CODMOVIMENTO = _MOVIMENTO.CODMOVIMENTO AND _LAN.CODCOLIGADA	= _MOVIMENTO.CODCOLIGADA
		INNER JOIN ZMDSCPC_MOVIMENTOOCORRENCIA AS _MOVIMENTOOCORRENCIA (NOLOCK) ON _MOVIMENTOOCORRENCIA.CODMOVIMENTO = _MOVIMENTO.CODMOVIMENTO AND _MOVIMENTOOCORRENCIA.CODREMESSA = _MOVIMENTO.CODREMESSA
		LEFT JOIN SALUNO WITH (NOLOCK) ON _LAN.CODCFO = SALUNO.CODCFO
)
SELECT DISTINCT 
	t.IDLAN,
	t.CODCFO,
	t.CODMOVIMENTO,
	t.CPF,
	t.CODFILIAL,
	 t.RA,
	t.NOME,
	t.ENDERECO,
	t.BAIRRO,
	t.CIDADE,
	t.ESTADO,
	t.CEP,
	t.DATAVENCIMENTO,
	t.OPERACAO,
	t.OCORRENCIA,
	t.DATAMOVIMENTO,
	t.ARQUIVOREMESSA,
	t.ARQUIVORETORNO
FROM(
	SELECT DISTINCT
		BASE.IDLAN,
		BASE.CODCFO,
		BASE.CODMOVIMENTO,
		BASE.CPF,
		BASE.CODFILIAL,
		ISNULL(RA1.RA,RA2.RA) AS RA,
		BASE.NOME,
		BASE.ENDERECO,
		BASE.BAIRRO,
		BASE.CIDADE,
		BASE.ESTADO,
		BASE.CEP,
		BASE.DATAVENCIMENTO,
		BASE.OPERACAO,
		BASE.OCORRENCIA,
		BASE.DATAMOVIMENTO,
		BASE.ARQUIVOREMESSA,
		BASE.ARQUIVORETORNO,
		base.new
	FROM BASE
	INNER JOIN MAIOR ON BASE.CODCFO = MAIOR.CODCFO AND BASE.DATAMOVIMENTO = MAIOR.DATAMOVIMENTO
	LEFT JOIN RA1 ON BASE.IDLAN = RA1.IDLAN
	LEFT JOIN RA2 ON BASE.CODCFO = RA2.CODCFO
	WHERE  new = 1
) t
ORDER BY t.CODCFO
')
""",conn)

conn.close()

sp_fam.salvar_dataframe(Fechament_cob_2,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/16 - Boa Vista','Boa_Vista.xlsx')
sp_crefisa.salvar_dataframe(Fechament_cob_2,'/01 - Financeiro/16 - Boa Vista','Boa_Vista.xlsx')