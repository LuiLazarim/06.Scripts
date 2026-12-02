USE DB_INFO_GERENCIAIS_FAM
GO

-- EXEC sp_helptext SP_GI_COLCHAO_QUEBRA_NOVO

CREATE OR ALTER PROCEDURE SP_GI_COLCHAO_QUEBRA_NOVO AS
BEGIN
    SET NOCOUNT ON;

    SELECT DISTINCT  
        t.cpf as CPF,  
        t.RA as RA,  
        t.curso as CURSO,  
        t.IDACORDO,  
        t.CODCONTRATO,  
        t.Dt_Acordo,  
        t.Matricula_Usuario,  
        case when GUSUARIO.NOME is not null then GUSUARIO.NOME else 'Não Toscana' END as USUARIO_CRIACAO,     
        case when substring(t.template_acordo,1,14) = 'Acordo Toscana' then 'PRODUÇÃO TOSCANA' else t.Tipo_Producao END TP_PRODUCAO,    
        t.IDPERLET,  
        t.CODSERVICO,  
        t.PARCELA,  
        t.DTVENCIMENTO,  
        t.Valor_PMT,  
        t.Valor_Baixado,  
        t.DATABAIXA,  
        t.DATAPAG,  
        t.Cod_Baixa,  
        t.TIPOPARCELA,  
        t.DESCRICAO,  
        t.STATUS_ACORDO,  
        case when STATUS_ACORDO IN ('BAIXADO','Cumprido') then 0 else isnull(t.Dias_Atraso,i.Dias_Atraso) END as Dias_Atraso,  
        '-' as modalidade,  
        t.STATUSLAN,  
        VENCLAN,  
        dataacordo,  
        case when DATEDIFF(day, CAST(flan.DATAVENCIMENTO AS DATE), cast(t.Dt_Acordo as date)) < 0 
             then DATEDIFF(day, CAST(flan.RECCREATEDON AS DATE), cast(t.Dt_Acordo as date)) 
             else DATEDIFF(day, CAST(flan.DATAVENCIMENTO AS DATE), cast(t.Dt_Acordo as date)) 
        END as Dias_Atraso_Acordo  
    FROM (  
        SELECT DISTINCT h.*, m.cpf, m.curso,      
               ROW_NUMBER() OVER(PARTITION BY h.ra, statuslan ORDER BY h.ra) as UNIC  
        FROM OPENQUERY([DTOTVS02],'  
            Select distinct      
                flan.CODIGOBARRA,  
                sparcela.ra,  
                case when DATEDIFF(day,CAST(flan.DATAVENCIMENTO AS DATE),getdate()) < 0 then    
                DATEDIFF(day,CAST(flan.RECCREATEDON AS DATE),getdate()) else DATEDIFF(day,CAST(flan.DATAVENCIMENTO AS DATE), getdate())  END  as  Dias_Atraso,  
                facordo.data as dataacordo,  
                FCFO.CGCCFO,  
                flan.idlan,  
                flan.DATAVENCIMENTO as VENCLAN,  
                FLAN.STATUSLAN          
                ,FACORDO.IDACORDO     
                ,facordo.CODCFO  
                ,SPARCELA.CODCONTRATO            
                ,FACORDO.RECCREATEDON Dt_Acordo            
                ,facordo.RECCREATEDBY as USUARIOCRIACAO            
                ,FLAN.USUARIOCRIACAO Matricula_Usuario            
                ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO            
                      FROM GUSRPERFIL  WITH (NOLOCK)            
                      WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''            
                      OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'' )            
                      AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO )            
                THEN GUSUARIO.NOME            
                ELSE            
                ''Não Toscana''            
                END AS Usuario_Criacao            
                ,CASE WHEN FLAN.USUARIOCRIACAO = (SELECT TOP 1 GUSRPERFIL.CODUSUARIO            
                      FROM GUSRPERFIL            
                      WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''            
                      OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper'' )            
                      AND GUSRPERFIL.CODUSUARIO = FLAN.USUARIOCRIACAO )            
                THEN ''Produção Toscana''            
                ELSE            
                ''produção Não Toscana''            
                END AS Tipo_Producao             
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
                      WHEN statuslan = 0 then ''Em andamento''          
                      WHEN statuslan  in(1,3,4)  THEN ''BAIXADO''  
                ELSE ''OUTROS'' END AS STATUS_ACORDO ,     
                (select top 1 f.IDLAN from FACORDOREL f WITH (NOLOCK) where f.IDACORDO = facordorel.IDACORDO and f.classificacao = 1 order by f.idlan) PRIM_LAN,  
                (select top 1 f.RECCREATEDON from FACORDOREL f WITH (NOLOCK) where f.IDACORDO = facordorel.IDACORDO and f.classificacao = 2 order by f.idlan) SEG_LAN  
            FROM FLAN WITH (NOLOCK)            
            LEFT JOIN FACORDOREL WITH (NOLOCK)            
              ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA            
              AND FLAN.IDLAN = FACORDOREL.IDLAN            
              AND FACORDOREL.CLASSIFICACAO = 2            
            LEFT JOIN SLAN WITH (NOLOCK)             
              ON SLAN.CODCOLIGADA = FLAN.CODCOLIGADA            
              AND SLAN.IDLAN = FLAN.IDLAN            
            LEFT JOIN SPARCELA WITH (NOLOCK)            
              ON SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA            
              AND SLAN.IDPARCELA = SPARCELA.IDPARCELA            
            LEFT JOIN FACORDO WITH (NOLOCK)            
              ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA            
              AND FACORDOREL.IDACORDO = FACORDO.IDACORDO            
            LEFT JOIN FTEMPLATEACORDO WITH (NOLOCK)            
              ON FACORDO.CODCOLIGADA = FTEMPLATEACORDO.CODCOLIGADA            
              AND FACORDO.IDTEMPLATEACORDO = FTEMPLATEACORDO.IDTEMPLATEACORDO            
            INNER JOIN GUSUARIO WITH (NOLOCK)            
              ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO            
            INNER JOIN FCFO WITH (NOLOCK)          
              ON FCFO.CODCFO = FLAN.CODCFO            
              AND FLAN.CODCOLCFO = FCFO.CODCOLIGADA            
            LEFT JOIN FLANBAIXA WITH (NOLOCK)             
              ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA            
              AND FLAN.IDLAN = FLANBAIXA.IDLAN            
              AND FLANBAIXA.STATUS <> 1            
            LEFT JOIN (SELECT DISTINCT CODCONTRATO, CODSERVICO, COUNT(IDPARCELA) AS QTD_PMT             
                       FROM SPARCELA WITH (NOLOCK) WHERE CODSERVICO IN (''2'',''34'') GROUP BY CODCONTRATO, CODSERVICO) QTD 
                       ON SPARCELA.CODCONTRATO = QTD.CODCONTRATO            
            LEFT JOIN (SELECT SPA.RA, SPA.CODCONTRATO,            
                        SUM(CASE WHEN FLA.STATUSLAN = 0 AND FLA.DATAVENCIMENTO >= CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END) AS ''ABERTO'',            
                        SUM(CASE WHEN FLA.STATUSLAN = 0 AND FLA.DATAVENCIMENTO < CAST(GETDATE() AS DATE) THEN 1 ELSE 0 END) AS ''QUEBRADO'',            
                        SUM(CASE WHEN FLA.STATUSLAN in(1,3,4) THEN 1 ELSE 0 END) AS ''BAIXADO'',            
                        SUM(CASE WHEN FLA.STATUSLAN = 2 THEN 1 ELSE 0 END) AS ''CANCELADO'' ,  
                        SPA.IDPERLET  
                       FROM SPARCELA SPA WITH (NOLOCK)            
                       LEFT JOIN SLAN SLA ON SPA.CODCOLIGADA = SLA.CODCOLIGADA AND SPA.IDPARCELA = SLA.IDPARCELA            
                       LEFT JOIN FLAN FLA ON SPA.CODCOLIGADA = FLA.CODCOLIGADA AND SLA.IDLAN = FLA.IDLAN            
                       GROUP BY SPA.RA, SPA.CODCONTRATO, SPA.IDPERLET) ACR 
                       ON SPARCELA.CODCONTRATO = ACR.CODCONTRATO AND SPARCELA.RA = ACR.RA AND SPARCELA.IDPERLET = ACR.IDPERLET            
            WHERE CAST(FLAN.DaTaVENCIMENTO AS DATE) >= ''2021-01-01''             
            ORDER BY 12 DESC          
            OFFSET 12 ROWS         
        ' ) as h  
        LEFT JOIN TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)  
          ON m.RA collate Latin1_General_CI_AS = h.RA AND h.IDPERLET = m.IDPERLET  
        ORDER BY h.ra, h.STATUS_ACORDO OFFSET 0 ROWS         
    ) t         
    LEFT JOIN OPENQUERY([DTOTVS02],'SELECT * FROM FCFO WITH (NOLOCK)') FCFO  
      ON fcfo.codcfo = t.CODCFO  
    LEFT JOIN OPENQUERY([DTOTVS02],'SELECT * FROM GUSUARIO WITH (NOLOCK)') GUSUARIO          
      ON GUSUARIO.CODUSUARIO = t.USUARIOCRIACAO            
    INNER JOIN TB_GI_ACORDOS_PBI m WITH (NOLOCK)          
      ON t.idacordo = m.ID_ACORDO AND t.idperlet = m.IDPERLET AND t.idlan = m.IDLAN         
    LEFT JOIN VW_GI_LANCAMENTOS_INAD_PY_2023v2 i WITH (NOLOCK)        
      ON i.CPF collate Latin1_General_CI_AS = replace(replace(FCFO.CGCCFO,'.',''),'-','')            
    LEFT JOIN OPENQUERY([DTOTVS02],'SELECT * FROM sparcela WITH (NOLOCK) ') sparcela          
      ON sparcela.ra collate SQL_Latin1_General_CP1_CI_AI = i.RA AND sparcela.IDPERLET = i.IDPERLET          
    LEFT JOIN OPENQUERY([DTOTVS02],'SELECT DISTINCT IDLAN,DATAVENCIMENTO,RECCREATEDON,STATUSLAN FROM FLAN WITH (NOLOCK)') flan  
      ON flan.IDLAN = t.PRIM_LAN;
END;
GO