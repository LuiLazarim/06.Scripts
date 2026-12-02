USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext SP_GI_ATUALIZA_BI_MATRICULAS

CREATE OR ALTER PROCEDURE SP_GI_ATUALIZA_BI_MATRICULAS AS
BEGIN            
	truncate table TB_BI_MATRICULAS                  
	insert into TB_BI_MATRICULAS                  
	select distinct                 
		RA,                
		CODPESSOA,                
		CPF,                
		NOME,                
		IDPERLET,                
		CODPERLET,                
		CODFILIAL,                
		CODSTATUS,                
		STATUS,                
		IDHABILITACAOFILIAL,                
		PERIODO,                
		CODTIPOMAT,                
		TIPOMATRICULA,                
		CODCURSO,                
		CURSO,                
		TURNO,                
		FORMAINGRESSO,                
		CODCAMPUS,                
		POLO,                
		DTMATRICULA,                
		CODTIPOCURSO,                
		TIPO_CURSO,                
		MODALIDADE_CURSO,                
		PERIODO_MAX,                
		CODBOLSA,                
		BOLSAATIVA,                
		GETDATE() AS DATA_ATUALIZACAO,              
		IDBOLSAALUNO             
	from VW_BI_MATRICULAS                
	where DTMATRICULA >= '2002-01-01 00:00:00'            
	--and  CPF not in ('09036579619')             
	--and STATUS not  in ('Matriculado','Matrículado','Concnluido','Concnluído','Transf. de Curso','Transf. de MATRIZ','Transf. de MATRÍZ') 
END