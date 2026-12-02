use DB_INFO_GERENCIAIS_FAM

--exec SP_GI_ATUALIZA_BI_MATRICULAS

select           
          
RA,          
NOME,          
CPF,          
NUMERO_INSCRICAO,          
DTMATRICULA,          
DTINSCRICAO,          
Status_matricula,          
Diferen�a,          
Tipo_Matricula,          
CUPOM_INSCRICAO,          
LINHAS,          
BOLSA,          
CURSO          
          
          
from (          
select           
          
RA,          
NOME,          
CPF,          
NUMERO_INSCRICAO,          
DTMATRICULA,          
DTINSCRICAO,          
Status_matricula,          
Diferen�a,          
Tipo_Matricula,          
CUPOM_INSCRICAO,          
LINHAS,          
BOLSA,          
CURSO,          
LINHA2          
          
from (          
SELECT f.*,          
          
row_number() over(partition by ra,dtmatricula, curso order by ra, curso) LINHA2          
FROM (                   
SELECT DISTINCT                  
TB.RA ,                  
TB.NOME  ,                  
TB.CPF,                  
PSI.CODPSINSCRICAO AS NUMERO_INSCRICAO,                  
TB.DTMATRICULA,               
psi.reccreatedon as DTINSCRICAO,                  
TB.STATUS Status_matricula ,                  
DATEDIFF(DAY,psi.reccreatedon,TB.DTMATRICULA) Diferen�a,                  
TB.TIPOMATRICULA Tipo_Matricula ,                   
isnull(               
CASE WHEN PSL.CONSULTORORIGEM in ('campanha_modo_turbo','260080') then PSI.IDCONSULTOR              
when PSL.CONSULTORORIGEM <> 'campanha_modo_turbo' then  isnull(IIF (RTRIM(LTRIM(PSL.CONSULTORORIGEM))= ' ',PSL.IDCONSULTOR,PSL.CONSULTORORIGEM),              
PSI.IDCONSULTOR) END,PSI.IDCONSULTOR) AS CUPOM_INSCRICAO,                
TB.TIPOMATRICULA as TIPOMATRICULA,            
ROW_NUMBER () OVER (PARTITION BY TB.CPF,TB.CURSO,psi.codpsinscricao, tb.idhabilitacaofilial ORDER BY PSI.CODPSINSCRICAO, PSI.RECCREATEDON) AS LINHAS,                 
 tb.CODBOLSA as BOLSA,              
 TB.CURSO AS CURSO                
FROM   TB_BI_MATRICULAS TB          
INNER JOIN OPENQUERY([DTOTVS01],'Select * from PPESSOA  WITH (NOLOCK)') PP on PP.CPF collate SQL_Latin1_General_CP1_CI_AI = TB.CPF      
LEFT JOIN DBPSFAM.DBO.PSPESSOA PSP (NOLOCK) ON  (PP.CPF = PSP.CPF)                      
LEFT JOIN DBPSFAM.DBO.PSINSCRICAO PSI (NOLOCK) ON (PSI.CODPSPESSOA = PSP.CODPSPESSOA AND PSI.IDPERLET = TB.IDPERLET  AND PSI.RA collate SQL_Latin1_General_CP1_CI_AI = TB.RA)                       
LEFT JOIN DBPSFAM.DBO.PSLEAD PSL  WITH (NOLOCK) ON (PSI.CODPSINSCRICAO = PSL.CODPSINSCRICAO)                
      
WHERE                 
--SA.CODCOLIGADA = 1  AND               
TB.TIPOMATRICULA IN ('MATRICULA','MATR�CULA')  AND                
TB.STATUS in ('Matriculado','Matr�culado')            
) F               
          
WHERE                   
F.LINHAS = 1            
--and           
--f.ra = 'E0545154'           
ORDER BY F.NOME offset 0 rows          
) h          
where h.LINHA2 = 1          
          
and h.DTMATRICULA between '2026-03-01 00:00:00' and '2026-04-10 23:59:00'
and h.CUPOM_INSCRICAO LIKE 'TOSCANA%'    
and h.DTINSCRICAO <= '2026-03-31 23:59:59'      
and h.CURSO not in ('medicina')    
  ) l 