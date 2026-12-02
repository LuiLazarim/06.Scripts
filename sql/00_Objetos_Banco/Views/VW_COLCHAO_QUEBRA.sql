SELECT * FROM OPENQUERY([DTOTVS02], '
--EXEC SP_HELPTEXT "VW_COLCHAO_QUEBRA" 
--WITH RESULT SETS ((LinhaTexto NVARCHAR(MAX)))

	      
CREATE OR ALTER VIEW VW_COLCHAO_QUEBRA AS      
Select distinct         
flan.CODIGOBARRA,      
 m.CPF,      
(select top 1  f.IDLAN from  FACORDOREL f WITH (NOLOCK) where f.IDACORDO = facordorel.IDACORDO and f.classificacao = 1 order by f.idlan) PRIM_LAN,      
(select top 1  f.RECCREATEDON from  FACORDOREL f WITH (NOLOCK)  where f.IDACORDO = facordorel.IDACORDO and f.classificacao = 2 order by f.idlan) SEG_LAN,      
FLAN.STATUSLAN,      
 m.curso,      
     m.RA                  
     ,FACORDO.IDACORDO         
  ,facordo.CODCFO      
     ,SPARCELA.CODCONTRATO                
     ,FACORDO.RECCREATEDON Dt_Acordo                
   ,facordo.RECCREATEDBY as USUARIOCRIACAO                
     ,FLAN.USUARIOCRIACAO Matricula_Usuario                
     ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO                
              FROM GUSRPERFIL WITH (NOLOCK)                
              WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''                
              OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'' )                
              AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO )                
        THEN GUSUARIO.NOME                
      ELSE                
       ''ão Toscana''                
      END          AS Usuario_Criacao                
     ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO                
              FROM GUSRPERFIL  WITH (NOLOCK)               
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
     ELSE ''OUTROS'' END AS STATUS_ACORDO,      
    m.TIPO_CURSO as modalidade        
    From FLAN   WITH (NOLOCK)              
    left JOIN FACORDOREL  WITH (NOLOCK)               
      ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA                
      AND FLAN.IDLAN = FACORDOREL.IDLAN                
      AND FACORDOREL.CLASSIFICACAO = 2                
    LEFT JOIN SLAN WITH (NOLOCK)                
     on SLAN.CODCOLIGADA = FLAN.CODCOLIGADA                
     and SLAN.IDLAN = FLAN.IDLAN                
    Left JOIN SPARCELA WITH (NOLOCK)                
     On SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA                
     and SLAN.IDPARCELA = SPARCELA.IDPARCELA                
    left JOIN FACORDO WITH (NOLOCK)                
      ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA                
      AND FACORDOREL.IDACORDO = FACORDO.IDACORDO                
    left JOIN FTEMPLATEACORDO WITH (NOLOCK)               
     ON FACORDO.CODCOLIGADA = FTEMPLATEACORDO.CODCOLIGADA                
     AND FACORDO.IDTEMPLATEACORDO = FTEMPLATEACORDO.IDTEMPLATEACORDO                
    INNER JOIN GUSUARIO WITH (NOLOCK)                 
     ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO                
    INNER JOIN FCFO  WITH (NOLOCK)                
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
          FROM SPARCELA SPA                
          LEFT JOIN SLAN SLA ON SPA.CODCOLIGADA = SLA.CODCOLIGADA AND SPA.IDPARCELA = SLA.IDPARCELA                
          LEFT JOIN FLAN FLA ON SPA.CODCOLIGADA = FLA.CODCOLIGADA AND SLA.IDLAN = FLA.IDLAN                
          GROUP BY SPA.RA, SPA.CODCONTRATO) ACR ON SPARCELA.CODCONTRATO = ACR.CODCONTRATO AND SPARCELA.RA = ACR.RA                
    left join VW_TB_BI_MATRICULAS m      
 on m.RA = sparcela.RA and sparcela.IDPERLET = m.IDPERLET      
    where CAST(FLAN.DaTaVENCIMENTO AS DATE)  >= ''2021-01-01''              
    --AND FLAN.DATABAIXA IS NULL         
      
    ORDER BY 12 desc              
    OFFSET 12 ROWS 
')