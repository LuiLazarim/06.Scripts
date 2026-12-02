USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext SP_TB_GI_LANCAMENTOS_INAD_PY_2023v2

CREATE OR ALTER PROCEDURE SP_TB_GI_LANCAMENTOS_INAD_PY_2023v2 AS  
BEGIN  
    SET NOCOUNT ON;  
  
    BEGIN TRY  
        BEGIN TRAN;  
  
        TRUNCATE TABLE TB_gi_lancamentos_inad_py_2023v2;  
  
        INSERT INTO TB_gi_lancamentos_inad_py_2023v2  
        SELECT *  
        FROM VW_GI_LANCAMENTOS_INAD_PY_2023v2;  
  
        COMMIT;  
  
    END TRY  
    BEGIN CATCH  
        ROLLBACK;  
  
        SELECT   
            ERROR_MESSAGE() AS Erro,  
            ERROR_LINE() AS Linha,  
            ERROR_NUMBER() AS NumeroErro;  
    END CATCH  
END;