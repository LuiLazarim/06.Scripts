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


# ### Extração dos dados

# In[]:
  
Acordo_consolidado = pd.read_sql("""

select   distinct  
isnull(t.CPF,m.RA) cpf,
isnull(t.ra,  m.RA) RA ,
m.curso curso,
IDACORDO,      
isnull(t.CODCONTRATO,'-') CODCONTRATO,      
Dt_Acordo AS Dt_Acordo,           
Matricula_Usuario,      
case  when  GUSUARIO.NOME is not null then GUSUARIO.NOME else 'Não Toscana' END as USUARIO_CRIACAO,      
--GUSRPERFIL.CODPERFIL,          
case when substring(t.template_acordo,1,14) = 'Acordo Toscana' then 'PRODUÇÃO TOSCANA' else t.Tipo_Producao END TP_PRODUCAO,    
isnull(t.IDPERLET,i.IDPERLET) IDPERLET,      
t.CODSERVICO,      
t.PARCELA,      
t.DTVENCIMENTO,      
isnull(m.VALORORIGINAL,Valor_PMT) Valor_PMT,      
isnull(m.VALORBAIXA,Valor_Baixado) Valor_Baixado,   
--Valor_Baixado,      
t.DATABAIXA,      
t.DATAPAG,      
Cod_Baixa,      
t.TIPOPARCELA,      
DESCRICAO,      
STATUS_ACORDO ,
datediff(day,t.DTVENCIMENTO,getdate()) as Dias_Atraso,
'-' as  modalidade,
t.idlan as  IDLAN,
STATUSLAN,
case 
when STATUSLAN = 0 then 'Em Aberto' 
when STATUSLAN = 1 then 'Baixado'
when STATUSLAN = 2 then 'Cancelado'
when STATUSLAN = 3 then 'Baixado por Acordo'
when STATUSLAN = 4 then 'Baixado parcialmente'
when STATUSLAN = 5 then 'Borderô'
END as DE_PARA_STATUSLAN 
from(      
  select  distinct h.*, m.cpf,  m.curso,   
   row_number() over(partition by h.ra order by h.ra,h.status_acordo) as UNIC
   from openquery([DTOTVS02],'   
Select distinct   
flan.CODIGOBARRA,
sparcela.ra,

FCFO.CGCCFO,
flan.idlan,
FLAN.STATUSLAN        
     ,FACORDO.IDACORDO   
	 ,facordo.CODCFO
     ,SPARCELA.CODCONTRATO          
     ,FACORDO.RECCREATEDON Dt_Acordo          
   ,facordo.RECCREATEDBY as USUARIOCRIACAO          
     ,FLAN.USUARIOCRIACAO Matricula_Usuario          
     ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO          
              FROM GUSRPERFIL          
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
      WHEN ACR.CANCELADO = 0 AND ACR.QUEBRADO = 0 THEN ''Em Andamento''        
	  WHEN ACR.BAIXADO  > 0  THEN ''BAIXADO''
     ELSE ''OUTROS'' END AS STATUS_ACORDO    

    From FLAN    WITH (NOLOCK)      
    left JOIN FACORDOREL  WITH (NOLOCK)        
      ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA          
      AND FLAN.IDLAN = FACORDOREL.IDLAN          
      AND FACORDOREL.CLASSIFICACAO = 2          
    LEFT JOIN SLAN   WITH (NOLOCK)        
     on SLAN.CODCOLIGADA = FLAN.CODCOLIGADA          
     and SLAN.IDLAN = FLAN.IDLAN          
    Left JOIN SPARCELA  WITH (NOLOCK)         
     On SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA          
     and SLAN.IDPARCELA = SPARCELA.IDPARCELA          
    left JOIN FACORDO   WITH (NOLOCK)        
      ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA          
      AND FACORDOREL.IDACORDO = FACORDO.IDACORDO          
    left JOIN FTEMPLATEACORDO WITH (NOLOCK)         
     ON FACORDO.CODCOLIGADA = FTEMPLATEACORDO.CODCOLIGADA          
     AND FACORDO.IDTEMPLATEACORDO = FTEMPLATEACORDO.IDTEMPLATEACORDO          
    INNER JOIN GUSUARIO  WITH (NOLOCK)         
     ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO          
    INNER JOIN FCFO WITH (NOLOCK)          
      ON FCFO.CODCFO = FLAN.CODCFO          
     AND FLAN.CODCOLCFO = FCFO.CODCOLIGADA          
    left JOIN FLANBAIXA WITH (NOLOCK)           
   ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA          
        AND FLAN.IDLAN = FLANBAIXA.IDLAN          
     AND FLANBAIXA.STATUS <> 1          
    LEFT JOIN (SELECT DISTINCT CODCONTRATO, CODSERVICO, COUNT(IDPARCELA) AS QTD_PMT           
          FROM SPARCELA WITH (NOLOCK) WHERE CODSERVICO IN (''2'',''34'') GROUP BY CODCONTRATO, CODSERVICO) QTD ON SPARCELA.CODCONTRATO = QTD.CODCONTRATO          
    LEFT JOIN (SELECT SPA.RA, SPA.CODCONTRATO,          
        SUM(CASE WHEN FLA.STATUSLAN = 0 AND FLA.DATAVENCIMENTO >= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END) AS ''ABERTO'',          
        SUM(CASE WHEN FLA.STATUSLAN = 0 AND FLA.DATAVENCIMENTO <= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END) AS ''QUEBRADO'',          
        SUM(CASE WHEN FLA.STATUSLAN = 1 OR FLA.STATUSLAN = 3 OR FLA.STATUSLAN = 4 THEN 1 ELSE 0 END) AS ''BAIXADO'',          
        SUM(CASE WHEN FLA.STATUSLAN = 2 THEN 1 ELSE 0 END) AS ''CANCELADO''          
          FROM SPARCELA SPA WITH (NOLOCK)          
          LEFT JOIN SLAN SLA WITH (NOLOCK) ON SPA.CODCOLIGADA = SLA.CODCOLIGADA AND SPA.IDPARCELA = SLA.IDPARCELA          
          LEFT JOIN FLAN FLA WITH (NOLOCK) ON SPA.CODCOLIGADA = FLA.CODCOLIGADA AND SLA.IDLAN = FLA.IDLAN          
          GROUP BY SPA.RA, SPA.CODCONTRATO) ACR ON SPARCELA.CODCONTRATO = ACR.CODCONTRATO AND SPARCELA.RA = ACR.RA          
      
    where CAST(FLAN.DaTaVENCIMENTO AS DATE)  >= ''2021-01-01''           
  --  AND FLAN.DATABAIXA IS NULL           
    ORDER BY 12 desc        
    OFFSET 12 ROWS     '   
) h      

                  		left join DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)
	on m.RA collate Latin1_General_CI_AS = h.RA and h.IDPERLET = m.IDPERLET

order by h.ra,h.STATUS_ACORDO offset 0 rows      
)t     
left join openquery([DTOTVS02],'SELECT * FROM FCFO WITH (NOLOCK)') FCFO
on fcfo.codcfo  = t.CODCFO
   left join  openquery([DTOTVS02],'SELECT * FROM GUSUARIO WITH (NOLOCK)') GUSUARIO       
on GUSUARIO.CODUSUARIO = t.USUARIOCRIACAO         
inner join DB_INFO_GERENCIAIS_FAM..TB_GI_ACORDOS_PBI m  WITH (NOLOCK)         
on  t.idacordo = m.ID_ACORDO and t.idperlet = m.IDPERLET and t.idlan = m.IDLAN      
left join DB_INFO_GERENCIAIS_FAM..VW_GI_LANCAMENTOS_INAD_PY_2023v2 i WITH (NOLOCK)        
on i.CPF collate Latin1_General_CI_AS = replace(replace(FCFO.CGCCFO,'.',''),'-','')         
left join  openquery([DTOTVS02],'SELECT * FROM sparcela WITH (NOLOCK) ') sparcela       
on sparcela.ra collate SQL_Latin1_General_CP1_CI_AI = i.RA and sparcela.IDPERLET = i.IDPERLET        
--where t.RA = 'S0357763'

--where    t.ra = '149592'        
-- where        ra = '017586'     
--t.id_acordo = '161885'           
/*        
select * from facordo        
where idacordo = '179586'        
  select * from FACORDOREL        
where idacordo = '179586'        
select * from GUSUARIO        
where GUSUARIO.CODUSUARIO = '2802604'        
  select * from GUSUARIO        
where GUSUARIO.CODUSUARIO = '053324'        
  select * from facordo        
where idacordo = '179586'        
*/    
-- where t.UNIC < 2   
--where t.RA = '017586' 
-- where    t.IDACORDO = '189734'  
  /*
select fcfo.NOME,facordo.* from FACORDO
inner join FCFO
on fcfo.CODCFO = facordo.CODCFO
where idacordo = '189734'
*/
-- select flan.DATABAIXA from FLAN
-- where idlan = '3536965' 
                         
""",conn) 

conn.close()

hoje = datetime.today().strftime('%Y%m%d')
nome_arquivo = f'Acordos_Consolidado_ {hoje}.xlsx'
sp_fam.salvar_dataframe(Acordo_consolidado,'/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/1 - Acordo consolidado','Acordos_Consolidado.xlsx')
sp_fam.salvar_dataframe(Acordo_consolidado, '/1 - Central de Atividades/1 - Periodico/4 - Toscana/4 - Cobrança/1 - Acordo consolidado/Historico', nome_arquivo)

sp_crefisa.salvar_dataframe(Acordo_consolidado,'/04 - Toscana/04 - Cobrança/01 - Acordo consolidado','Acordos_Consolidado.xlsx')
sp_crefisa.salvar_dataframe(Acordo_consolidado, '/04 - Toscana/04 - Cobrança/01 - Acordo consolidado/01 - Historico', nome_arquivo)