USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC sp_helptext PRC_GI_FAM_MATRICULAS

CREATE OR ALTER PROCEDURE PRC_GI_FAM_MATRICULAS AS
BEGIN          
          
	Declare @ID  INT        
	Declare @linhas BIGINT        
	Declare @Observacoes VARCHAR(255)        
        
          
	SELECT DISTINCT *, GETDATE() AS DT_ATUALIZACAO          
	INTO #TMP_FAM_MATRICULAS          
	FROM DBPSFAM.rm.VW_ADM_DASHBOARDCAPTACAO_2          
          
	TRUNCATE TABLE TB_GI_FAM_MATRICULAS          
  
         
	INSERT INTO TB_GI_FAM_MATRICULAS          
	SELECT DISTINCT * FROM #TMP_FAM_MATRICULAS            
        
END 
