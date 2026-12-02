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

# ### Extração dos dados

# In[]:
    
df_amigo_indica = pd.read_sql(""" 
select DISTINCT
I.RA,
L.NOME,
S.CODPERLET,
I.CODPSINSCRICAO AS NUMERO_INSCRICAO,
B.NOME AS CONVENIO,
I.RECCREATEDON AS DATA_INSCRICAO,
C.NOME AS CURSO,
VW.TIPO_CURSO AS MODALIDADE,
CASE WHEN
VW.TIPOMATRICULA IN ('MATRICULA','MATRÍCULA') THEN 'CALOURO' ELSE 'VETERANO'
END AS CALOURO_VETERANO,
VW.DTMATRICULA,
ISNULL(ISNULL(PP.TELEFONE1,PP.TELEFONE2),PP.TELEFONE3) AS TELEFONE,
B.CODBOLSA,
BA.CODCONTRATO,
case when
BA.ATIVA = 'S' THEN 'ATIVA' ELSE 'INATIVA'
END AS STATUS_BOLSA_ATIVA,
ISNULL(ISNULL(L.CONSULTORORIGEM, L.IDCONSULTOR),I.IDCONSULTOR) AS IDCONSULTOR
from DBPSFAM..PSLEAD L WITH (NOLOCK)
LEFT JOIN DBPSFAM..PSINSCRICAO i WITH (NOLOCK) ON I.CODPSINSCRICAO = L.CODPSINSCRICAO
INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SCURSO C WITH (NOLOCK) ON C.CODCURSO = I.CODCURSO
INNER JOIN DBPSFAM..PSTELEFONE T WITH (NOLOCK) ON T.CODPSPESSOA = I.CODPSPESSOA
INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SPLETIVO S WITH (NOLOCK) ON S.IDPERLET = I.IDPERLET
LEFT JOIN DBPSFAM..PSBOLSA B WITH (NOLOCK) ON B.CODBOLSA = I.CODBOLSA
INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SBOLSAALUNO BA WITH (NOLOCK) ON BA.RA = I.RA AND BA.IDPERLET = I.IDPERLET AND BA.CODBOLSA = B.CODBOLSA
INNER JOIN DB_INFO_GERENCIAIS_FAM..[VW_BI_MATRICULAS_FAM_GI] VW WITH (NOLOCK) ON 
VW.RA collate Latin1_General_CI_AS = I.RA AND 
VW.IDPERLET = I.IDPERLET AND 
VW.CODCURSO collate SQL_Latin1_General_CP1_CI_AI = I.CODCURSO
INNER JOIN openquery([DTOTVS02],'SELECT * FROM PPESSOA WITH (NOLOCK)') PP ON PP.CPF collate SQL_Latin1_General_CP1_CI_AI = VW.CPF
INNER JOIN openquery([DTOTVS02],'SELECT * FROM SBOLSA  WITH (NOLOCK)')  SB ON SB.CODBOLSA = BA.CODBOLSA
where B.NOME like '%AMIGO INDICA%' 
AND SB.NOME like '%AMIGO INDICA%'
""", conn)

conn.close()
                        
# ### Exportação dos dados

# In[]:

sp_crefisa.salvar_dataframe(df_amigo_indica,'/01 - Financeiro/01 - Amigo Indica','Amigo_Indica.xlsx')

sp_fam.salvar_dataframe(df_amigo_indica, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/1 - Amigo Indica', 'Amigo_Indica.xlsx')