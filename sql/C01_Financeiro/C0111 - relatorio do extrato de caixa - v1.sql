USE DB_INFO_GERENCIAIS_FAM;
GO

BEGIN
select DISTINCT * from DB_INFO_GERENCIAIS_FAM..VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where b.[Data de Compensação] BETWEEN '20260101' AND '20261231'  
END;

BEGIN
select  DISTINCT * from VW_TB_GI_EXTRATO_CAIXA_PBI b WITH (NOLOCK)
where
-- b.[Data de Compensação] BETWEEN '20220101' AND '20221231'   
b.[Data de Compensação] is  null
order by [Data de Compensação]
END;