USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC SP_HELPTEXT VW_GI_FAM_COB_HITORICO_BOLETOS

CREATE OR ALTER VIEW VW_GI_FAM_COB_HITORICO_BOLETOS AS
SELECT * FROM OPENQUERY([DTOTVS02],'     
select      distinct idboleto,     max(ipte) as IPTE,     max(reccreatedon) DATA_CRIACAO,     max(cast(h.VALOR as decimal(12,2))) as VALOR, DATAVENCIMENTO      
from FBOLETOHISTORICO h WITH (NOLOCK)      
where         ipte is not null       and h.DATAVENCIMENTO is not null       -- and idboleto = ''186428''     
group by h.IDBOLETO,h.DATAVENCIMENTO
')