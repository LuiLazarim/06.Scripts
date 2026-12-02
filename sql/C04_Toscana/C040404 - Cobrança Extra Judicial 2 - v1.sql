USE DB_INFO_GERENCIAIS_FAM;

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
from VW_GI_LANCAMENTOS_INAD_PY_2023v2   t 
left join OPENQUERY([DTOTVS01],'select * from ppessoa') p
on p.CPF collate SQL_Latin1_General_CP1_CI_AI = t.CPF  collate SQL_Latin1_General_CP1_CI_AI
  --LEFT JOIN
  -- corporerm..EPROFISS m
--  on p.CODPROFISSAO = m.CODCLIENTE
 
   left join OPENQUERY([DTOTVS01],'select * from SCONTRATO') par on par.ra collate Latin1_General_CI_AS = t.RA collate Latin1_General_CI_AS and par.IDPERLET = t.IDPERLET
   left join tb_bi_matriculas m
   ON m.RA COLLATE Latin1_General_CI_AS = t.RA COLLATE Latin1_General_CI_AS
AND t.IDPERLET = m.IDPERLET
AND m.CURSO COLLATE Latin1_General_CI_AS = t.CURSO COLLATE Latin1_General_CI_AS
WHERE 
t.CPF collate SQL_Latin1_General_CP1_CI_AI not in 
(select n.cpf collate SQL_Latin1_General_CP1_CI_AI from  OPENQUERY([DTOTVS01],'select * from dbo.VW_COLCHAO_QUEBRA') n where n.cpf collate SQL_Latin1_General_CP1_CI_AI = t.CPF collate SQL_Latin1_General_CP1_CI_AI and n.STATUS_ACORDO = 'Em Andamento')
--and m.cpf = '44590244896'
--len(TELEFONE) >= 9 
--and cast(t.VAR_1 as decimal(12,2)) >= '850,00'
--and var3 between  1 and 2000
--and cast(t.var_1 as decimal(12,2)) between '350.00 ' and '499.99'
--par.DTVENCIMENTO >= '2012-01-01 00:00:00'