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

var1 = pd.read_sql(f"""
select distinct
IDACORDO,
codigobarra,
isnull(TELEFONE1,TELEFONE2) as TELEFONE,
CPF,
VALOR_PMT as [VALOR DO ACORDO],
PARCELA as NUMERO_DA_PARCELA,
SITUACAO as [PERFIL (ATIVO OU INATIVO)],
TIPO_CURSO as MODALIDADE,
dt_acordo,
CURSO,
PERIODO as SEMESTRE,
'-' as [DIAS EM ATRASO],
DTVENCIMENTO as [DATA DE VENCIMENTO],
t.ESTADO as UF,
RA,
datediff(year, t.DTNASCIMENTO, getdate()) as IDADE,
SEXO,
case 
when datediff(day,getdate(),t.DTVENCIMENTO)='0'  then 'D-0' + t.IPTE
when datediff(day,getdate(),t.DTVENCIMENTO)='3' then 'D-3'
when datediff(day,getdate(),t.DTVENCIMENTO)='5'  then 'D-5'
else  'D-5_1PARCELA' END
 as PERFIL,
Valor_PMT as 'VALOR EM ABERTO',
case 
when datediff(day,getdate(),t.DTVENCIMENTO)='0'  then 'FAM: E hoje o vencimento da parcela ' +cast(parcela as varchar)+ ' do seu acordo FAM. Para regularizar e so pagar o boleto ' + t.IPTE
when datediff(day,getdate(),t.DTVENCIMENTO)='3' then substring(NOME,1,charindex(' ',NOME,1)) +',Nao esqueca: seu acordo FAM vence ' + convert(varchar,t.DTVENCIMENTO, 103) +'. Realize o pagamento ate a data, fique em dia com a FAM e continue impulsionando seu futuro.'
when datediff(day,getdate(),t.DTVENCIMENTO)='5'  then 'Parabens! Seu acordo FAM foi efetivado com vencimento em ' + convert(varchar,t.DTVENCIMENTO, 103) +  ' - ' +  t.IPTE
else  substring(NOME,1,charindex(' ',NOME,1)) + ',A parcela ' + cast(parcela as varchar) + ' do seu acordo FAM vence em ' + convert(varchar,t.DTVENCIMENTO, 103) + ' . ' + t.IPTE  END as FRASE,
'-' DIAS_ATRASO,
NOME,
getdate() DATA_DA_GERACAO,
'-' as IDBOLETO,
t.STATUSLAN
from  (
select 
p.*,
s.RA,
mat.PERIODO,
mat.tipo_curso,
s.curso,
iif(ina.INATIVA = 1, 'INATIVO','ATIVO') SITUACAO,
s.codigobarra,
s.PARCELA,
s.IDACORDO,
s.Dt_Acordo,
s.DTVENCIMENTO,
datediff(day,getdate(),s.DTVENCIMENTO) as RANGE ,
s.STATUS_ACORDO ,
s.Valor_PMT,
boletos.IPTE,
flan.STATUSLAN
from openquery([DTOTVS02],'select * from VW_COLCHAO_QUEBRA (NOLOCK)')s

inner join openquery([DTOTVS02],'select * from ppessoa (NOLOCK)') p
on p.CPF = s.cpf
left join openquery([DTOTVS02],'select * from ZMDSPLETIVOINA (NOLOCK)') ina
on ina.IDPERLET = s.IDPERLET
inner join {database}..TB_BI_MATRICULAS_FAM_GI mat (NOLOCK)
on mat.ra collate Latin1_General_CI_AS = s.RA and s.IDPERLET = mat.idperlet and s.curso collate Latin1_General_CI_AS = mat.curso
 
inner join openquery([DTOTVS02],'select * from FACORDOREL (NOLOCK)') FACORDOREL
on facordorel.IDACORDO = s.IDACORDO
inner join openquery([DTOTVS02],'select * from FLAN (NOLOCK)') FLAN
on flan.IDLAN = facordorel.IDLAN
and facordorel.CLASSIFICACAO = 2 
and month(convert(date,flan.DATAVENCIMENTO,103)) = month(convert(date,getdate(),103))

left join {database}..VW_GI_FAM_COB_HITORICO_BOLETOS boletos (NOLOCK)
on boletos.IDBOLETO = flan.IDBOLETO and 
flan.codigobarra is not null 
and month(convert(date,boletos.DATAVENCIMENTO,103)) = month(convert(date,s.dtvencimento,103))

--where k.ra = 'E0518061'
where flan.codigobarra is not null


and
FLAN.statuslan = 0 and
s.STATUS_ACORDO IN ('Em Andamento','OUTROS')
and 
s.Tipo_Producao in ('PRODUÇÃO TOSCANA')


 
) t
where RANGE in (0,3,5)

""",conn)

conn.close()

var22 = pd.DataFrame(data=var1,
                     
                     columns=(
                         'TELEFONE',
                         'FRASE'
                         
                         )
                     )

var2 = var22['TELEFONE'] + ';' + var22['FRASE']

hoje = datetime.today().strftime('%Y%m%d')
nome_arquivo = f'SMS_PREV_FAM_ {hoje}.csv'
sp_fam.salvar_dataframe(var2, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/8 - Preventivo FAM', nome_arquivo)
sp_crefisa.salvar_dataframe(var2, '/04 - Toscana/04 - Cobrança/08 - Preventivo FAM', nome_arquivo)