#!/usr/bin/env python
# coding: utf-8

"""
Created on 15-12-2025

@author: 052757
"""

# # Importe de biblioteca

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

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format

# # Pré-processamento dos dados

# ### Configuração de conexões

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

# ### Extração dos dados

Sql = pd.read_sql(f""" 
SELECT CONCAT(      
'TELEFONE;'
,'PRI_NOME;'
,'CPF;'
,'SITUACAO;'
,'MODALIDADE;'
,'CURSO;'
,'SEMESTRE;'
,'ATRASO;'
,'SALDO_ORIG;'
,'IDADE;'
,'UF;'
,'OCUPACAO;'
,'ESTADO CIVIL;'
,'SEXO;'
,'LISTA_;',
'EMAIL;',
'DOCUMENTO;',
'COCONTRATO'
)      
UNION ALL      
select       
DISTINCT CONCAT(      
isnull(p.TELEFONE1,p.telefone2) , ';' 
,LEFT(t.NOME_ALUNO,CHARINDEX(' ',t.NOME_ALUNO + ' ')-1), ';' 
,t.CPF, ';'
,t.ATIVIDADE, ';'
,m.TIPO_CURSO, ';'
,t.CURSO, ';'
,m.PERIODO, ';'
,t.Dias_Atraso, ';'
,t.VALOR_ORIGINAL, ';'
,datediff(year,p.DTNASCIMENTO,getdate()) , ';'
,p.ESTADO collate SQL_Latin1_General_CP1_CI_AI, ';' 
,'-', ';'
,P.ESTADOCIVIL, ';'
,p.SEXO collate SQL_Latin1_General_CP1_CI_AI ,';'
 
,'FAM COBRANÇA','_',CONVERT(VARCHAR(10), GETDATE(), 112) ,';'   
,p.EMAIL ,';'
,t.TIPO_DOCUMENTO,';'
,par.CODCONTRATO
)      
from {database}..VW_GI_LANCAMENTOS_INAD_PY_2023v2 t (NOLOCK) 
left join OPENQUERY([DTOTVS02],'select * from ppessoa (NOLOCK)') p
on p.CPF collate SQL_Latin1_General_CP1_CI_AI = t.CPF  collate SQL_Latin1_General_CP1_CI_AI
  --LEFT JOIN
  -- corporerm..EPROFISS m
--  on p.CODPROFISSAO = m.CODCLIENTE
 
   left join OPENQUERY([DTOTVS02],'select * from SCONTRATO (NOLOCK)') par on par.ra collate Latin1_General_CI_AS = t.RA collate Latin1_General_CI_AS and par.IDPERLET = t.IDPERLET
   left join {database}..tb_bi_matriculas m (NOLOCK)
   ON m.RA COLLATE Latin1_General_CI_AS = t.RA COLLATE Latin1_General_CI_AS
AND t.IDPERLET = m.IDPERLET
AND m.CURSO COLLATE Latin1_General_CI_AS = t.CURSO COLLATE Latin1_General_CI_AS
WHERE 
t.CPF collate SQL_Latin1_General_CP1_CI_AI not in 
(select n.cpf collate SQL_Latin1_General_CP1_CI_AI from  OPENQUERY([DTOTVS02],'select * from dbo.VW_COLCHAO_QUEBRA (NOLOCK)') n where n.cpf collate SQL_Latin1_General_CP1_CI_AI = t.CPF collate SQL_Latin1_General_CP1_CI_AI and n.STATUS_ACORDO = 'Em Andamento')
--and m.cpf = '44590244896'
--len(TELEFONE) >= 9 
--and cast(t.VAR_1 as decimal(12,2)) >= '850,00'
--and var3 between  1 and 2000
--and cast(t.var_1 as decimal(12,2)) between '350.00 ' and '499.99'
--par.DTVENCIMENTO >= '2012-01-01 00:00:00'

""",conn) 

conn.close()

sp_fam.salvar_dataframe(Sql,'/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/4 - Extra Judicial 2','ACAO_JUDICIAL_EXTRAJUDICIAL.xlsx')
sp_crefisa.salvar_dataframe(Sql,'/04 - Toscana/04 - Cobrança/04 - Extra Judicial 2','ACAO_JUDICIAL_EXTRAJUDICIAL.xlsx')