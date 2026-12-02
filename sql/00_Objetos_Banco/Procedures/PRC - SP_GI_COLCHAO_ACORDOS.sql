USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC DB_INFO_GERENCIAIS_FAM..SP_GI_COLCHAO_ACORDOS

CREATE OR ALTER PROCEDURE SP_GI_COLCHAO_ACORDOS AS
BEGIN
    SET NOCOUNT ON;
    SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED; -- Evita locks desnecessários

    -- 1. Puxar dados necessários de apoio para tabelas temporárias
    -- Isso reduz drasticamente o tráfego de rede nos joins finais
    SELECT * INTO #TempFCFO FROM OPENQUERY([DTOTVS02], 'SELECT CODCFO, CGCCFO FROM FCFO')
    SELECT * INTO #TempGUSUARIO FROM OPENQUERY([DTOTVS02], 'SELECT CODUSUARIO, NOME FROM GUSUARIO')

    -- Criar índice nas temporárias para acelerar o join final
    CREATE CLUSTERED INDEX IX_TEMP_FCFO ON #TempFCFO(CODCFO);

    SELECT DISTINCT  
        t.cpf, t.RA, t.curso, t.IDACORDO, t.CODCONTRATO, t.Dt_Acordo, t.Matricula_Usuario,  
        ISNULL(GUSUARIO.NOME, 'Não Toscana') as USUARIO_CRIACAO,     
        CASE WHEN LEFT(t.template_acordo, 14) = 'Acordo Toscana' THEN 'PRODUÇÃO TOSCANA' ELSE t.Tipo_Producao END TP_PRODUCAO,    
        t.IDPERLET, t.CODSERVICO, t.PARCELA, t.DTVENCIMENTO, t.Valor_PMT, t.Valor_Baixado,  
        t.DATABAIXA, t.DATAPAG, t.Cod_Baixa, t.TIPOPARCELA, t.DESCRICAO, t.STATUS_ACORDO,  
        CASE WHEN STATUS_ACORDO IN ('BAIXADO','Cumprido') THEN 0 ELSE ISNULL(t.Dias_Atraso, i.Dias_Atraso) END as Dias_Atraso,  
        '-' as modalidade, t.STATUSLAN, VENCLAN, dataacordo,  
        CASE WHEN DATEDIFF(DAY, flan.DATAVENCIMENTO, t.Dt_Acordo) < 0 
             THEN DATEDIFF(DAY, flan.RECCREATEDON, t.Dt_Acordo) 
             ELSE DATEDIFF(DAY, flan.DATAVENCIMENTO, t.Dt_Acordo) 
        END as Dias_Atraso_Acordo  
    FROM (  
        -- Sua lógica de subquery central mantida
        SELECT DISTINCT h.*, m.cpf, m.curso,      
               ROW_NUMBER() OVER(PARTITION BY h.ra, statuslan ORDER BY h.ra) as UNIC  
        FROM OPENQUERY([DTOTVS02], '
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
		') as h  
        LEFT JOIN TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)  
          ON m.RA collate Latin1_General_CI_AS = h.RA AND h.IDPERLET = m.IDPERLET  
    ) t         
    LEFT JOIN #TempFCFO FCFO ON FCFO.codcfo = t.CODCFO  
    LEFT JOIN #TempGUSUARIO GUSUARIO ON GUSUARIO.CODUSUARIO = t.USUARIOCRIACAO            
    INNER JOIN TB_GI_ACORDOS_PBI m WITH (NOLOCK) ON t.idacordo = m.ID_ACORDO AND t.idperlet = m.IDPERLET AND t.idlan = m.IDLAN         
    LEFT JOIN VW_GI_LANCAMENTOS_INAD_PY_2023v2 i WITH (NOLOCK) 
      ON i.CPF collate Latin1_General_CI_AS = REPLACE(REPLACE(FCFO.CGCCFO, '.', ''), '-', '')            
    LEFT JOIN OPENQUERY([DTOTVS02], 'SELECT RA, IDPERLET FROM sparcela') sparcela          
      ON sparcela.ra collate SQL_Latin1_General_CP1_CI_AI = i.RA AND sparcela.IDPERLET = i.IDPERLET          
    LEFT JOIN OPENQUERY([DTOTVS02], 'SELECT IDLAN, DATAVENCIMENTO, RECCREATEDON FROM FLAN') flan  
      ON flan.IDLAN = t.PRIM_LAN;

    DROP TABLE #TempFCFO;
    DROP TABLE #TempGUSUARIO;
END;