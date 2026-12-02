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


lancamentos_Inadimplentes_2025 = pd.read_sql("""
--REATE  view  [dbo].[VW_GI_LANCAMENTOS_INAD_PY_2023v2] as                                
 select                    
-- v.CODCOLIGADA,                    
 CPF,                                                      
max(DATA_EMISSAO) DATA_EMISSAO,                                                      
max(DATA_VENCIMENTO)  DATA_VENCIMENTO,                                                      
max(DIAS_ATRASO) Dias_Atraso,                                                      
v.RA,                                                      
NOME_ALUNO,                                                      
IIF(ZMDSPLETIVOINA.INATIVA = 1, 'Inativo', 'Ativo') AS ATIVIDADE,                                                      
max(CODCFO2) COD_CLIENTE,                                                      
min(NOME_CLIENTE) as NOME_CLIENTE,                                                      
max(STATUS_COBR) STATUS_COBR,                                                      
Max(CODTDO) CODTDO,                                                      
TIPO_DOCUMENTO TIPO_DOCUMENTO,                                                      
REFERENCIA as Referencia,                                                      
max(DATA_BAIXA) DATA_BAIXA,                                                      
max(DATA_CONTABIL) DATA_CONTABIL,                                                      
sum(VALOR_ORIGINAL) VALOR_ORIGINAL,                                                      
max(BOLSAS) BOLSAS,                                                      
ORIGINAL_BAIXADO ORIGINAL_BAIXADO,                                                      
VALOR_BAIXA VALOR_BAIXA,                                                      
Valor_ABerto VALOR_ABERTO,                                                      
max(DATA_ATUALIZACAO) DATA_ATUALIZACAO,                                                      
max(v.IDPERLET) IDPERLET,                                                      
CURSO ,                                            
max(CODCFO2) CODCFO  ,
CODCCUSTO
  from(                                                                              
 SELECT                    
 y.CODCOLIGADA,                    
 y.CPF,                                                      
y.DATA_EMISSAO,                                                      
y.DATA_VENCIMENTO,                                                      
y.DIAS_ATRASO,                                                      
y.RA,                                                      
y.NOME_ALUNO,                                                      
--y.ATIVIDADE,                                                      
--y.COD_CLIENTE,                                                      
y.NOME_CLIENTE,                                                      
y.STATUS_COBR,                                                      
y.CODTDO,                                                      
y.TIPO_DOCUMENTO,                                                      
y.REFERENCIA,                                                      
y.DATA_BAIXA,                                                      
y.DATA_CONTABIL,                                                      
y.VALOR_ORIGINAL,                                                      
y.BOLSAS,                                                      
y.ORIGINAL_BAIXADO,                                                      
y.VALOR_BAIXA,                                                      
y.VALOR_ABERTO,                                                      
y.DATA_ATUALIZACAO,                                                      
max(m.idperlet) as IDPERLET,                                                      
max(m.CURSO) CURSO  ,                                                  
y.CODCFO2   ,
y.CODCCUSTO
 FROM (           
SELECT * FROM OPENQUERY([DTOTVS02],'    
SELECT DISTINCT    
FCFO.CODCOLIGADA,    
PPESSOA.CPF    
,FLAN.DATAEMISSAO AS DATA_EMISSAO    
,FLAN.DATAVENCIMENTO AS DATA_VENCIMENTO    
,DATEDIFF(day, CAST(FLAN.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) AS DIAS_ATRASO    
,SPARCELA.RA AS RA    
,PPESSOA.NOME AS NOME_ALUNO    
-- ,FLAN.CODCFO AS COD_CLIENTE    
,FCFO.NOME AS NOME_CLIENTE    
,IIF(FCFOCOMPL.STATUSCOBR IN (''13200''), ''Negativado'', ''Não Negativado'') AS STATUS_COBR    
,FLAN.CODTDO AS CODTDO    
,FTDO.DESCRICAO AS TIPO_DOCUMENTO    
,FLAN.IDLAN AS REFERENCIA    
,(    
SELECT TOP 1 CASE    
WHEN FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)    
THEN NULL    
ELSE FLANBAIXA.DATABAIXA    
END    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND DATABAIXA > CAST(GETDATE() AS DATE)    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
ORDER BY IDBAIXA    
) AS DATA_BAIXA    
,(    
SELECT TOP 1 CASE    
WHEN FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)    
THEN NULL    
ELSE FLANBAIXA.DATACONTABILIZBX    
END    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND DATACONTABILIZBX > CAST(GETDATE() AS DATE)    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
ORDER BY IDBAIXA    
) AS DATA_CONTABIL    
,cast(FLAN.VALORORIGINAL as numeric(18,2)) AS VALOR_ORIGINAL    
,cast(ISNULL(FLAN.VALOROP7, 0) as numeric(18,2)) AS BOLSAS    
,cast(ISNULL((    
SELECT SUM(VALORORIGINAL - VALOROP7)    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)    
), 0) as numeric(18,2)) AS ORIGINAL_BAIXADO    
,cast(ISNULL((    
SELECT SUM(VALORBAIXA)    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)    
), 0) as numeric(18,2)) AS VALOR_BAIXA    
,cast(ISNULL(FLAN.VALORORIGINAL, 0) - ISNULL(FLAN.VALOROP7, 0) - ISNULL((    
SELECT SUM(VALORORIGINAL - VALOROP7)    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE) ), 0) as numeric(18,2)) AS VALOR_ABERTO    
,GETDATE() AS DATA_ATUALIZACAO    
,SCURSO.NOME CURSO    
-- ,IIF(ZMDSPLETIVOINA.inativa = 0, ''Ativo'', ''Inativo'') AS ATIVIDADE    
,ppessoa.estado    
,ppessoa.cidade    
,case    
when left(SPARCELA.RA,1)=''E'' then ''EAD''    
when left(SPARCELA.RA,1)=''S'' then ''SEMI-PRES''    
else ''PRESENCIAL'' end MODADLIDADE    
,FCFO.CODCFO as CODCFO2    
,case when folhapag = ''T'' then 1 else 0 END as folhapag  
,SHABILITACAOFILIAL.CODCCUSTO
FROM FLAN WITH (NOLOCK)    
INNER JOIN FCFO WITH (NOLOCK) ON FLAN.CODCOLCFO = FCFO.CODCOLIGADA    
AND FLAN.CODCFO = FCFO.CODCFO    
LEFT JOIN FLANBAIXA WITH (NOLOCK) ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA    
AND FLAN.IDLAN = FLANBAIXA.IDLAN    
AND (    
FLANBAIXA.STATUS <> 1    
OR FLANBAIXA.STATUS IS NULL    
)    
AND FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)    
INNER JOIN FTDO WITH (NOLOCK) ON FLAN.CODTDO = FTDO.CODTDO    
AND FLAN.CODCOLIGADA=FTDO.CODCOLIGADA    
LEFT JOIN SLAN (NOLOCK) ON SLAN.IDLAN = FLAN.IDLAN    
AND SLAN.CODCOLIGADA = FLAN.CODCOLIGADA    
LEFT JOIN SPARCELA (NOLOCK) ON SPARCELA.IDPARCELA = SLAN.IDPARCELA    
AND SPARCELA.CODCOLIGADA = SLAN.CODCOLIGADA    
LEFT JOIN SCONTRATO (NOLOCK) ON SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA    
AND SPARCELA.CODCONTRATO = SCONTRATO.CODCONTRATO    
AND SPARCELA.IDPERLET = SCONTRATO.IDPERLET    
AND SCONTRATO.RA = SPARCELA.RA    
LEFT JOIN SHABILITACAOFILIAL (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCONTRATO.CODCOLIGADA    
AND SHABILITACAOFILIAL.IDHABILITACAOFILIAL=SCONTRATO.IDHABILITACAOFILIAL    
LEFT JOIN SHABILITACAOALUNOCOMPL WITH (NOLOCK)  
on SHABILITACAOALUNOCOMPL.idhabilitacaofilial = SHABILITACAOFILIAL.idhabilitacaofilial  
and SHABILITACAOALUNOCOMPL.ra = scontrato.ra and SHABILITACAOALUNOCOMPL.codcoligada = SHABILITACAOFILIAL.codcoligada  
LEFT JOIN STIPOCURSO ON SHABILITACAOFILIAL.CODTIPOCURSO=STIPOCURSO.CODTIPOCURSO    
AND SHABILITACAOFILIAL.CODCOLIGADA=STIPOCURSO.CODCOLIGADA    
LEFT JOIN SCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCURSO.CODCOLIGADA    
AND SHABILITACAOFILIAL.CODCURSO=SCURSO.CODCURSO    
LEFT JOIN FCFOCOMPL (NOLOCK) ON FCFOCOMPL.CODCFO = FCFO.CODCFO    
AND FCFOCOMPL.CODCOLIGADA=FCFO.CODCOLIGADA    
LEFT JOIN SALUNO (NOLOCK) ON SALUNO.RA = SPARCELA.RA    
AND SALUNO.CODCOLIGADA = SPARCELA.CODCOLIGADA    
LEFT JOIN PPESSOA (NOLOCK) ON PPESSOA.CODIGO = SALUNO.CODPESSOA    
LEFT JOIN SMATRICPL (NOLOCK) ON SMATRICPL.RA = SALUNO.RA    
AND SMATRICPL.CODCOLIGADA = SALUNO.CODCOLIGADA    
    
    
/* os dois ANDs abaixo foram incluidos em 05/03 conforme solicita��o da area financeira.*/ --24/03/20    
AND SMATRICPL.IDPERLET IN (    
SELECT SPLETIVO.IDPERLET FROM SPLETIVO (NOLOCK)    
LEFT JOIN    
ZMDSPLETIVOINA (NOLOCK) ON    
SPLETIVO.CODCOLIGADA = ZMDSPLETIVOINA.CODCOLIGADA    
AND    
SPLETIVO.IDPERLET = ZMDSPLETIVOINA.IDPERLET    
WHERE ISNULL(ZMDSPLETIVOINA.INATIVA,0)=0    
)    
left join ZMDSPLETIVOINA (NOLOCK)    
on ZMDSPLETIVOINA.IDPERLET = SMATRICPL.IDPERLET    

-- Conforme solicitado pela area financeira, os criterios abaixo foram alterados. Substituido em 05/03/20    
/*    
AND SMATRICPL.IDPERLET IN (    
190    
,206    
,208    
)    
AND SMATRICPL.CODSTATUS IN (    
4    
,39    
,67    
,14 --J    
,120 --J    
)    
*/    
WHERE /*FLAN.DATAEMISSAO >= ''2015-01-01''    
AND*/ FLAN.DATAEMISSAO < DATEADD(DAY, 1, CAST(GETDATE() AS DATE))    
AND (    
FLAN.STATUSLAN IN (    
0    
,4    
)    
OR (    
FLAN.STATUSLAN IN (    
1    
,3    
)    
AND FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)    
)    
)    
AND FLAN.NFOUDUP <> 1    
AND FLAN.PAGREC = 1    
AND FLAN.IDFAT IS NULL    
AND FLAN.CODTDO IN (    
''0032'',    
''0045'' --J    
,''0007''    
,''0020''    
,''1000''    
,''1001''    
,''1002''    
,''9214''    
,''0507''    
,''0511''    
,''0019''    
,''0512''    
,''0611''    
,''0607''    
,''0612''    
,''0609''    
,''0048''    
)    
AND FLAN.CODCFO NOT IN (    
''A39283''    
,''F00002''    
,''C00167''    
,''C10001''    
,''C10002''    
,''A00002''    
)    
AND (    
FCFOCOMPL.STATUSJUR IS NULL    
OR FCFOCOMPL.STATUSJUR IN (    
''13100'',    
''13200''    
)    
)    
--AND FLAN.DATAVENCIMENTO BETWEEN DATEADD(YEAR, - 5, CAST(GETDATE() AS DATE)) AND DATEADD(DAY, - 5, CAST(GETDATE() AS DATE))    
AND FLAN.IDLAN NOT IN (    
SELECT A.IDLAN    
FROM FACORDOREL A (NOLOCK)    
INNER JOIN FLAN B (NOLOCK) ON A.IDLAN = B.IDLAN    
AND A.CODCOLIGADA = B.CODCOLIGADA    
WHERE A.CLASSIFICACAO = 2    
AND B.CODTDO <> ''9214''    
)    
AND FLAN.CODCOLIGADA = 1    
--and SPARCELA.RA = ''164494''    
')    
  where folhapag = 0  
    
     
  UNION       
      
SELECT * FROM OPENQUERY([DTOTVS02],'    
SELECT DISTINCT    
FCFO.CODCOLIGADA    
,PPESSOA.CPF    
,FLAN.DATAEMISSAO AS DATA_EMISSAO    
,FLAN.DATAVENCIMENTO AS DATA_VENCIMENTO    
,DATEDIFF(day, CAST(FLAN.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) AS DIAS_ATRASO    
,SPARCELA.RA AS RA    
,PPESSOA.NOME AS NOME_ALUNO    
-- ,FLAN.CODCFO AS COD_CLIENTE    
,FCFO.NOME AS NOME_CLIENTE    
,IIF(FCFOCOMPL.STATUSCOBR IN (''13200''), ''Negativado'', ''Não Negativado'') AS STATUS_COBR    
--,SCURSO.COMPLEMENTO    
,FLAN.CODTDO AS CODTDO    
,FTDO.DESCRICAO AS TIPO_DOCUMENTO    
,FLAN.IDLAN AS REFERENCIA    
,(    
SELECT TOP 1 CASE    
WHEN FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)    
THEN NULL    
ELSE FLANBAIXA.DATABAIXA    
END    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND DATABAIXA > CAST(GETDATE() AS DATE)    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
ORDER BY IDBAIXA    
) AS DATA_BAIXA    
,(    
SELECT TOP 1 CASE    
WHEN FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)    
THEN NULL    
ELSE FLANBAIXA.DATACONTABILIZBX    
END    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND DATACONTABILIZBX > CAST(GETDATE() AS DATE)    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
ORDER BY IDBAIXA    
) AS DATA_CONTABIL    
,cast(FLAN.VALORORIGINAL as numeric(18,2)) AS VALOR_ORIGINAL    
,cast(ISNULL(FLAN.VALOROP7, 0) as numeric(18,2)) AS BOLSAS    
,cast(ISNULL((    
SELECT SUM(VALORORIGINAL - VALOROP7)    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)    
), 0) as numeric(18,2)) AS ORIGINAL_BAIXADO    
,Cast(ISNULL((    
SELECT SUM(VALORBAIXA)    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)    
), 0) as numeric(18,2)) AS VALOR_BAIXA    
,cast(ISNULL(FLAN.VALORORIGINAL, 0) - ISNULL(FLAN.VALOROP7, 0) - ISNULL((    
SELECT SUM(VALORORIGINAL - VALOROP7)    
FROM FLANBAIXA WITH (NOLOCK)    
WHERE STATUS <> 1    
AND IDLAN = FLAN.IDLAN    
AND CODCOLIGADA = FLAN.CODCOLIGADA    
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)    
), 0) as numeric(18,2)) AS VALOR_ABERTO    
,GETDATE() AS DATA_ATUALIZACAO    
,SCURSO.NOME    
-- ,IIF(ZMDSPLETIVOINA.inativa = 0, ''Ativo'', ''Inativo'') AS ATIVIDADE    
,ppessoa.estado    
,ppessoa.cidade    
,case    
when left(SPARCELA.RA,1)=''E'' then ''EAD''    
when left(SPARCELA.RA,1)=''S'' then ''SEMI-PRES''    
else ''PRESENCIAL'' end MODADLIDADE    
,FCFO.CODCFO as CODCFO2    
,case when folhapag = ''T'' then 1 else 0 END as folhapag 
,SHABILITACAOFILIAL.CODCCUSTO
FROM FLAN WITH (NOLOCK)    
INNER JOIN FCFO (NOLOCK) ON FLAN.CODCOLCFO = FCFO.CODCOLIGADA    
AND FLAN.CODCFO = FCFO.CODCFO    
LEFT JOIN FLANBAIXA (NOLOCK) ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA AND FLAN.IDLAN = FLANBAIXA.IDLAN    
AND (    
FLANBAIXA.STATUS <> 1    
OR FLANBAIXA.STATUS IS NULL    
)    
AND FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)    
INNER JOIN FTDO (NOLOCK) ON FLAN.CODTDO = FTDO.CODTDO    
AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA    
LEFT JOIN FACORDOREL (NOLOCK) ON FLAN.IDLAN = FACORDOREL.IDLAN    
AND FACORDOREL.CODCOLIGADA = FLAN.CODCOLIGADA    
LEFT JOIN FACORDO (NOLOCK) ON FACORDO.IDACORDO = FACORDOREL.IDACORDO    
AND FACORDO.CODCOLIGADA = FACORDOREL.CODCOLIGADA    
LEFT JOIN SLAN (NOLOCK) ON SLAN.IDLAN = FLAN.IDLAN    
AND SLAN.CODCOLIGADA = FLAN.CODCOLIGADA    
LEFT JOIN SPARCELA (NOLOCK) ON SPARCELA.IDPARCELA = SLAN.IDPARCELA    
AND SPARCELA.CODCOLIGADA = SLAN.CODCOLIGADA    
LEFT JOIN SCONTRATO (NOLOCK) ON SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA    
AND SPARCELA.CODCONTRATO = SCONTRATO.CODCONTRATO    
AND SPARCELA.IDPERLET = SCONTRATO.IDPERLET    
AND SCONTRATO.RA = SPARCELA.RA    
LEFT JOIN SHABILITACAOFILIAL (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCONTRATO.CODCOLIGADA    
AND SHABILITACAOFILIAL.IDHABILITACAOFILIAL=SCONTRATO.IDHABILITACAOFILIAL    
LEFT JOIN STIPOCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODTIPOCURSO=STIPOCURSO.CODTIPOCURSO    
AND SHABILITACAOFILIAL.CODCOLIGADA=STIPOCURSO.CODCOLIGADA    
LEFT JOIN SCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCURSO.CODCOLIGADA    
AND SHABILITACAOFILIAL.CODCURSO=SCURSO.CODCURSO    
LEFT JOIN SHABILITACAOALUNOCOMPL WITH (NOLOCK)  
on SHABILITACAOALUNOCOMPL.idhabilitacaofilial = SHABILITACAOFILIAL.idhabilitacaofilial  
and SHABILITACAOALUNOCOMPL.ra = SCONTRATO.ra and SHABILITACAOALUNOCOMPL.codcoligada = SHABILITACAOFILIAL.codcoligada  
LEFT JOIN FCFOCOMPL (NOLOCK) ON FCFOCOMPL.CODCFO = FCFO.CODCFO    
AND FCFOCOMPL.CODCOLIGADA=FCFO.CODCOLIGADA    
LEFT JOIN SALUNO (NOLOCK) ON SALUNO.RA = SPARCELA.RA    
AND SALUNO.CODCOLIGADA = SPARCELA.CODCOLIGADA    
LEFT JOIN PPESSOA (NOLOCK) ON PPESSOA.CODIGO = SALUNO.CODPESSOA    
LEFT JOIN SMATRICPL (NOLOCK) ON SMATRICPL.RA = SALUNO.RA    
AND SMATRICPL.CODCOLIGADA = SALUNO.CODCOLIGADA    
    
    
    
    
AND SMATRICPL.IDPERLET IN (    
SELECT SPLETIVO.IDPERLET FROM SPLETIVO (NOLOCK)   
LEFT JOIN ZMDSPLETIVOINA (NOLOCK) ON SPLETIVO.CODCOLIGADA = ZMDSPLETIVOINA.CODCOLIGADA AND    
SPLETIVO.IDPERLET=ZMDSPLETIVOINA.IDPERLET    
WHERE ISNULL(ZMDSPLETIVOINA.INATIVA,0)=0    
)    
    
left join ZMDSPLETIVOINA (NOLOCK)    
on ZMDSPLETIVOINA.IDPERLET = SMATRICPL.IDPERLET    
/* STATUS REVISADOS A PEDIDO DO FINANCEIRO ATRAV�S DO CHAMADO 1041380 EM 29/06/2021*/    
--AND SMATRICPL.CODSTATUS IN(4,67,39,14,32,48,80,120,26,19,100,102,124,15,49,81,93,33,165,119,68,6,65,138,164,3,9,10,12,29,34,38,64,66,69,70,132,133,150,107,108,151,110,222,226,227,10,162,185,212,202,134,139)    
/* O AND abaixo foi comentado em 15/01/21 conforme solicita��o da area fianceira - ticket 964843 */    
/*AND SMATRICPL.CODSTATUS IN(4,67,39)*/    
    
-- Conforme solicitado pela area financeira, os criterios abaixo foram alterados. Substituido em 05/03/20    
/*    
AND SMATRICPL.IDPERLET IN (    
190    
,206    
,208    
)    
AND SMATRICPL.CODSTATUS IN (    
4    
,39    
,67    
,14 --J    
,120 --J    
)    
*/    
WHERE /*FLAN.DATAEMISSAO >= ''2015-01-01''    
AND*/ FLAN.DATAEMISSAO < DATEADD(DAY, 1, CAST(GETDATE() AS DATE))    
AND (    
FLAN.STATUSLAN IN (    
0    
,4    
)    
OR (    
FLAN.STATUSLAN IN (    
1    
,3    
)    
AND FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)    
)    
)    
AND FLAN.NFOUDUP <> 1    
AND FLAN.PAGREC = 1    
AND (    
FCFOCOMPL.STATUSJUR IS NULL    
OR FCFOCOMPL.STATUSJUR IN (    
''13100'',    
''13200''    
)    
)    
--AND FLAN.DATAVENCIMENTO BETWEEN DATEADD(YEAR, - 5, CAST(GETDATE() AS DATE)) AND DATEADD(DAY, - 5, CAST(GETDATE() AS DATE))    
AND FLAN.IDFAT IS NULL    
AND (    
FACORDO.STATUSEFETIVADO = ''4''    
OR FACORDO.STATUSEFETIVADO IS NULL    
)    
AND FLAN.CODTDO IN (    
''0009''    
,''0042''    
,''0043''    
,''0509''    
,''9112''    
,''0045''    
,''0611''    
,''0607''    
,''0612''    
,''0609''    
)    
AND FLAN.CODCFO NOT IN (    
''A39283''    
,''F00002''    
,''C00167''    
,''C10001''    
,''C10002''    
,''A00002''    
) AND FLAN.CODCOLIGADA = 1    
 ') h  
  where h.folhapag = 0  
--and SPARCELA.RA = ''164494'' ')    
                                                  
 ) Y                                
 inner join DB_INFO_GERENCIAIS_FAM.[dbo].[VW_BI_MATRICULAS_FAM_GI] m  (NOLOCK)                          
 on m.ra collate Latin1_General_CI_AS = Y.RA               
-- left join OPENQUERY([DTOTVS02],'SELECT * FROM FLANCOMPL') FLANCOMPL    
-- on flancompl.IDLAN = y.REFERENCIA        
                                                     
                                                        
   WHERE                                                       
  -- Y.RA = '00223708'                                                       
 --and                                                      
 y.dias_atraso between 1 and 1825          
 --and FLANCOMPL.COBTERCEIRIZADA = 'N�o'        
 group by                          
    y.CODCOLIGADA,                     
 y.CPF,                                                      
y.DATA_EMISSAO,                                                      
y.DATA_VENCIMENTO,                                                      
y.DIAS_ATRASO,                                                      
y.RA,                         
y.NOME_ALUNO,    
y.CODCCUSTO,
--y.ATIVIDADE,                                                      
--y.COD_CLIENTE,                                                      
y.NOME_CLIENTE,                                                      
y.STATUS_COBR,                                                      
y.CODTDO,                                                      
y.TIPO_DOCUMENTO,                                                      
y.REFERENCIA,                                                      
y.DATA_BAIXA,               
y.DATA_CONTABIL,                                                      
y.VALOR_ORIGINAL,                                                      
y.BOLSAS,                                                      
y.ORIGINAL_BAIXADO,                                                      
y.VALOR_BAIXA,                                                      
y.VALOR_ABERTO,                                                      
y.DATA_ATUALIZACAO,                            
y.CODCFO2,                    
y.CURSO                                           
                          
 ) v                                       
-- left join OPENQUERY([DTOTVS02],'SELECT * FROM SALUNO') SALUNO    
-- on saluno.RA = v.RA                                
 left join OPENQUERY([DTOTVS02],'SELECT * FROM ZMDSPLETIVOINA (NOLOCK)') ZMDSPLETIVOINA                             
 on ZMDSPLETIVOINA.IDPERLET = v.IDPERLET                                
-- where v. cpf = '09735570955'                                   
--where v.ra = '1481664'                                                     
  -- where v.ra = '00226694'                                                   
 group by CPF,                                                      
 --DATA_EMISSAO,                          
--DATA_VENCIMENTO,                                                      
v.RA,                     
v.CODCOLIGADA,                    
NOME_ALUNO,                                 
ZMDSPLETIVOINA.INATIVA,                        
CODCFO2,    
CODCCUSTO,
ORIGINAL_BAIXADO,                                                      
VALOR_BAIXA,                                                      
Valor_ABerto,  
--ATIVIDADE,               
--COD_CLIENTE                                                      
--NOME_CLIENTE                                                      
--STATUS_JUR,                                                      
--CODTDO,                                                      
--TIPO_DOCUMENTO,                                                      
REFERENCIA,        
TIPO_DOCUMENTO,
--DATA_BAIXA,                                                      
--DATA_CONTABIL,                                                      
--VALOR_ORIGINAL,                                                      
--BOLSAS,                                                      
--ORIGINAL_BAIXADO,                                                
--VALOR_BAIXA,                                                     
--DATA_ATUALIZACAO,                                            
--IDPERLET,                                      
CURSO                                                      
                                                      
                                                      
--select * from [dbo].[VW_GI_LANCAMENTOS_INAD_PY]                                                      
--where ra = '011339'                                                      
                                                      
/*SELECT cpf,i.NOME_ALUNO,i.VALOR_ORIGINAL                                 
FROM VW_GI_LANCAMENTOS_INAD_PY_2023 i                                   
where ra = 'E0515332'                                
                                
select * from                                 
*/ 
""",conn)

conn.close()

sp_fam.salvar_dataframe(lancamentos_Inadimplentes_2025, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/6 - Inadimplentes', 'lancamentos_Inadimplentes_2025.xlsx')
sp_fam.salvar_dataframe(lancamentos_Inadimplentes_2025, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/9 - Inadimplentes consolidado', 'lancamentos_Inadimplentes_2025.xlsx')
sp_fam.salvar_dataframe(lancamentos_Inadimplentes_2025, '/1 - Central de Atividades/1 - Periodico/8 - Planejamento e Permanência/10 - Inadimplentes consolidado', 'lancamentos_Inadimplentes_2025.xlsx')

sp_crefisa.salvar_dataframe(lancamentos_Inadimplentes_2025, '/01 - Financeiro/06 - Inadimplentes', 'lancamentos_Inadimplentes_2025.xlsx')
sp_crefisa.salvar_dataframe(lancamentos_Inadimplentes_2025, '/04 - Toscana/09 - Inadimplentes consolidado', 'lancamentos_Inadimplentes_2025.xlsx')
