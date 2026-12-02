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

cursor = conn.cursor()

cursor.execute(f"EXEC {database}..SP_GI_ATUALIZA_INPORT_TV")

cursor.close()
    
faturamento = pd.read_sql(f"""
select distinct

[RA ALUNO],
DTMATRICULA,
UNIDADE,
[STATUS DA BOLSA ATIVA OU INATIVA],
TIPOMATRICULA,
[PERIODO ALUNO],
IDPERLET,
MODALIDADE_CURSO,
CODCURSO,
[CURSO ALUNO],
IDHABILITACAOFILIAL,
[STATUS MATRICULA],
TIPO_CURSO,
[VALOR DA MENSALIDADE (Preço de Balcao)],
[bolsa 100%],
[DISPENSA DE DISCIPLINA],
[Mensalidade 99],
[OUTRAS BOLSAS],
[Isento MATRICULA],
[Isento MENSALIDADE],
[PARCELAS PAGAMENTO],
[PARCELAS PLANO],
case 
when k.PARCEIRO_N_PARCEIRO = 'Parceiro' and k.TIPO_CURSO = 'Ensino Superior' then (VALORBAIXADO - (VALORBAIXADO * (25.00/100)))
when k.PARCEIRO_N_PARCEIRO = 'Parceiro' and k.TIPO_CURSO = 'Educação a Distância' then (VALORBAIXADO - (VALORBAIXADO * (40.00/100)))
else VALORBAIXADO END VALORBAIXADO


, case when k.PARCEIRO_N_PARCEIRO = 'Parceiro' and k.TIPO_CURSO = 'Ensino Superior' then

(k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))-(k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))) * (96.00/100)) +
(cast((k.[VALOR DA MENSALIDADE (Preço de Balcao)]-(k.[VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS]/100) - (((k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * (isnull([OUTRAS BOLSAS],0.0)/100))) * ((25.00)/100)))) as decimal(12,2))		* [PARCELAS PLANO])

 when k.PARCEIRO_N_PARCEIRO = 'Parceiro' and k.TIPO_CURSO = 'Educação a Distância' then

(k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))-(k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))) * (100.00/100)) +
(cast((k.[VALOR DA MENSALIDADE (Preço de Balcao)]-(k.[VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS]/100) - (((k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * (isnull([OUTRAS BOLSAS],0.0)/100))) * ((40.00)/100)))) as decimal(12,2))		* [PARCELAS PLANO])


-----aqui sera o semi
 when k.PARCEIRO_N_PARCEIRO = 'Parceiro' and k.TIPO_CURSO = 'Semipresencial' then

(k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))-(k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))) * (85.00/100)) +
(cast((k.[VALOR DA MENSALIDADE (Preço de Balcao)]-(k.[VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS]/100) - (((k.[VALOR DA MENSALIDADE (Preço de Balcao)] - (k.[VALOR DA MENSALIDADE (Preço de Balcao)] * (isnull([OUTRAS BOLSAS],0.0)/100))) * ((15.00)/100)))) as decimal(12,2))		* [PARCELAS PLANO])



else k.ESTIMATIVA END AS ESTIMATIVA

from (
Select 
[RA ALUNO],
[DTMATRICULA],
[UNIDADE],
[STATUS DA BOLSA ATIVA OU INATIVA],
[TIPOMATRICULA],
[PERIODO ALUNO],
y.IDPERLET,
[MODALIDADE_CURSO],
y.CODCURSO,
IDHABILITACAOFILIAL,
[CURSO ALUNO],
[STATUS MATRICULA],
[TIPO_CURSO],
[VALOR DA MENSALIDADE (Preço de Balcao)],
[bolsa 100%],
[DISPENSA DE DISCIPLINA],
[Mensalidade 99],
[OUTRAS BOLSAS],
[Isento MATRICULA],
[Isento MENSALIDADE],
[PARCELAS PAGAMENTO],
[PARCELAS PLANO],
[VALORBAIXADO],
iif([ESTIMATIVA] is null and [bolsa 100%] is not null,[VALORBAIXADO],[ESTIMATIVA]) as [ESTIMATIVA],
case when PSLEAD.CONSULTORORIGEM  like '%PROGRAMA-PARCEIRO%' then 'Parceiro' else PSLEAD.CONSULTORORIGEM END as PARCEIRO_N_PARCEIRO


from (
select 

[RA ALUNO],
[DTMATRICULA],
[UNIDADE],
[STATUS DA BOLSA ATIVA OU INATIVA],
[TIPOMATRICULA],
[PERIODO ALUNO],
[IDPERLET],
[MODALIDADE_CURSO],
CODCURSO,
[CURSO ALUNO],
[STATUS MATRICULA],
[TIPO_CURSO],
IDHABILITACAOFILIAL,
[VALOR DA MENSALIDADE (Preço de Balcao)],
isnull([bolsa 100%],0.0) as [bolsa 100%],
isnull([DISPENSA DE DISCIPLINA],0.0) [DISPENSA DE DISCIPLINA],
isnull([Mensalidade 99],0.0) [Mensalidade 99],
isnull([OUTRAS BOLSAS],0.0) [OUTRAS BOLSAS],
isnull([Isento MATRICULA],0.0) [Isento MATRICULA],
isnull([Isento MENSALIDADE],0.0) [Isento MENSALIDADE],
[PARCELAS PAGAMENTO],
[PARCELAS PLANO],
[VALORBAIXADO],
iif([ESTIMATIVA] is null and [bolsa 100%] is not null,[VALORBAIXADO],[ESTIMATIVA]) as [ESTIMATIVA]
from (

select *,

iif([STATUS MATRICULA] in('Transf. de Modalidade','MATRICULADO','Transf. de Curso') and [STATUS DA BOLSA ATIVA OU INATIVA]='N',
iif(cast(isnull([bolsa 100%],0.0) as decimal(12,2))>0,0,
iif(valorbaixado > 0 ,
((((valorbaixado)))),

iif(cast(isnull([Isento MATRICULA],0.0) as decimal)>0,

(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal)-(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal)*    (isnull([OUTRAS BOLSAS],0.0)/100)))-((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal)-(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [parcelas pagamento])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),

iif(isnull([Isento MENSALIDADE],0.0) is null and [Isento MATRICULA]>0 and [Mensalidade 99]>0,
(((([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS])))*[PARCELAS PAGAMENTO]))+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
iif(cast(isnull([Mensalidade 99],0) as decimal)>0.0,
CASE WHEN [PARCELAS PAGAMENTO] = 1 and [STATUS MATRICULA] not in ('Matriculado','Matrículado') and tipomatricula not in ('matricula','matrícula') THEN
cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) -(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * isnull([DISPENSA DE DISCIPLINA],0.0)/100)) * (cast(isnull([Mensalidade 99],0.0) as decimal)/100)
ELSE 
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [parcelas plano])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100)))
END,
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull(isnull([DISPENSA DE DISCIPLINA],0.0),0)/100))) * [parcelas pagamento]) ))))),

iif([STATUS MATRICULA] in ('Cancelado','Matricula Trancada','Matrícula Trancada'),
iif([bolsa 100%]>0,0,
iif([Isento MENSALIDADE] <= 0.0 and cast([Isento MATRICULA] as decimal)>0 and cast([Mensalidade 99] as decimal)<=0.0,
((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [PARCELAS PAGAMENTO]),
iif([Isento MATRICULA]>0 and cast([Mensalidade 99] as decimal)>0 ,
((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [PARCELAS PAGAMENTO]) +([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
iif(cast([Mensalidade 99] as decimal)>0,
CASE WHEN [PARCELAS PAGAMENTO] = 1 THEN
cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) -(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [DISPENSA DE DISCIPLINA]/100)) * (cast([Mensalidade 99] as decimal)/100)
ELSE 
((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) -(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [DISPENSA DE DISCIPLINA]/100)) * [PARCELAS PAGAMENTO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100)))
END,
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [parcelas pagamento]) )))),

iif([bolsa 100%]>0 ,0,
iif([Isento MENSALIDADE] >0 and [Isento MATRICULA]>0 and [Mensalidade 99]>0,
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [parcelas plano])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
iif([Isento MENSALIDADE] is null and [Isento MATRICULA]>0 and [Mensalidade 99]>0,
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [parcelas plano])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),

iif([Mensalidade 99]>0,
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [parcelas plano])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
(((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull(isnull([DISPENSA DE DISCIPLINA],0.0),0)/100))) * [parcelas PLANO]) )))))) as ESTIMATIVA

from (
select distinct
[RA ALUNO],
[UNIDADE],
[DTMATRICULA],
[STATUS DA BOLSA ATIVA OU INATIVA],
[TIPOMATRICULA],
[IDPERLET],
[PERIODO ALUNO],
[MODALIDADE_CURSO],
CODCURSO,
[IDHABILITACAOFILIAL],
[CURSO ALUNO],
[STATUS MATRICULA],
--cast([Preço de BALCAO] as decimal) [Preço de BALCAO],
[TIPO_CURSO],
cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) [VALOR DA MENSALIDADE (Preço de Balcao)],
cast(avg([bolsa 100%]) as decimal(12,2)) as 'bolsa 100%',
cast(avg([DISPENSA DE DISCIPLINA]) as decimal(12,2)) as 'DISPENSA DE DISCIPLINA',
cast(avg([Mensalidade 99]) as decimal(12,2)) as  'Mensalidade 99',
cast(avg([OUTRAS BOLSAS]) as decimal(12,2)) as  'OUTRAS BOLSAS',
cast(avg([Isento MATRICULA]) as decimal(12,2)) as  'Isento MATRICULA',
cast(avg([Isento MENSALIDADE]) as decimal(12,2)) as  'Isento MENSALIDADE',
count(distinct [IDLAN])  [PARCELAS PAGAMENTO],
max([PARCELAS PLANO])  [PARCELAS PLANO],

sum(VALORBAIXADO) VALORBAIXADO


from (
SELECT * FROM (
select distinct 
f.IDPARCELA,
SLANIDPARCELA,
slanidlan,
flanidlan,
CODPLANOPGTO,
[RA ALUNO],
[UNIDADE],
CODCURSO,
[CURSO ALUNO],
[STATUS MATRICULA],
[SEMESTRE ALUNO],
[PERIODO ALUNO],
IDPERLET,
[PERIODO INICIAL PLANO],
[PERIODO FINAL PLANO],
[DESCRICAO PLANO],
[Preço de BALCAO],
[DATA INICIAL DO PLANO],
[DATA FINAL DO PLANO],
cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) as [VALOR DA MENSALIDADE (Preço de Balcao)],
[NOME DO CONVENIO],
case when servico IN('Antecipação de Matricula','Antecipação de Matrícula','SEMI - Antecipação de Matrícula') and [RESUMO_PLANOS] = 'OUTRAS BOLSAS' then 'Mensalidade 99' else  [RESUMO_PLANOS] END as [RESUMO_PLANOS],
[DESCONTO e BOLSA],
[DESCONTO TOTAL],
--[VALOR PAGO/Á-PAGAR individual],
[BOLSAS],
[FORMAINGRESSO],
[TURNO],
[DTMATRICULA],
[STATUS DA BOLSA ATIVA OU INATIVA],
[MODALIDADE_CURSO],
[TIPO_CURSO],
[VALORBAIXADO],
[STATUSLAN],
[PARCELAS PLANO],
IDHABILITACAOFILIAL,
[PARCELAS PAGAMENTO],
[DESCONTO],
'-' as [DUPLICIDADE],

([PERIODO FINAL PLANO] - [PERIODO INICIAL PLANO])+1 as [TOTAL DE PARCELAS DO PLANO],
idlan,
[TIPOMATRICULA],
ORDEM_PLANOS,
row_number() over(partition by [RA ALUNO],[CURSO ALUNO], IDPERLET,IDLAN,idparcela order by [PERIODO INICIAL PLANO],VALORBAIXADO DESC) eliminar
from (
select distinct  *,

'-' as DESCONTO,
row_number() over(partition by [RA ALUNO],[CURSO ALUNO], IDPERLET, [RESUMO_PLANOS], [BOLSAS],[DESCONTO e BOLSA],[STATUS MATRICULA],statuslan,IDLAN,[Status da bolsa ativa ou inativa],idparcela,VALORbaixado order by [PERIODO INICIAL PLANO] ) ORDEM_PLANOS
from (

select distinct h.* from (
select  distinct 
CODPLANOPGTO,
SLANIDPARCELA,
--sbolsaaluno.idbolsaaluno as 'ID BOLSA ALUNO',
M.RA as 'RA ALUNO',
m.codcurso 'CODCURSO',
slanidlan,
flanidlan,
m.CURSO as 'CURSO ALUNO',
m.STATUS 'STATUS MATRICULA',
m.IDPERLET as IDPERLET,
m.PERIODO as 'SEMESTRE ALUNO',
m.CODPERLET as 'PERIODO ALUNO',
[DESCRICAO PLANO],
[Preço de BALCAO],
[DATA INICIAL DO PLANO],
[DATA FINAL DO PLANO],
[PERIODO INICIAL PLANO],
[PERIODO FINAL PLANO],
[VALOR DA MENSALIDADE (Preço de Balcao)],
[NOME DO CONVENIO],
RESUMO_PLANOS,

case when m.CODFILIAL = 1  and  m.tipo_curso like '%Educa%' then 'POLO - PAULISTA' 
when m.CODFILIAL = 1  and  m.tipo_curso = 'Semidigital (Semipresencial)' then 'SEMIDIGITAL - PAULISTA' 
when m.CODFILIAL = 1  and  m.tipo_curso = 'Semidigital (Semipresencial)' then 'SEMIDIGITAL - PAULISTA' 

when m.CODFILIAL = 1  and  m.tipo_curso = 'Semipresencial' then 'SEMIPRESENCIAL - PAULISTA' 
when m.CODFILIAL = 51  and  m.tipo_curso = 'Semipresencial' then 'SEMIPRESENCIAL - MOOCA' 

when m.CODFILIAL = 1  and  m.tipo_curso like '%Ensino Superior%' then 'PAULISTA' 
when  m.tipo_curso = 'Pós Graduação EAD/SEMI' then 'POLO - POS' 
 when m.CODFILIAL = 51  and  m.tipo_curso like '%Educa%' then 'POLO - MOOCA' 
when m.CODFILIAL = 51  and  m.tipo_curso = 'Semidigital (Semipresencial)' then 'SEMI - MOOCA' 

else 'MOOCA'  END as  UNIDADE,
[DESCONTO e BOLSA],
[DESCONTO TOTAL],
--par.STATUS_LCTO,
--substring(cast(SBOLSAALUNO.DESCONTO as varchar),1,charindex('.',SBOLSAALUNO.DESCONTO,1)-1),
--[VALOR PAGO/Á-PAGAR individual],
--replace(cast((g.VALOR - (g.VALOR  * sum(cast(SBOLSAALUNO.DESCONTO as decimal(12,2))) over(partition by M.RA))/100) as decimal(10,2)),'.',',')'VALOR DESCONTO TOTAL',
--replace(cast((g.VALOR - (g.VALOR  * SBOLSAALUNO.DESCONTO)/100) as decimal(10,2)) * cast((SBOLSAALUNO.PARCELAFINAL-SBOLSAALUNO.PARCELAINICIAL)+1 as int),'.',',') as '$ ESTIMATIVA',
--replace(cast((g.VALOR - (g.VALOR  * sum(cast(SBOLSAALUNO.DESCONTO as decimal(12,2))) over(partition by M.RA))/100) as decimal(10,2)) * cast((SBOLSAALUNO.PARCELAFINAL-SBOLSAALUNO.PARCELAINICIAL)+1 as int),'.',',') as '$ ESTIMATIVA TOTAL',
--cast(g.VALOR - (g.VALOR  * cast(substring(cast(SBOLSAALUNO.DESCONTO as varchar),1,charindex('.',SBOLSAALUNO.DESCONTO,1)-1) + '.0' as decimal)/100) as decimal(20,2)) * (SBOLSAALUNO.PARCELAFINAL-SBOLSAALUNO.PARCELAINICIAL)+1 as '$ ESTIMATIVA',
[BOLSAS],
m.FORMAINGRESSO,
m.TURNO,
m.DTMATRICULA,
m.BOLSAATIVA as  'STATUS DA BOLSA ATIVA OU INATIVA',
case when h.ASSINADO = 'N'  and
m.STATUS in('Matriculado','Matrículado') and
m.TIPOMATRICULA in ('Matricula','Matrícula') and ATIVA = 'S' then 'S' 
else h.ASSINADO END AS ASSINADO,
STATUSCONTRATO,
 [PARCELAS PLANO],
m.MODALIDADE_CURSO,
TIPO_CURSO,
sum(VALORBAIXADO) VALORBAIXADO, 
 STATUSLAN ,
 h.idbolsaaluno,
--row_number() over(partition by m.ra,sbolsa.NOME order by m.ra ) as PLANO_DUPLICADO,
[PARCELAS PAGAMENTO],
m.status,
ATIVA,
case
when STATUScontrato = 'S' and sum(isnull(VALORBAIXADO,0)) > 00.001 and ATIVA = 'N' then 'FICA'
when STATUScontrato = 'S' and  sum(isnull(VALORBAIXADO,0))  < 00.001 and ATIVA = 'N' then 'FORA'
else 'FICA' END as FLAG_PLANO_ATIVO_N_ATIVO_2,
 SERVICO,
idlan,
M.IDHABILITACAOFILIAL,
m.TIPOMATRICULA,
IDPARCELA

from
 openquery([DTOTVS02],'
SELECT distinct
g.CODPLANOPGTO,
slan.idlan slanidlan,
flan.idlan as flanidlan,
SCONTRATO.ASSINADO,
sbolsaaluno.idbolsaaluno,
SCONTRATO.RA as [RA ALUNO],
smatricpl.IDHABILITACAOFILIAL,
sbolsaaluno.codbolsa,
SBOLSAALUNO.PARCELAINICIAL as ''PERIODO INICIAL PLANO'',
SBOLSAALUNO.PARCELAFINAL''PERIODO FINAL PLANO'',
pl.DESCRICAO as ''DESCRICAO PLANO'',
pl.NOME as ''Preço de BALCAO'',
pl.DTINICIO ''DATA INICIAL DO PLANO'',
pl.DTFIM ''DATA FINAL DO PLANO'',
g.VALOR as ''VALOR DA MENSALIDADE (Preço de Balcao)'',
sbolsa.NOME as ''NOME DO CONVENIO'',

case when sbolsa.NOME in (

''FAM - CONVENÇÃO COLETIVA'',
''PROUNI'',
''CONTRAPARTIDA FAM''

) then ''bolsa 100%''


when sbolsa.NOME in(
''Matrícula R$ 99,00'',
''Mensalidade R$ 99,00'',
''Matrícula R$ 79,00'',
''Matrícula'',
''Mensalidade''

) then ''Mensalidade 99''

when sbolsa.NOME in(
''DISPENSA DE DISCIPLINA'',
''ANTECIPAÇÃO SEMESTRAL''
) then ''DISPENSA DE DISCIPLINA''


when sbolsa.NOME in (


''Isenção de Matrícula'',
''ISENÇÃO REABERTURA DE MATRÍCULA ''

) then ''Isento MATRICULA''


when sbolsa.NOME in (

''Isenção de Mensalidade''

) then ''Isento MENSALIDADE''

else ''OUTRAS BOLSAS''

END RESUMO_PLANOS,

SBOLSAALUNO.DESCONTO as ''DESCONTO e BOLSA'',
sum(cast(SBOLSAALUNO.DESCONTO as decimal(12,2))) over(partition by SCONTRATO.RA) as ''DESCONTO TOTAL'',
--par.STATUS_LCTO,
--substring(cast(SBOLSAALUNO.DESCONTO as varchar),1,charindex(''.'',SBOLSAALUNO.DESCONTO,1)-1),
--cast((g.VALOR - (g.VALOR  * SBOLSAALUNO.DESCONTO)/100) as decimal(10,2)) ''VALOR PAGO/Á-PAGAR individual'',
--replace(cast((g.VALOR - (g.VALOR  * sum(cast(SBOLSAALUNO.DESCONTO as decimal(12,2))) over(partition by SCONTRATO.RA))/100) as decimal(10,2)),''.'','','')''VALOR DESCONTO TOTAL'',
--replace(cast((g.VALOR - (g.VALOR  * SBOLSAALUNO.DESCONTO)/100) as decimal(10,2)) * cast((SBOLSAALUNO.PARCELAFINAL-SBOLSAALUNO.PARCELAINICIAL)+1 as int),''.'','','') as ''$ ESTIMATIVA'',
--replace(cast((g.VALOR - (g.VALOR  * sum(cast(SBOLSAALUNO.DESCONTO as decimal(12,2))) over(partition by SCONTRATO.RA))/100) as decimal(10,2)) * cast((SBOLSAALUNO.PARCELAFINAL-SBOLSAALUNO.PARCELAINICIAL)+1 as int),''.'','','') as ''$ ESTIMATIVA TOTAL'',
--cast(g.VALOR - (g.VALOR  * cast(substring(cast(SBOLSAALUNO.DESCONTO as varchar),1,charindex(''.'',SBOLSAALUNO.DESCONTO,1)-1) + ''.0'' as decimal)/100) as decimal(20,2)) * (SBOLSAALUNO.PARCELAFINAL-SBOLSAALUNO.PARCELAINICIAL)+1 as ''$ ESTIMATIVA'',
sbolsa.NOME as ''BOLSAS'',
(sbolsaaluno.PARCELAFINAL - sbolsaaluno.PARCELAINICIAL) +1 as [PARCELAS PLANO],

case
when 
row_number() over(partition by scontrato.ra,smatricpl.idhabilitacaofilial,sbolsaaluno.PARCELAINICIAL,sbolsaaluno.PARCELAFINAL,FLANBAIXA.IDLAN order by FLANBAIXA.IDLAN) = 2

then 0.0000 else 

flan.VALORBAIXADO END VALORBAIXADO, 


iif(flan.STATUSLAN is null, 9999, flan.statuslan) STATUSLAN ,
sparcela.IDPARCELA,
slan.IDPARCELA AS SLANIDPARCELA,
sparcela.PARCELA  [PARCELAS PAGAMENTO],
scontrato.status,
FTDO.descricao as SERVICO,
slan.idlan,
FLANBAIXA.IDLAN as IDLANBAIXA,
sbolsaaluno.idperlet,
scontrato.STATUS as STATUSCONTRATO,
sbolsaaluno.ATIVA



from SCONTRATO WITH (NOLOCK)   
inner join
SBOLSAALUNO WITH (NOLOCK)   
on SBOLSAALUNO.RA = scontrato.RA and SBOLSAALUNO.IDPERLET = Scontrato.IDPERLET and SBOLSAALUNO.CODCONTRATO = scontrato.CODCONTRATO and scontrato.CODCOLIGADA = SBOLSAALUNO.CODCOLIGADA
inner join SBOLSA WITH (NOLOCK)   
on SBOLSA.CODBOLSA = SBOLSAALUNO.CODBOLSA
and sbolsa.CODCOLIGADA = SBOLSAALUNO.CODCOLIGADA

INNER JOIN  SPARCPLANO g WITH (NOLOCK)   
on g.CODPLANOPGTO collate SQL_Latin1_General_CP1_CI_AI  = scontrato.CODPLANOPGTO collate SQL_Latin1_General_CP1_CI_AI and g.IDPERLET = scontrato.IDPERLET

inner join SHABMODELOPGTOPERIODO p WITH (NOLOCK)   
on scontrato.CODPLANOPGTO = p.CODPLANOPGTO and p.IDPERLET = SCONTRATO.IDPERLET and SCONTRATO.IDHABILITACAOFILIAL = p.IDHABILITACAOFILIAL and p.CODCOLIGADA = SCONTRATO.CODCOLIGADA and SCONTRATO.CODPLANOPGTO = p.CODPLANOPGTO 
left join SPLANOPGTO pl WITH (NOLOCK)   
on pl.CODPLANOPGTO = p.CODPLANOPGTO and pl.IDPERLET = p.IDPERLET


  INNER JOIN SPARCELA WITH (NOLOCK)                  
             ON SCONTRATO.RA = SPARCELA.RA                  
                AND SCONTRATO.CODCONTRATO = SPARCELA.CODCONTRATO                  
                AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET                  
                AND SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA  
				and sparcela.CODSERVICO = sbolsaaluno.CODSERVICO 
				and sparcela.parcela = g.parcela  and sparcela.codcoligada = sbolsaaluno.codcoligada
           left JOIN SLAN WITH (NOLOCK)                  
             ON SPARCELA.IDPARCELA = SLAN.IDPARCELA                  
    AND SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA                  
           INNER JOIN FLAN WITH (NOLOCK)                  
             ON SLAN.IDLAN = FLAN.IDLAN     
                AND FLAN.CODCOLIGADA = SLAN.CODCOLIGADA  
				left join FLANBAIXA
				on FLANBAIXA.idlan = flan.idlan
           LEFT JOIN FCFO WITH (NOLOCK)                  
             ON FLAN.CODCFO = FCFO.CODCFO                  
                AND FCFO.CODCOLIGADA = FLAN.CODCOLCFO                  
           LEFT JOIN SMATRICPL WITH (NOLOCK)                  
             ON SCONTRATO.IDPERLET = SMATRICPL.IDPERLET                  
                AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL                  
 AND SCONTRATO.RA = SMATRICPL.RA                  
                AND SMATRICPL.CODCOLIGADA = SCONTRATO.CODCOLIGADA                  
           LEFT JOIN SSTATUS WITH (NOLOCK)                  
             ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA                  
                AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS                  
           LEFT JOIN SHABILITACAOFILIAL WITH (NOLOCK)                  
             ON SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL                  
                AND SHABILITACAOFILIAL.CODCOLIGADA = SMATRICPL.CODCOLIGADA                  
           LEFT JOIN SCURSO WITH (NOLOCK)                  
             ON SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO                  
                AND SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA                  
           left JOIN FTDO WITH (NOLOCK)                  
             ON FLAN.CODTDO = FTDO.CODTDO                  
                AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA                  
           LEFT JOIN SPLETIVO WITH (NOLOCK)                  
             ON SMATRICPL.IDPERLET = SPLETIVO.IDPERLET                  
                AND SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA         

where
--sbolsaaluno.ra = ''00232401'' and 
sparcela.TIPOPARCELA = ''P'' and
--scontrato.ASSINADO = ''S'' and
--sbolsaaluno.ATIVA = ''S'' and
sbolsa.TIPODESC = ''P''    
--and sparcela.idperlet = ''492'' and valorbaixado is not null

group by

SCONTRATO.RA ,
sparcela.IDPARCELA,
slan.IDPARCELA,
slan.idlan,
flan.idlan,
sbolsaaluno.idbolsaaluno ,
smatricpl.IDHABILITACAOFILIAL,
SBOLSAALUNO.PARCELAINICIAL ,
SBOLSAALUNO.PARCELAFINAL,
pl.DESCRICAO,
pl.NOME ,
FLANBAIXA.IDLAN ,
g.CODPLANOPGTO,
FLAN.IDLAN, 
SBOLSAALUNO.IDPERLET,
pl.DTINICIO ,
pl.DTFIM ,
g.VALOR,
ASSINADO,
sbolsa.NOME ,
sbolsaaluno.desconto,
scontrato.status,
SBOLSAALUNO.CODBOLSA,
sbolsaaluno.ativa,
ftdo.descricao,
flan.valorbaixado,
slan.idlan,
sparcela.parcela,
flan.statuslan,
sbolsaaluno.ATIVA


order by sbolsaaluno.PARCELAINICIAL offset 0 rows ') h



inner join {database}..TB_BI_MATRICULAS m WITH (NOLOCK)
on
m.RA collate Latin1_General_CI_AS = h.[RA ALUNO]   and
m.IDPERLET = h.IDPERLET and 
m.IDHABILITACAOFILIAL  = h.IDHABILITACAOFILIAL and 
m.idbolsaaluno = h.idbolsaaluno


where m.status in ('Pré Matriculado','Pre Matriculado','Matriculado','Matrícula Trancada','Cancelado','Transf. de Modalidade','Transf. de Curso','Matriculado','Transf. de Turno','Transf. de Matriz','Transf. de Campus/Unidade','Transf. Interna','Pré Matriculado (Menores)')
and m.TIPOMATRICULA in ('Matrícula','Retomada de vinculo','Matrícula','Retomada de Vínculo','Matricula','Matricula')
and m.CODPERLET in ('2026/1','E2026/1','S2026/1','SP2026/1','2026/2','E2026/2','S2026/2','SP2026/2','2027/1','E2027/1','S2027/1','SP2027/1')

--and  substring(ltrim(rtrim(replace(replace(replace(m.CODPERLET,'E',''),'S',''),'P',''))),1,6) in ('2024/2','2025/1')
and h.STATUSLAN <> 2 
--and h.[RA ALUNO] = '00350972'

group by
h.idbolsaaluno ,
M.RA ,
[BOLSAS],
CODPLANOPGTO,
m.CURSO ,
slanidlan,
flanidlan,
ATIVA,
SLANIDPARCELA,
IDPARCELA,
[PARCELAS PLANO],
M.IDHABILITACAOFILIAL,
[PARCELAS PAGAMENTO],
m.STATUS,
h.idlan,
m.IDPERLET ,
m.CODPERLET,
m.codcurso,
m.BOLSAATIVA,
m.PERIODO ,
m.CODPERLET,
h.STATUSLAN,
h.IDHABILITACAOFILIAL,
[PERIODO INICIAL PLANO],
[PERIODO FINAL PLANO],
--[VALOR PAGO/Á-PAGAR individual],
h.codbolsa,
h.[Preço de BALCAO] ,
h.IDPERLET,
h.ASSINADO,
m.RA,
h.[Preço de BALCAO] ,
m.FORMAINGRESSO,
m.TURNO,
m.DTMATRICULA,
m.codbolsa,
m.CODFILIAL,
[TIPOMATRICULA],
h.codbolsa,
STATUSCONTRATO,
h.IDPERLET,
servico,
MODALIDADE_CURSO,
h.[VALOR DA MENSALIDADE (Preço de Balcao)],
h.[NOME DO CONVENIO],
TIPO_CURSO,
--h.VALORBAIXADO,
[DESCRICAO PLANO],
[Preço de BALCAO],
[DATA INICIAL DO PLANO],
[DATA FINAL DO PLANO],
[VALOR DA MENSALIDADE (Preço de Balcao)],
[NOME DO CONVENIO],
RESUMO_PLANOS,
[DESCONTO e BOLSA],
[DESCONTO TOTAL]
) h


where h.[STATUS MATRICULA] in ('Pré Matriculado','Pre Matriculado','Matriculado','Matrícula Trancada','Cancelado','Transf. de Modalidade','Transf. de Curso','Matriculado','Transf. de Turno','Transf. de Matriz','Transf. de Campus/Unidade','Transf. Interna','Pré Matriculado (Menores)')
and h.STATUSLAN <> 2 

/*

select * from OPENQUERY([DTOTVS01],'SELECT * FROM SPARCPLANO

select * from OPENQUERY([DTOTVS01],'SELECT * FROM SPLANOPGTO



select distinct scontrato.ra, scontrato.CODPLANOPGTO,SPLANOPGTO.CODPLANOPGTO, SPARCPLANO.VALOR, scontrato.CODTIPOCURSO,STIPOCURSO.nome , sbolsaaluno.DESCONTO,sbolsa.NOME from OPENQUERY([DTOTVS01],'SELECT * FROM SCONTRATO

inner join OPENQUERY([DTOTVS01],'SELECT * FROM SPLANOPGTO

on SPLANOPGTO.CODPLANOPGTO = scontrato.CODPLANOPGTO

inner join OPENQUERY([DTOTVS01],'SELECT * FROM SPARCPLANO
on SPARCPLANO.CODPLANOPGTO = scontrato.CODPLANOPGTO

inner join OPENQUERY([DTOTVS01],'SELECT * FROM STIPOCURSO
on STIPOCURSO.codtipocurso = scontrato.codtipocurso

inner join OPENQUERY([DTOTVS01],'SELECT * FROM SBOLSAALUNO
on SBOLSAALUNO.CODCONTRATO = scontrato.CODCONTRATO and sbolsaaluno.IDPERLET = scontrato.IDPERLET


inner join OPENQUERY([DTOTVS01],'SELECT * FROM sbolsa
on sbolsa.CODBOLSA = SBOLSAALUNO.CODBOLSA 

where scontrato.ra = 'S0348113'
and stipocurso.NOME = 'Ensino Superior'







select * from vw_bi_matriculas m
where m.ra = '00358213'
order by dtmatricula



select * from OPENQUERY([DTOTVS01],'SELECT * FROM SPLANOPGTO
where SPLANOPGTO.CODPLANOPGTO in (
'170000')
*/

) w 

) f
where 
f.FLAG_PLANO_ATIVO_N_ATIVO_2 = 'FICA'
and
f.ORDEM_PLANOS = 1
and f.[CURSO ALUNO] not in ('Medicina')

) z
where z.eliminar = 1
)tb
	pivot
	(
	sum([DESCONTO e BOLSA])
	for [RESUMO_PLANOS]
	in ([bolsa 100%],[DISPENSA DE DISCIPLINA],[Mensalidade 99],[Isento MATRICULA],[Isento MENSALIDADE],[OUTRAS BOLSAS])
	) PivotTable 

	group by [RA ALUNO],
[DTMATRICULA],
[STATUS DA BOLSA ATIVA OU INATIVA],
[TIPOMATRICULA],
[MODALIDADE_CURSO],
[CURSO ALUNO],
[PERIODO ALUNO],
CODCURSO,
IDHABILITACAOFILIAL,
[IDPERLET],
[UNIDADE],
[STATUS MATRICULA],
[Preço de BALCAO],
[TIPO_CURSO],
--IDHABILITACAOFILIAL,
[VALOR DA MENSALIDADE (Preço de Balcao)]
having count([ra aluno]) > 0



) z
) w


) y

left join DBPSFAM..PSINSCRICAO i WITH (NOLOCK)
on i.ra collate SQL_Latin1_General_CP1_CI_AI = y.[RA ALUNO] collate SQL_Latin1_General_CP1_CI_AI and i.IDPERLET = y.idperlet
left join DBPSFAM..PSLEAD WITH (NOLOCK) on PSLEAD.CODPSINSCRICAO = i.CODPSINSCRICAO

) k

--where k.[RA ALUNO] = '109574'
""", conn)

conn.close()

sp_crefisa.salvar_dataframe(faturamento, '/02 - Marketing/10 - Faturamento', 'FATURAMENTO_PARCELAS_CAPTACAO.xlsx')
sp_crefisa.salvar_dataframe(faturamento, '/01 - Financeiro/22 - Faturamento', 'FATURAMENTO_PARCELAS_CAPTACAO.xlsx')     

sp_fam.salvar_dataframe(faturamento, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/10 - Faturamento', 'FATURAMENTO_PARCELAS_CAPTACAO.xlsx')
sp_fam.salvar_dataframe(faturamento, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/21 - Faturamento', 'FATURAMENTO_PARCELAS_CAPTACAO.xlsx')

  

  