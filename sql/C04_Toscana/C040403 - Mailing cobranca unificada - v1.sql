use master

SELECT CONCAT (          
   'NUM_CPF,'          
   ,'NOME,'          
   ,'VALOR_ABERTO,'          
 --  ,'TIPO_CURSO,'                
   ,'DDD,'  
   ,'TELEFONE,'  
   ,'DDD2,'  
   ,'TELEFONE2,'  
   ,'DDD3,'                                                                          
   ,'TELEFONE3,'  
   ,'DDD4,'  
   ,'TELEFONE4,'  
   ,'DDD5,'  
   ,'TELEFONE5,'  
   ,'DDD6,'  
   ,'TELEFONE6,'  
   ,'DDD7,'  
   ,'TELEFONE7,'         
   ,'TIPO_CURSO,'      
   ,'Dias_Atraso,'   
   ,'CURSO,'   
   ,'SEMESTRE,'   
   ,'CARTEIRA,'   
   ,'DATA,'   
   ,'FAIXA_VALOR_ATRASO,'   
   ,'FAIXA_DIAS_EM_ATRASO,'  
   ,'PERIODO_CURSO,'  
   ,'AREA,'  
   ,'RA,'  
   ,'CIDADE,'  
   ,'IDADE,'  
   ,'HISTORICO_ACORDO,'  
   ,'SEXO,'  
   ,'PERIODO,'  
   ,'DISPARO,'  
   ,'DATA_DISPARO,'  
   ,'FAIXA_IDADE,'  
   ,'SCORE,'
   ,'ATIVIDADE'
   )          
           
 UNION ALL          
           
 SELECT CONCAT (          
   REPLACE(REPLACE(B.CPF, '-', ''), '.', ''),',',--NUM_CPF          
   PRI_NOME,',',--PRI_NOME          
  cast(VALOR_ABERTO as varchar(255)) collate Latin1_General_CI_AS ,',',--VALOR_ABERTO          
 --  '',',',--CIDADE          
LEFT(TELEFONE1 COLLATE DATABASE_DEFAULT, 2),',',                        
  --TB.TELEFONE,',',                                         
LEFT(TELEFONE1 COLLATE DATABASE_DEFAULT, 2) + SUBSTRING(TELEFONE1 COLLATE DATABASE_DEFAULT,3,LEN(TELEFONE1)),',',                       
      
case when TELEFONE2 = telefone1 then ' ' else LEFT(TELEFONE2 COLLATE DATABASE_DEFAULT, 2) END,',',    
case when TELEFONE2 = telefone1 then ' ' else LEFT(TELEFONE2 COLLATE DATABASE_DEFAULT, 2) + SUBSTRING(TELEFONE2 COLLATE DATABASE_DEFAULT,3,LEN(TELEFONE2)) END,',',                         
  --TB.TELEFONE,',',                      
                        
case when TELEFONE3 = telefone2 or TELEFONE3 = telefone1 then ' ' else LEFT(TELEFONE3 COLLATE DATABASE_DEFAULT, 2) END,',',  
case when TELEFONE3 = telefone2 or TELEFONE3 = telefone1  then ' ' else LEFT(TELEFONE3 COLLATE DATABASE_DEFAULT, 2)  + SUBSTRING(TELEFONE3 COLLATE DATABASE_DEFAULT,3,LEN(TELEFONE3)) END,',',                        
      
LEFT(' ' COLLATE DATABASE_DEFAULT, 2),',',                         
  --TB.TELEFONE,',',                      
                        
LEFT(' ' COLLATE DATABASE_DEFAULT, 2) + SUBSTRING(' 'COLLATE DATABASE_DEFAULT,3,LEN(' ')),',',                       
      
LEFT(' ' COLLATE DATABASE_DEFAULT, 2),',',                      
  --TB.TELEFONE,',',                      
                        
LEFT(' ' COLLATE DATABASE_DEFAULT, 2) + SUBSTRING(' 'COLLATE DATABASE_DEFAULT,3,LEN(' ')),',',                        
      
LEFT(' ' COLLATE DATABASE_DEFAULT, 2),',',                   
  --TB.TELEFONE,',',                      
                        
LEFT(' ' COLLATE DATABASE_DEFAULT, 2) + SUBSTRING(' 'COLLATE DATABASE_DEFAULT,3,LEN(' ')),',',                        
      
LEFT(' ' COLLATE DATABASE_DEFAULT, 2),',',                      
  --TB.TELEFONE,',',                      
                        
LEFT(' ' COLLATE DATABASE_DEFAULT, 2) + SUBSTRING(' 'COLLATE DATABASE_DEFAULT,3,LEN(' ')),',',                      
           
   MODALIDADE,',', --MODALIDADE         
   Dias_Atraso,',', --Dias_Atraso      
   CURSO,',', --CURSO       
   SEMESTRE,',', --SEMESTRE       
   CARTEIRA,',', --CARTEIRA   
   DATA,',', --DATA   
   FAIXA_VALOR_ATRASO,',', --FAIXA_VALOR_ATRASO   
   FAIXA_DIAS_EM_ATRASO,',', --FAIXA_DIAS_EM_ATRASO   
   PERIODO_CURSO,',', --PERIODO_CURSO   
   AREA,',', --AREA   
   RA,',', --RA   
   CIDADE,',', --CIDADE   
   IDADE,',', --IDADE   
   HISTORICO_ACORDO,',', --HISTORICO_ACORDO  
   SEXO,',', --SEXO   
   PERIODO,',', --PERIODO   
   DISPARO,',', --DISPARO   
   DATA_DISPARO,',', --DATA_DISPARO   
   FAIXA_IDADE,',', --FAIXA_IDADE   
   FAIXA_IDADE,',', --FAIXA_IDADE   
   ATIVIDADE --ATIVIDADE  
     
   )          
 FROM (SELECT DISTINCT
p.telefone1,  
p.telefone2,  
p.telefone3,  
l.NOME_ALUNO as 'PRI_NOME',  
l.CPF,  
l.ATIVIDADE,
l.VALOR_ABERTO,  
' ' as PERFIL,  
TIPO_CURSO as MODALIDADE,  
l.Dias_Atraso,  
l.CURSO,  
m.CODPERLET as SEMESTRE,  
'COB FAM' as CARTEIRA,  
GETDATE() as DATA,  
  
case   
when l.VALOR_ORIGINAL between '0' and '100.00' then '0 a 100.00 R$'  
when l.VALOR_ORIGINAL between '101' and '500.00' then '101 a 500.00 R$'  
when l.VALOR_ORIGINAL between '501.00' and '1000.00' then '501 a 1000.00 R$'  
else '+1000' END as  
FAIXA_VALOR_ATRASO,  
  
case   
when l.Dias_Atraso  between 1 and 100 then  '1 a 100'  
when l.Dias_Atraso  between 101 and 500 then  '101 a 500'  
when l.Dias_Atraso  between 101 and 500 then  '501 a 1000'  
else '+1000' END  
as FAIXA_DIAS_EM_ATRASO,  
  
m.PERIODO_MAX as PERIODO_CURSO,  
'COBRANCA' as AREA,  
p.ESTADO,  
l.RA,  
p.CIDADE,  
DATEDIFF(YEAR,p.DTNASCIMENTO,GETDATE()) as IDADE,  
COUNT(q.IDACORDO) as HISTORICO_ACORDO,  
SEXO,  
m.PERIODO,  
'-' as DISPARO,  
GETDATE() as DATA_DISPARO,  
case when   
DATEDIFF(YEAR,p.DTNASCIMENTO,GETDATE()) between 15 and 20 then '15 a 20'  
when   
DATEDIFF(YEAR,p.DTNASCIMENTO,GETDATE()) between 20 and 30 then '20 a 30'  
when   
DATEDIFF(YEAR,p.DTNASCIMENTO,GETDATE()) between 31 and 40 then '31 a 40'  
else '+40' END   
as FAIXA_IDADE,  
'-' as SCORE  ,
case when b.codbolsa IN (2,62,75) and Ativa = 'N' then 'Out' else 'IN'  END as FIES

  
  

  
from DB_INFO_GERENCIAIS_FAM..VW_GI_LANCAMENTOS_INAD_PY_2023v2 l WITH (NOLOCK)  
inner join DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)  
ON m.CPF = l.CPF COLLATE SQL_Latin1_General_CP1_CI_AI
AND m.IDPERLET = l.IDPERLET
AND m.CURSO = l.CURSO COLLATE SQL_Latin1_General_CP1_CI_AI 
inner join openquery([DTOTVS02],'SELECT * FROM PPESSOA WITH (NOLOCK)') p  
on p.CPF collate SQL_Latin1_General_CP1_CI_AI = m.CPF  
inner join DB_INFO_GERENCIAIS_FAM..TB_GI_COB_COLCHAO_ACORDOS_FAM q WITH (NOLOCK)  
on q.RA collate  SQL_Latin1_General_CP1_CI_AI = l.RA   
left join openquery([DTOTVS02],'SELECT * FROM SBOLSAALUNO WITH (NOLOCK)') b
on b.ra collate SQL_Latin1_General_CP1_CI_AI = l.RA and 
b.idperlet = l.IDPERLET 
where m.curso not in ('MEDICINA')

and l.ra <> 'E0553091'
  
group by   
  
telefone1,  
telefone2,  
NOME_ALUNO,  
l.CPF,  
VALOR_ABERTO,  
TIPO_CURSO,  
l.Dias_Atraso,  
l.CURSO,  
m.CODPERLET,  
l.VALOR_ABERTO,  
l.VALOR_ORIGINAL,  
m.PERIODO,  
m.PERIODO_MAX,  
p.estado,  
l.RA,  
p.cidade,  
p.DTNASCIMENTO,  
p.SEXO,  
p.telefone3,
l.ATIVIDADE,
b.CODBOLSA,
b.Ativa
) B  
where b.FIES = 'IN'