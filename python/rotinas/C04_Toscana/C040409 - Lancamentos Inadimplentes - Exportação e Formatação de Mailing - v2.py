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
from datetime import datetime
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

conn.execute(f"EXEC {database}..SP_TB_GI_LANCAMENTOS_INAD_PY_2023v2")

conn.execute(f"EXEC {database}..PRC_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR")

sql = pd.read_sql(f"""   
select 
    ra + ' ' as ra,
    cpf + ' ' as CPF,
    nome + ' ' as NOME, 
    tipo_mailing + ' ' as TIPO_MAILING, 
    dias_atraso + ' ' as DIAS_ATRASO, 
    replace(valor_aberto,'.',',')+ ' ' as valor_aberto , 
    nome_mailing + ' ' as nome_mailing, 
    convert(varchar ,data_atualizacao,103)  + ' ' as  DATA
FROM {database}..TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2
""",conn)

conn.close()

hoje = datetime.today().strftime('%Y%m%d')
nome_arquivo = f'lancamentos_inadimplencia_ {hoje}.csv'
sp_crefisa.salvar_dataframe(sql, '/04 - Toscana/04 - Cobrança/09 - Inadimplentes Cobrança', nome_arquivo)
sp_fam.salvar_dataframe(sql, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/9 - Inadimplentes Cobrança', nome_arquivo)