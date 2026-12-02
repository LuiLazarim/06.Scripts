# # Importe de biblioteca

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

lancamentos_inad = pd.read_sql(f"""
SELECT DISTINCT
	l.codcfo,
	l.ra,
	l.cpf,
	l.nome,
	l.tipo_mailing,
	l.dias_atraso,
	l.valor_aberto,
	case when v.COBTERCEIRIZADA = 'SIM' then 'ASSESSORIA BARCELOS' else  l.nome_mailing END AS NOME_MAILING,
	l.data_atualizacao
FROM {database}..TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2 l (NOLOCK)
	inner join {database}..TB_gi_lancamentos_inad_py_2023v2 p (NOLOCK)
		ON l.ra collate SQL_Latin1_General_CP1_CI_AS = p.RA collate SQL_Latin1_General_CP1_CI_AS  
	left join OPENQUERY([DTOTVS02],'select distinct IDLAN,COBTERCEIRIZADA from FLANCOMPL (NOLOCK)') v
		ON v.idlan = p.Referencia                          
WHERE l.codcfo not in ('F09206') 
	AND	l.ra collate SQL_Latin1_General_CP1_CI_AS in (
		select DISTINCT RA from {database}..TB_GI_ACORDOS_PBI (NOLOCK)
		where STATUS_LCTO = 'EM ABERTO' and PARCELA= 1 and VALORBAIXA is null  
			and cast(DTVENCIMENTO as datetime) >= GETDATE()-1)
""",conn)

lancamentos_inad_total = pd.read_sql(f"""
SELECT DISTINCT
	l.codcfo,
	l.ra,
	l.cpf,
	l.nome,
	l.tipo_mailing,
	l.dias_atraso,
	l.valor_aberto,
	case when v.COBTERCEIRIZADA = 'SIM' then 'ASSESSORIA BARCELOS' else  l.nome_mailing END AS NOME_MAILING,
	l.data_atualizacao
FROM {database}..TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2 l (NOLOCK)
	inner join {database}..TB_gi_lancamentos_inad_py_2023v2 (NOLOCK) p
		on l.ra collate SQL_Latin1_General_CP1_CI_AS = p.RA collate SQL_Latin1_General_CP1_CI_AS  
	left join OPENQUERY([DTOTVS02],'select distinct IDLAN,COBTERCEIRIZADA from FLANCOMPL (NOLOCK)') v
		on v.idlan = p.Referencia                          
where l.codcfo not in ('F09206') 
	AND	l.ra collate SQL_Latin1_General_CP1_CI_AS in (
		select DISTINCT RA from {database}..TB_GI_ACORDOS_PBI (NOLOCK)
		where  STATUS_LCTO = 'EM ABERTO' and  VALORBAIXA is null  
			and cast(DTVENCIMENTO as datetime) >= GETDATE()-1)
""",conn)

conn.close()

sp_fam.salvar_dataframe(lancamentos_inad,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/20 - Lançamentos inadimplência','lancamentos_inadimplencia_1_parcela.xlsx')

sp_fam.salvar_dataframe(lancamentos_inad_total,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/20 - Lançamentos inadimplência','lancamentos_inadimplencia.xlsx')

sp_crefisa.salvar_dataframe(lancamentos_inad,'/01 - Financeiro/20 - Lançamentos inadimplência','lancamentos_inadimplencia_1_parcela.xlsx')

sp_crefisa.salvar_dataframe(lancamentos_inad_total,'/01 - Financeiro/20 - Lançamentos inadimplência','lancamentos_inadimplencia.xlsx')