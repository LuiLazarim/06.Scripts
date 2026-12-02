#!/usr/bin/env python
# coding: utf-8

"""
Created on 15-12-2025

@author: 052757
"""

# # Importe de biblioteca

# In[]:

import pandas as pd
from datetime import datetime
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
            f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}"
        )
    except Exception as e:
        print(f"Erro ao conectar no banco: {e}")

# ### Extração dos dados

# In[]:
  
pagamentos = pd.read_sql(f"""
SELECT DISTINCT 
	INSC.RA, 
	TRANS.VALORPAGAMENTO, 
	TRANS.TID, 
	TRANS.RECCREATEDON, 
	TRANS.MENSAGEM 
FROM DBPSFAM..PSTRANSACAOPGTO TRANS WITH (NOLOCK)
	INNER JOIN DBPSFAM..PSLAN LAN WITH (NOLOCK) 
		ON LAN.CODPSLAN = TRANS.CODPSLAN
		AND LAN.CODCOLIGADA = TRANS.CODCOLIGADA
	INNER JOIN DBPSFAM..PSINSCRICAO INSC WITH (NOLOCK)
		ON LAN.CODPSINSCRICAO = INSC.CODPSINSCRICAO
		AND LAN.CODCOLIGADA = INSC.CODCOLIGADA
WHERE 
	TRANS.STATUS = 2
	AND INSC.RA IS NOT NULL
	AND INSC.CODCOLIGADA = 1
	AND TRANS.RECCREATEDON >= '2024-01-01'
""", conn)

pagamentos_pix = pd.read_sql(f"""
SELECT DISTINCT 
	INSC.RA,
	CAST(TRANSPIX.PROOFOFSALE AS INT) AS NSU,
	TRANSPIX.VALORPAGAMENTO AS VALOR,
	TRANSPIX.RECCREATEDON AS DATA_PAGAMENTO,
	PS.CPF	
FROM DBPSFAM..PSINSCRICAO INSC WITH (NOLOCK)
	INNER JOIN DBPSFAM..PSLAN LAN WITH (NOLOCK) 
		ON LAN.CODPSINSCRICAO = INSC.CODPSINSCRICAO
		AND LAN.STATUSLAN = 1
	INNER JOIN DBPSFAM..PSPESSOA PS WITH (NOLOCK)
		ON PS.CODPSPESSOA = INSC.CODPSPESSOA
	INNER JOIN DBPSFAM..PSLANBAIXA BAIXA WITH (NOLOCK)
		ON BAIXA.CODPSLAN = LAN.CODPSLAN
	INNER JOIN DBPSFAM..PSTRANSACAOPGTOPIX TRANSPIX WITH (NOLOCK)
		ON TRANSPIX.CODPSPAGTO = BAIXA.CODPSPAGTO
WHERE VALORPAGAMENTO > '0,01'
""", conn)

conn.close()

# ### Exportação dos dados

# In[]:

hoje = datetime.today().strftime('%Y%m%d')
nome_arquivo = f'Pagamentos_Realizados_pix_v2 {hoje}.xlsx'
sp_crefisa.salvar_dataframe(pagamentos, '/01 - Financeiro/07 - Pagamentos Realizados', nome_arquivo)
sp_fam.salvar_dataframe(pagamentos, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/7 - Pagamentos Realizados', nome_arquivo)

# In[]:

hoje = datetime.today().strftime('%Y%m%d')
nome_arquivo = f'Pagamentos_Realizados_v2 {hoje}.xlsx'
sp_crefisa.salvar_dataframe(pagamentos, '/01 - Financeiro/07 - Pagamentos Realizados', nome_arquivo)
sp_fam.salvar_dataframe(pagamentos, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/7 - Pagamentos Realizados', nome_arquivo)





  

  


