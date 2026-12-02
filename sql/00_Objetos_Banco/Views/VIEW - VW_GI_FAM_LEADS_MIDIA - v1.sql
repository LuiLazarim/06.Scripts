USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext VW_GI_FAM_LEADS_MIDIA
    
CREATE OR ALTER view VW_GI_FAM_LEADS_MIDIA as                   
select distinct                
t.CODCOLIGADA,                
t.codpslead,                
t.CELULAR,                 
t.EMAIL,                
t.CODPSINSCRICAO,                
t.nome,                
t.UTMSOURCE ,                
t.DATA_INSCRICAO_LEAD,                
t.RECMODIFIEDON,                
t.DESCRICAO,              
t.IDPERLET as IDPERLET     ,        
IDPERLET_INSCRICAO        
                
from (                
select distinct                  
pslead.CODCOLIGADA,                
pslead.codpslead,          
PSINSCRICAO.IDPERLET as IDPERLET_INSCRICAO,     
PSLEADPREFERENCIA.IDPERLET,    
pslead.CELULAR,       
pslead.EMAIL,                
pslead.CODPSINSCRICAO,                
PSLEAD.nome,                
pslead.UTMSOURCE ,                
pslead.RECCREATEDON as DATA_INSCRICAO_LEAD,                
pslead.RECMODIFIEDON,                
PSMIDIA.DESCRICAO,                
ROW_NUMBER() over(partition by PSLEAD.nome, pslead.CELULAR order by pslead.RECCREATEDON desc) filtro            
from dbpsfam..PSLEAD    WITH (NOLOCK)       
left join DBPSFAM..PSLEADPREFERENCIA WITH (NOLOCK)  
on PSLEADPREFERENCIA.CODPSLEAD = PSLEAD.CODPSLEAD and PSLEADPREFERENCIA.ativo = 1    
left join dbpsfam..PSCANDIDATOMIDIA  WITH (NOLOCK)                
on PSLEAD.CODPSLEAD = PSCANDIDATOMIDIA.CODPSLEAD and pslead.CODCOLIGADA = PSCANDIDATOMIDIA.CODCOLIGADA                  
left join dbpsfam..PSMIDIA  WITH (NOLOCK)                 
on PSMIDIA.CODPSMIDIA = PSCANDIDATOMIDIA.CODPSMIDIA                
left join dbpsfam..PSINSCRICAO    WITH (NOLOCK)        
on PSINSCRICAO.CODPSINSCRICAO = PSLEAD.CODPSINSCRICAO        
               
) t                
          
         
                
where convert(date,cast(t.DATA_INSCRICAO_LEAD as date),103) >= '2024-06-01'               
and t.filtro  <= 1          
--and t.CODPSINSCRICAO = '239152'        
--and t.CODPSLEAD = '39420'    
                
group by                
                
t.CODCOLIGADA,                
t.codpslead,                
t.CELULAR,                 
t.EMAIL,                
t.CODPSINSCRICAO,                
t.nome,                
t.UTMSOURCE ,                
t.DATA_INSCRICAO_LEAD,                
t.RECMODIFIEDON,                
t.DESCRICAO,        
t.IDPERLET_INSCRICAO    ,    
t.IDPERLET    