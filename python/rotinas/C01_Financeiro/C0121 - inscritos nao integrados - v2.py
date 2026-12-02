#!/usr/bin/env python
# coding: utf-8

"""
Created on 15-12-2025

@author: 052757
"""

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
database = os.getenv('DB_DATABASE_DBPSFAM')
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

# ### Extração dos dados

# In[]:
        
df_inscritosNaoIntegrados = pd.read_sql(f"""
SELECT * 
FROM (
	SELECT 
		NOME, 
		EMAIL, 
		ISNULL(RA,'-') AS RA, 
		case when CODPSAPROVACAO is null then 'NÃO' ELSE 'SIM' END AS 'ETAPA DE CONTRATO',
		case when RA is null then 'NÃO' ELSE 'SIM' END AS 'INTEGROU RA'

	FROM {database}..PSEMAIL (NOLOCK)
		INNER JOIN {database}..PSPESSOA (NOLOCK) ON PSPESSOA.CODPSPESSOA = PSEMAIL.CODPSPESSOA
		inner join {database}..PSINSCRICAO (NOLOCK) on PSPESSOA.CODPSPESSOA = PSINSCRICAO.CODPSPESSOA
	where 
		PSEMAIL.STATUS = 1 
		AND IDCATEGORIAPS = 10 
		AND IDPS = 392 
		AND IDPERLET = 489  
		AND CODPSSTATUSINSCRICAO = 2) F 
WHERE  
	F.RA NOT IN ('P0544877','P0544609')
	and f.RA not in (
		'P0544670',
		'15292',
		'P0545658',
		'P0544733',
		'P0544805',
		'P0545266'
	)
""", conn)

conn.close()

# ### Exportação dos dados

# In[]:

sp_fam.salvar_dataframe(df_inscritosNaoIntegrados, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda', 'inscritos_integr_n_integr.xlsx')

sp_crefisa.salvar_dataframe(df_inscritosNaoIntegrados, '/01 - Financeiro/21 - Inscritos não integrados', 'inscritos_integr_n_integr.xlsx')
sp_crefisa.salvar_dataframe(df_inscritosNaoIntegrados, '/02 - Marketing/11 - Inscritos não integrados', 'inscritos_integr_n_integr.xlsx')
                                  
 
                  
                  