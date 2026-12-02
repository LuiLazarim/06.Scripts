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

cursor.execute("DB_INFO_GERENCIAIS_FAM..SP_TB_GI_LANCAMENTOS_INAD_PY_2023v2")
print("Atualização da procedure realizada !")

cursor.execute("DB_INFO_GERENCIAIS_FAM..SP_GI_ACORDOS_RODRIGO")
print("Atualização da procedure realizada !")

cursor.close()


Colchao = pd.read_sql("""
SELECT  DISTINCT
t.cpf as CPF,
t.RA as RA,
t.curso as CURSO,
t.IDACORDO,
t.CODCONTRATO,
t.Dt_Acordo,
t.Matricula_Usuario,
case  when  GUSUARIO.NOME is not null then GUSUARIO.NOME else 'Não Toscana' END as USUARIO_CRIACAO,    
case when substring(t.template_acordo,1,14) = 'Acordo Toscana' then 'PRODUÇÃO TOSCANA' else t.Tipo_Producao END TP_PRODUCAO,  
t.IDPERLET,
t.CODSERVICO,
t.PARCELA,
t.DTVENCIMENTO,
t.Valor_PMT,
t.Valor_Baixado,
t.DATABAIXA,
t.DATAPAG,
t.Cod_Baixa,
t.TIPOPARCELA,
t.DESCRICAO,
t.STATUS_ACORDO,
case when STATUS_ACORDO IN ('BAIXADO','Cumprido') then 0 else  isnull(t.Dias_Atraso,i.Dias_Atraso) END as Dias_Atraso,
'-' as modalidade,
t.STATUSLAN,

VENCLAN,
dataacordo,
case when DATEDIFF(day, CAST(flan.DATAVENCIMENTO AS DATE), cast(t.Dt_Acordo as date)) < 0 then  DATEDIFF(day, CAST(flan.RECCREATEDON AS DATE), cast(t.Dt_Acordo as date)) else DATEDIFF(day, CAST(flan.DATAVENCIMENTO AS DATE), cast(t.Dt_Acordo as date))  END  as  Dias_Atraso_Acordo
from (
select distinct h.*, m.cpf,  m.curso,   
   row_number() over(partition by h.ra,statuslan order by h.ra) as UNIC

FROM OPENQUERY([DTOTVS02],'
Select distinct   
flan.CODIGOBARRA,
sparcela.ra,
case when DATEDIFF(day,CAST(flan.DATAVENCIMENTO AS DATE),getdate()) < 0 then  
DATEDIFF(day,CAST(flan.RECCREATEDON AS DATE),getdate()) else DATEDIFF(day,CAST(flan.DATAVENCIMENTO AS DATE), getdate())  END  as  Dias_Atraso,
facordo.data as dataacordo,
FCFO.CGCCFO,
flan.idlan,
flan.DATAVENCIMENTO as VENCLAN,
FLAN.STATUSLAN        
     ,FACORDO.IDACORDO   
	 ,facordo.CODCFO
     ,SPARCELA.CODCONTRATO          
     ,FACORDO.RECCREATEDON Dt_Acordo          
   ,facordo.RECCREATEDBY as USUARIOCRIACAO          
     ,FLAN.USUARIOCRIACAO Matricula_Usuario          
     ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO          
              FROM GUSRPERFIL  WITH (NOLOCK)         
              WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''          
              OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'' )          
              AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO )          
        THEN GUSUARIO.NOME          
      ELSE          
       ''Não Toscana''          
      END          AS Usuario_Criacao          
     ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO          
              FROM GUSRPERFIL          
              WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''          
              OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'' )          
              AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO )          
       THEN ''Produção Toscana''          
      ELSE          
       ''produção Não Toscana''          
      END          AS Tipo_Producao           
     ,sparcela.IDPERLET           
     ,SPARCELA.CODSERVICO          
     ,SPARCELA.PARCELA          
     ,CAST(DaTaVENCIMENTO AS DATE) DTVENCIMENTO          
     ,CAST(FLAN.valororiginal  AS FLOAT) Valor_PMT          
     ,CAST(FLAN.VALORBAIXADO AS FLOAT) Valor_Baixado          
     ,FLAN.DATABAIXA          
   ,GUSUARIO.NOME as USUARIO_CRIACAO_ATUAL            
, FTEMPLATEACORDO.DESCRICAO AS TEMPLATE_ACORDO      
     ,FLAN.DATAPAG          
     ,FLANBAIXA.CODEVENTOBAIXA Cod_Baixa          
     ,TIPOPARCELA          
     ,FTEMPLATEACORDO.DESCRICAO          
     ,CASE WHEN ACR.BAIXADO = QTD.QTD_PMT THEN ''Cumprido''          
      WHEN ACR.CANCELADO > 0 THEN ''Cancelado''          
      WHEN ACR.QUEBRADO > 0 and CAST(DaTaVENCIMENTO AS DATE) < getdate() -1 THEN ''Quebrado''          
      WHEN statuslan = 0 then ''Em andamento''        
	  WHEN statuslan  in(1,3,4)  THEN ''BAIXADO''
     ELSE ''OUTROS'' END AS STATUS_ACORDO    ,   
	 (select top 1  f.IDLAN   from  FACORDOREL f WITH (NOLOCK) where f.IDACORDO = facordorel.IDACORDO and f.classificacao = 1 order by f.idlan) PRIM_LAN,
	(select top 1  f.RECCREATEDON from  FACORDOREL f WITH (NOLOCK) where f.IDACORDO = facordorel.IDACORDO and f.classificacao = 2 order by f.idlan) SEG_LAN
    From FLAN  WITH (NOLOCK)         
    left JOIN FACORDOREL WITH (NOLOCK)          
      ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA          
      AND FLAN.IDLAN = FACORDOREL.IDLAN          
      AND FACORDOREL.CLASSIFICACAO = 2          
    LEFT JOIN SLAN WITH (NOLOCK)           
     on SLAN.CODCOLIGADA = FLAN.CODCOLIGADA          
     and SLAN.IDLAN = FLAN.IDLAN          
    Left JOIN SPARCELA WITH (NOLOCK)          
     On SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA          
     and SLAN.IDPARCELA = SPARCELA.IDPARCELA          
    left JOIN FACORDO WITH (NOLOCK)          
      ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA          
      AND FACORDOREL.IDACORDO = FACORDO.IDACORDO          
    left JOIN FTEMPLATEACORDO WITH (NOLOCK)          
     ON FACORDO.CODCOLIGADA = FTEMPLATEACORDO.CODCOLIGADA          
     AND FACORDO.IDTEMPLATEACORDO = FTEMPLATEACORDO.IDTEMPLATEACORDO          
    INNER JOIN GUSUARIO WITH (NOLOCK)          
     ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO          
    INNER JOIN FCFO   WITH (NOLOCK)       
      ON FCFO.CODCFO = FLAN.CODCFO          
     AND FLAN.CODCOLCFO = FCFO.CODCOLIGADA          
    left JOIN FLANBAIXA WITH (NOLOCK)           
   ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA          
        AND FLAN.IDLAN = FLANBAIXA.IDLAN          
     AND FLANBAIXA.STATUS <> 1          
    LEFT JOIN (SELECT DISTINCT CODCONTRATO, CODSERVICO, COUNT(IDPARCELA) AS QTD_PMT           
          FROM SPARCELA WITH (NOLOCK)  WHERE CODSERVICO IN (''2'',''34'') GROUP BY CODCONTRATO, CODSERVICO) QTD ON SPARCELA.CODCONTRATO = QTD.CODCONTRATO          
    LEFT JOIN (SELECT SPA.RA, SPA.CODCONTRATO,          
        SUM(CASE WHEN FLA.STATUSLAN = 0 AND FLA.DATAVENCIMENTO >= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END) AS ''ABERTO'',          
        SUM(CASE WHEN FLA.STATUSLAN = 0 AND FLA.DATAVENCIMENTO < CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END) AS ''QUEBRADO'',          
        SUM(CASE WHEN FLA.STATUSLAN in(1,3,4) THEN 1 ELSE 0 END) AS ''BAIXADO'',          
        SUM(CASE WHEN FLA.STATUSLAN = 2 THEN 1 ELSE 0 END) AS ''CANCELADO'' ,
		SPA.IDPERLET
          FROM SPARCELA SPA WITH (NOLOCK)          
          LEFT JOIN SLAN SLA ON SPA.CODCOLIGADA = SLA.CODCOLIGADA AND SPA.IDPARCELA = SLA.IDPARCELA          
          LEFT JOIN FLAN FLA ON SPA.CODCOLIGADA = FLA.CODCOLIGADA AND SLA.IDLAN = FLA.IDLAN          
          GROUP BY SPA.RA, SPA.CODCONTRATO,SPA.IDPERLET) ACR ON SPARCELA.CODCONTRATO = ACR.CODCONTRATO AND SPARCELA.RA = ACR.RA AND SPARCELA.IDPERLET = ACR.IDPERLET         
      
    where CAST(FLAN.DaTaVENCIMENTO AS DATE)  >= ''2021-01-01''           
  --  AND FLAN.DATABAIXA IS NULL           
    ORDER BY 12 desc        
    OFFSET 12 ROWS       

' ) as h
		left join DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)
	on m.RA collate Latin1_General_CI_AS = h.RA and h.IDPERLET = m.IDPERLET
	--where IDACORDO = '222089'
order by h.ra,h.STATUS_ACORDO offset 0 rows      
)t     


left join openquery([DTOTVS02],'SELECT * FROM FCFO WITH (NOLOCK)') FCFO
on fcfo.codcfo  = t.CODCFO
   left join  openquery([DTOTVS02],'SELECT * FROM GUSUARIO WITH (NOLOCK)') GUSUARIO       
on GUSUARIO.CODUSUARIO = t.USUARIOCRIACAO         
inner join DB_INFO_GERENCIAIS_FAM..TB_GI_ACORDOS_PBI m   WITH (NOLOCK)        
on  t.idacordo = m.ID_ACORDO and t.idperlet = m.IDPERLET and t.idlan = m.IDLAN      
left join DB_INFO_GERENCIAIS_FAM..TB_GI_LANCAMENTOS_INAD_PY_2023v2 i  WITH (NOLOCK)      
on i.CPF collate Latin1_General_CI_AS = replace(replace(FCFO.CGCCFO,'.',''),'-','')         
left join  openquery([DTOTVS02],'SELECT * FROM sparcela WITH (NOLOCK) ') sparcela       
on sparcela.ra collate SQL_Latin1_General_CP1_CI_AI = i.RA and sparcela.IDPERLET = i.IDPERLET        

left join openquery([DTOTVS02],'SELECT DISTINCT IDLAN,DATAVENCIMENTO,RECCREATEDON,STATUSLAN FROM FLAN WITH (NOLOCK)') flan
on flan.IDLAN = t.PRIM_LAN

--where t.ra = '114599'                          
""",conn) 

conn.close()

hoje = datetime.today().strftime('%Y%m%d')
nome_arquivo = f'Analitico_Colchao_Novo_ {hoje}.xlsx'
sp_fam.salvar_dataframe(Colchao,'/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/5 - Colchao Novo','Analitico_Colchao_Novo.xlsx')
sp_fam.salvar_dataframe(Colchao, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/5 - Colchao Novo/Historico', nome_arquivo)

sp_crefisa.salvar_dataframe(Colchao,'/04 - Toscana/04 - Cobrança/05 - Colchao de acordos','Analitico_Colchao_Novo.xlsx')
sp_crefisa.salvar_dataframe(Colchao, '/04 - Toscana/04 - Cobrança/05 - Colchao de acordos/01 - Historico', nome_arquivo)