USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext SP_GI_TB_GI_HISTORICO_BAIXAS_2025_v2

CREATE OR ALTER PROCEDURE SP_GI_TB_GI_HISTORICO_BAIXAS_2025_v2 AS
BEGIN
	DROP TABLE TB_GI_HISTORICO_BAIXAS_2025_v2      
     
	SELECT * into TB_GI_HISTORICO_BAIXAS_2025_v2 FROM (      
	SELECT DISTINCT            
	T.ra,            
	CURSO,            
	ID_ACORDO,            
	TEMPLATE_ACORDO,            
	SIT_ACORDO,            
	STATUS_ACORDO,            
	DATA_ACORDO,            
	MES_CRIACAO,            
	NOME,            
	USUARIOCRIACAO2,            
	USUARIO_CRIACAO,            
	TP_PRODUCAO,            
	IDFAT,            
	DATA_BAIXA,            
	[DATA COMPENSA],            
	MES_BAIXA,            
	VALOR_BAIXADO,            
	VALOR_ORIGINAL,            
	--ORDEM,            
	MES_ATUAL,            
	TP_BAIXA,            
	IDLAN,            
	DATAVENCIMENTO,            
	LOGIN_USUARIO,            
	PARCELA,            
	Modalidade,            
	CPF,            
	Dias_Atraso,            
	[CONSIDERAR EXCECAO],            
	case             
	when t.template_acordo like '%Aluno Ativo%' then 'ATIVO'            
	when t.template_acordo like '%Aluno Inativo%' then 'INATIVO'            
	when t.template_acordo like '%Acordo Online - Parcelamento em até%' and  t.IDPERLET is null then 'INATIVO'             
	when t.template_acordo like '%Acordo Online - Parcelamento em até%' and t.DATA_ACORDO > w.DTMATRICULA then 'ATIVO' else 'INATIVO' END            
	 as  ATIVIDADE,            
	FORMADEPAGAMENTO,            
	t.IDPERLET,            
	  t.DTINICIO,            
	 case when t.DTFIM > DATA_INVALIDACAO_PERIODO then  t.DTFIM else isnull(DATA_INVALIDACAO_PERIODO, t.DTFIM) END DTFIM,            
	 DATA_INVALIDACAO_PERIODO,            
	  w.DTMATRICULA DT_ALT_PERIODO,            
	 t.IDHABILITACAOFILIAL,            
	 w.IDHABILITACAOFILIAL as IDHABILITACAOFILIAL1    ,      
	 ROW_NUMBER() over(partition by t.id_acordo,t.IDLAN,t.TP_BAIXA,VALOR_BAIXADO order by t.IDLAN) ORDEM      
           
	FROM (            
            
	SELECT DISTINCT            
	  isnull(T.RA,m.RA) as ra,                
	  FORMADEPAGAMENTO,            
	  m.CURSO,              
	  m.IDHABILITACAOFILIAL,            
	  m.TIPO_CURSO,            
	  T.ID_ACORDO,                                
	  T.TEMPLATE_ACORDO,                                
	  T.SIT_ACORDO,                                
	  T.STATUS_ACORDO,                                
	  cast(t.DATA_ACORDO as datetime) DATA_ACORDO,                               
	  T.MES_CRIACAO,                
	  GUSUARIO.NOME,            
	  T.USUARIOCRIACAO2,                            
	  CASE              
	  WHEN  GUSUARIO.NOME is not null and t.TEMPLATE_ACORDO like '%Acordo Toscana%'             
	  THEN GUSUARIO.NOME            
	  else 'Não Toscana'             
	  END as USUARIO_CRIACAO,                      
	 --GUSRPERFIL.CODPERFIL,                              
	  CASE             
	  WHEN TEMPLATE_ACORDO like '%Acordo Toscana%'             
	  THEN 'PRODUÇÃO TOSCANA' ELSE  TP_PRODUCAO             
	  END  as  TP_PRODUCAO,                            
	  CASE             
	  WHEN T.IDFAT is null and t.FORMADEPAGAMENTO ='CIELO CREDITO - TEF'             
	  THEN 99999             
	  ELSE t.IDFAT             
	  END as IDFAT ,                                
	  cast(T.DATA_BAIXA as datetime) DATA_BAIXA,                     
	  T.[DATA COMPENSA],                              
	  T.MES_BAIXA,                                
	  T.VALOR_BAIXADO,                                
	  T.VALOR_ORIGINAL,                                
	  T.MES_ATUAL,                                
	  T.TP_BAIXA,                                
	  T.IDLAN,                                
	  cast(t.DATAVENCIMENTO as datetime) DATAVENCIMENTO,                                  
	  T.LOGIN_USUARIO ,                               
	  '-' as PARCELA,--t.PARCELA,                              
	  m.TIPO_CURSO as Modalidade,                              
	  m.CPF    ,                            
	  DATEDIFF(day, CAST(flan.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) Dias_Atraso,                             
		 CASE             
	  WHEN  GUSUARIO.NOME is not null             
	  THEN isnull(GUSUARIO.NOME,T.USUARIOCRIACAO2)          
	  else 'Não Toscana'            
	  END as 'CONSIDERAR EXCECAO',            
            
	 CASE             
	  when t.template_acordo like '%Acordo Toscana - Aluno Inativo%' then 'INATIVO'          
	  when t.template_acordo like '%Acordo Toscana - Aluno Ativo%' then 'ATIVO'            
	  when t.template_acordo like '%Acordo Online%' then template_acordo            
	  ELSE 'INATIVO'             
	 END ATIVIDADE,               
	 y. IDPERLET,            
	 t.DTINICIO  as DTINICIO,            
	 t.DTFIM   as DTFIM,            
	 DATA_INVALIDACAO_PERIODO            
                             
	FROM            
            
	(              
            
	SELECT DISTINCT            
	ID_ACORDO,            
	IDPERLET,            
	FORMADEPAGAMENTO,            
	CODCFO,            
	RA,            
	CODUSUARIO,            
	USUARIOCRIACAO2,            
	USUARIO_CRIACAO_ATUAL,            
	TEMPLATE_ACORDO,            
	Dias_Atraso,            
	SIT_ACORDO,            
	STATUS_ACORDO,            
	DATA_ACORDO,            
	MES_CRIACAO,            
	USUARIO_CRIACAO,            
	TP_PRODUCAO,            
	IDFAT,            
	DATA_BAIXA,            
	[DATA COMPENSA],            
	MES_BAIXA,            
	sum(VALOR_BAIXADO) VALOR_BAIXADO,            
	sum(VALOR_ORIGINAL) VALOR_ORIGINAL,            
	MES_ATUAL,            
	TP_BAIXA,            
	IDLAN,            
	DATAVENCIMENTO,            
	LOGIN_USUARIO,            
	DTINICIO,            
	DTFIM,            
	DATA_INVALIDACAO_PERIODO            
            
            
	FROM (            
            
	select DISTINCT            
	 ID_ACORDO            
	,IDPERLET            
	,FORMADEPAGAMENTO            
	,CODCFO            
	,primeira.RA                     
	,primeira.CODUSUARIO                              
	,USUARIOCRIACAO2                            
	,USUARIO_CRIACAO_ATUAL                              
	, TEMPLATE_ACORDO                                          
	,datediff(day,DATA_ACORDO,DATA_BAIXA) as Dias_Atraso                                               
	,SIT_ACORDO                                          
	,STATUS_ACORDO                                          
	,DATA_ACORDO                                          
	,MES_CRIACAO                                          
	,USUARIO_CRIACAO                                          
	,TP_PRODUCAO                                          
	,IDFAT                                          
	,DATA_BAIXA                    
	,[DATA COMPENSA]                           
	,MES_BAIXA                                          
	,VALOR_BAIXADO                                          
	,VALOR_ORIGINAL                                          
	,MES_ATUAL                                          
	,TP_BAIXA                                          
	,primeira.IDLAN                                          
	,primeira.DATAVENCIMENTO                                          
	, LOGIN_USUARIO                  
	 ,DTINICIO  as DTINICIO            
	,DTFIM    as DTFIM            
	  ,DATA_INVALIDACAO_PERIODO            
	  ,IDTRANSACAO            
            
	FROM OPENQUERY([DTOTVS02],'            
	SELECT DISTINCT             
	 FACORDO.IDACORDO      AS ID_ACORDO                
	,spletivo.IDPERLET            
	,spletivo.DTINICIO            
	,spletivo.DTFIM            
	,let.RECMODIFIEDON     as DATA_INVALIDACAO_PERIODO            
	,tf.DESCFORMAPAGTO                      AS FORMADEPAGAMENTO            
	,FACORDO.CODCFO            
	,FLAN.CODCOLIGADA            
	,SPARCELA.RA                          
	,GUSUARIO.CODUSUARIO                              
	,facordo.RECCREATEDBY     AS USUARIOCRIACAO2                            
	,GUSUARIO.NOME as USUARIO_CRIACAO_ATUAL                              
	, FTEMPLATEACORDO.DESCRICAO AS TEMPLATE_ACORDO                                          
	-- ,DATEDIFF(day, CAST(FLAN.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) AS DIAS_ATRASO                                                  
	,CASE FACORDO.STATUSEFETIVADO                                          
	   WHEN 0 THEN ''Em Aberto''                                          
	   WHEN 1 THEN ''Reprovado''                         
	   WHEN 3 THEN ''Não Efetivado''                                          
	   WHEN 4 THEN ''Efetivado''                                          
	 END         AS SIT_ACORDO                                          
	  ,CASE FACORDO.STATUS                                          
	   WHEN 0 THEN ''Acordo Vigente''                                          
	   WHEN 1 THEN ''Cancelado''                                         
	  END         AS STATUS_ACORDO                                          
	  ,FACORDO.RECCREATEDON     AS DATA_ACORDO                                          
	  ,FORMAT(FACORDO.RECCREATEDON,''yyyyMM'')  AS MES_CRIACAO                                          
	  ,CASE             
	 WHEN FLAN.USUARIOCRIACAO = ( SELECT TOP 1 GUSRPERFIL.CODUSUARIO                                          
			 FROM GUSRPERFIL                                        
			 WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''                                        
		 OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper''                                    
		 OR GUSRPERFIL.CODPERFIL = ''1144 - Monitori'')                                      
		 AND GUSRPERFIL.CODUSUARIO = flan.USUARIOCRIACAO )                   
	   THEN GUSUARIO.NOME                                          
	   ELSE ''Não Toscana''                                          
	 END            AS USUARIO_CRIACAO                                          
	  ,CASE WHEN FLAN.USUARIOCRIACAO = ( SELECT TOP 1 GUSRPERFIL.CODUSUARIO                                          
			   FROM GUSRPERFIL   WITH (NOLOCK)                                       
			   WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''                                        
		   OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper''                                    
		   OR GUSRPERFIL.CODPERFIL = ''1144 - Monitori'')                                      
		   AND GUSRPERFIL.CODUSUARIO = flan.USUARIOCRIACAO   )                
			THEN ''PRODUÇÃO TOSCANA''                                          
	  ELSE ''PRODUÇÃO NÃO TOSCANA''                                          
	  END            AS TP_PRODUCAO                 
	 , CASE WHEN  FLAN.IDFAT  is null and tf.DESCFORMAPAGTO =''CIELO CREDITO - TEF''             
	  THEN 9999             
	  ELSE flan.IDFAT            
	  END as IDFAT                                        
	  ,FLANBAIXA.DATABAIXA         AS DATA_BAIXA                    
	  ,FLAN.DATAPAG       AS ''DATA COMPENSA''                           
	  ,FORMAT(FLANBAIXA.DATABAIXA,''yyyyMM'')    AS MES_BAIXA                                          
	  ,case when CAST(FLANBAIXA.VALORBAIXA AS FLOAT)  <= ''0.00'' then VALORNOTACREDITOADIANTAMENTO else CAST(FLANBAIXA.VALORBAIXA AS FLOAT) END   AS VALOR_BAIXADO                                          
	  ,CAST(FLANBAIXA.VALORBAIXA AS FLOAT)    AS VALOR_ORIGINAL                                          
	  ,DATEPART(YEAR, GETDATE())*100 + DATEPART(MONTH, GETDATE()) AS MES_ATUAL                                          
	  ,''Baixado''                          AS TP_BAIXA                                          
	  ,FLAN.IDLAN                                          
	  ,FLAN.DATAVENCIMENTO                                          
	  ,FACORDO.RECCREATEDBY                 AS LOGIN_USUARIO                              
	   ,FLANBAIXA.IDBAIXA    AS IDTRANSACAO            
	 FROM FLAN WITH (NOLOCK)            
	 INNER JOIN FACORDOREL    WITH (NOLOCK)                                      
	 ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA                                          
	 AND FLAN.IDLAN = FACORDOREL.IDLAN                                          
	 AND FACORDOREL.CLASSIFICACAO = 2                                          
	 INNER JOIN FACORDO  WITH (NOLOCK)                                        
	 ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA                                          
	 AND FACORDOREL.IDACORDO = FACORDO.IDACORDO                                           
	 INNER JOIN FTEMPLATEACORDO    WITH (NOLOCK)                                       
	 ON FTEMPLATEACORDO.IDTEMPLATEACORDO = FACORDO.IDTEMPLATEACORDO                                          
	 INNER JOIN GUSUARIO        WITH (NOLOCK)                                  
	 ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO                                          
	 INNER JOIN FCFO   WITH (NOLOCK)                                       
	 ON FCFO.CODCFO = FLAN.CODCFO                                          
	 AND FLAN.CODCOLCFO = FCFO.CODCOLIGADA                                          
                                          
	 INNER JOIN FLANBAIXA WITH (NOLOCK) ON             
	 FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA                                          
	 AND FLAN.IDLAN = FLANBAIXA.IDLAN                               
	 AND FLANBAIXA.STATUS <> 1                                          
                          
            
                           
	  LEFT JOIN SLAN WITH (NOLOCK)                                
	  ON slan.IDLAN = flan.IDLAN                                      
	  LEFT JOIN SPARCELA WITH (NOLOCK)                                   
	  ON SPARCELA.IDPARCELA = slan.IDPARCELA                                
	  LEFT JOIN SALUNO WITH (NOLOCK)                          
	  ON saluno.CODCFO = facordo.CODCFO   and sparcela.RA = saluno.RA                          
	  LEFT JOIN spletivo WITH (NOLOCK)                          
	  ON spletivo.IDPERLET = sparcela.IDPERLET              
	  LEFT JOIN TFFORMAPAGTO tf                                    
	  ON tf.IDFORMAPAGTO = FLANBAIXA.IDFORMAPAGTO                                    
	  AND FLANBAIXA.CODCOLIGADA = tf.CODCOLIGADA            
	  LEFT JOIN ZMDSPLETIVOINA let            
	on let.IDPERLET = SPLETIVO.IDPERLET and let.CODCOLIGADA = SPLETIVO.CODCOLIGADA            
                         
	  WHERE FLAN.DATABAIXA IS NOT NULL                                          
			AND  FORMAT(flan.databaixa,''yyyyMM'') >= ''202012''                 
	  AND FLANBAIXA.CODEVENTOBAIXA = 39 ') primeira                
             
             
            
	  where cast(primeira.IDLAN as varchar)+ cast(IDTRANSACAO  as varchar) NOT IN ( SELECT distinct cast(primeira.IDLAN as varchar)+ cast(IDBAIXA  as varchar) from FAT_CONTROLE_2025 LAN_CONTROLE WITH (NOLOCK)                      
		   WHERE LAN_CONTROLE.CODCOLIGADA = primeira.CODCOLIGADA                                          
		   AND LAN_CONTROLE.IDLAN = primeira.IDLAN )             
	 --   AND primeira.id_acordo = '235565'            
		) h            
            
		group by            
		 ID_ACORDO            
	,IDPERLET            
	,FORMADEPAGAMENTO            
	,CODCFO            
	,RA                     
	,CODUSUARIO                              
	,USUARIOCRIACAO2                            
	,USUARIO_CRIACAO_ATUAL                              
	, TEMPLATE_ACORDO                                          
	,Dias_Atraso                                              
	,SIT_ACORDO                                          
	,STATUS_ACORDO                   
	,DATA_ACORDO                                        
	,MES_CRIACAO                                          
	,USUARIO_CRIACAO                                          
	,TP_PRODUCAO                                          
	,IDFAT                                          
	,DATA_BAIXA                    
	,[DATA COMPENSA]                           
	,MES_BAIXA                                                                     
	,MES_ATUAL                                          
	,TP_BAIXA                                          
	,IDLAN                                          
	,DATAVENCIMENTO                                          
	, LOGIN_USUARIO                  
	 ,DTINICIO            
	,DTFIM                
	  ,DATA_INVALIDACAO_PERIODO            
            
            
            
	UNION             
            
	 SELECT DISTINCT            
	 TESTE.ID_ACORDO              
	,IDPERLET            
	,TESTE.FORMADEPAGAMENTO            
	,TESTE.CODCFO            
	,TESTE.RA              
	,TESTE.CODUSUARIO             
	,TESTE.NOME                              
	,TESTE.USUARIOCRIACAO2                                             
	,TESTE.TEMPLATE_ACORDO                                          
	,datediff(day,DATA_ACORDO,CASE WHEN TB_GI_TAB_FATURA_255.DATAEMISSAO IS NULL AND TP_BAIXA = 'FATURADO' THEN teste.[DATA COMPENSA] ELSE TB_GI_TAB_FATURA_255.DATAEMISSAO END ) as Dias_Atraso                                       
	,TESTE.SIT_ACORDO                                          
	,TESTE.STATUS_ACORDO                                          
	,TESTE.DATA_ACORDO                                          
	,TESTE.MES_CRIACAO                                          
	,TESTE.USUARIO_CRIACAO                                          
	,TESTE.TP_PRODUCAO                                          
	,TB_GI_TAB_FATURA_255.IDFAT                                          
	,CASE             
	 WHEN TB_GI_TAB_FATURA_255.DATAEMISSAO IS NULL AND TP_BAIXA = 'FATURADO'             
	 THEN teste.[DATA COMPENSA]             
	 ELSE TB_GI_TAB_FATURA_255.DATAEMISSAO             
	END                  AS DATA_BAIXA                 
	  ,TESTE.[DATA COMPENSA]                            
	  ,FORMAT(TB_GI_TAB_FATURA_255.DATAEMISSAO,'yyyyMM')           AS MES_BAIXA                                          
	  ,TB_GI_TAB_FATURA_255.[Valor Original]         AS VALOR_BAIXADO                                          
	  ,TB_GI_TAB_FATURA_255.[Valor Original]              AS VALOR_ORIGINAL                                          
	  ,DATEPART(YEAR, GETDATE())*100 + DATEPART(MONTH, GETDATE())  AS MES_ATUAL                                          
	  ,teste.TP_BAIXA                                          
	  ,teste.IDLAN                                 
	  ,teste.DATAVENCIMENTO                                          
	  ,teste.USUARIOCRIACAO               
	  ,teste.DTINICIO            
	  ,teste.DTFIM            
	  ,DATA_INVALIDACAO_PERIODO            
             
             
	 from OPENQUERY([DTOTVS02],'            
                                        
	SELECT DISTINCT FACORDO.IDACORDO  AS ID_ACORDO             
	,spletivo.IDPERLET             
	,spletivo.DTINICIO            
	,spletivo.DTFIM            
	,let.RECMODIFIEDON     as DATA_INVALIDACAO_PERIODO          
	,tf.DESCFORMAPAGTO                      AS FORMADEPAGAMENTO             
	,FACORDO.CODCFO            
	,FLAN.CODCOLIGADA            
	, case when  FLAN.IDFAT  is null and tf.DESCFORMAPAGTO =''CIELO CREDITO - TEF'' then 9999 else flan.IDFAT END as IDFAT                                        
	,FLAN.NFOUDUP            
	,SPARCELA.RA                          
	,GUSUARIO.NOME                              
	,facordo.RECCREATEDBY as USUARIOCRIACAO2                             
	,GUSUARIO.CODUSUARIO                              
	,FTEMPLATEACORDO.DESCRICAO AS TEMPLATE_ACORDO                                          
	 --,DATEDIFF(day, CAST(FLAN.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) AS DIAS_ATRASO                                        
             
	 ,CASE FACORDO.STATUSEFETIVADO                                          
		WHEN 0 THEN ''Em Aberto''                                          
		WHEN 1 THEN ''Reprovado''                                          
		WHEN 3 THEN ''Não Efetivado''                                          
		WHEN 4 THEN ''Efetivado''                                          
	  END          AS SIT_ACORDO                                          
              
	  ,CASE FACORDO.STATUS                                          
		WHEN 0 THEN ''Acordo Vigente''                                          
		WHEN 1 THEN ''Cancelado''                                          
	  END          AS STATUS_ACORDO              
              
	  ,FACORDO.RECCREATEDON      AS DATA_ACORDO                                          
	  ,FORMAT(FACORDO.RECCREATEDON,''yyyyMM'')  AS MES_CRIACAO                                          
	  ,CASE            
	 WHEN FLAN.USUARIOCRIACAO = ( SELECT TOP 1 GUSRPERFIL.CODUSUARIO                                       
		 FROM GUSRPERFIL WITH (NOLOCK)                                         
			   WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''                                        
			   OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper''                                    
					 OR GUSRPERFIL.CODPERFIL = ''1144 - Monitori'')                                      
			   AND GUSRPERFIL.CODUSUARIO = flan.USUARIOCRIACAO   )                                          
	   THEN GUSUARIO.NOME                                          
	   ELSE ''Não Toscana''                                          
	  END          AS USUARIO_CRIACAO                                          
	  ,CASE            
	 WHEN FLAN.USUARIOCRIACAO = ( SELECT TOP 1 GUSRPERFIL.CODUSUARIO                                          
	  FROM GUSRPERFIL    WITH (NOLOCK)                                      
			 WHERE ( GUSRPERFIL.CODPERFIL = ''1040 - PFOperII''                                        
			 OR GUSRPERFIL.CODPERFIL = ''1040 - PFSuper''                                    
			 OR GUSRPERFIL.CODPERFIL = ''1144 - Monitori'')                                      
			 AND GUSRPERFIL.CODUSUARIO = flan.USUARIOCRIACAO   )                   
	 THEN ''PRODUÇÃO TOSCANA''                                          
	 ELSE ''PRODUÇÃO NÃO TOSCANA''            
	 END           AS TP_PRODUCAO                                          
	  ,FLAN.DATAPAG         AS ''DATA COMPENSA''                                                        
	  ,DATEPART(YEAR, GETDATE())*100 + DATEPART(MONTH, GETDATE()) AS MES_ATUAL                                          
	  ,''Faturado''                  AS TP_BAIXA                                          
	  ,FLAN.IDLAN                                 
	  ,FLAN.DATAVENCIMENTO                                          
	  ,FACORDO.RECCREATEDBY       AS USUARIOCRIACAO                
              
	FROM FACORDOREL WITH (NOLOCK)            
	INNER JOIN FLAN  WITH (NOLOCK)                                       
	ON FLAN.CODCOLIGADA = FACORDOREL.CODCOLIGADA                                          
	AND FLAN.IDLAN = FACORDOREL.IDLAN                                          
	AND FACORDOREL.CLASSIFICACAO = 2                                          
	INNER JOIN FACORDO WITH (NOLOCK)                                       
	ON FACORDOREL.CODCOLIGADA = FACORDO.CODCOLIGADA                                          
	AND FACORDOREL.IDACORDO = FACORDO.IDACORDO                                           
	INNER JOIN FTEMPLATEACORDO WITH (NOLOCK)                                       
	ON FTEMPLATEACORDO.IDTEMPLATEACORDO = FACORDO.IDTEMPLATEACORDO                                          
	INNER JOIN GUSUARIO                                          
	ON FACORDO.RECCREATEDBY = GUSUARIO.CODUSUARIO                            
            
	LEFT JOIN SLAN WITH (NOLOCK)                                 
	ON SLAN.IDLAN = FLAN.IDLAN                                      
	LEFT JOIN SPARCELA WITH (NOLOCK)                                  
	ON SPARCELA.IDPARCELA = slan.IDPARCELA                                
	LEFT JOIN SALUNO WITH (NOLOCK)                
	ON saluno.CODCFO = facordo.CODCFO   and sparcela.RA = saluno.RA                          
	LEFT JOIN SPLETIVO WITH (NOLOCK)                          
	ON SPLETIVO.IDPERLET = SPARCELA.IDPERLET             
	LEFT JOIN FLANBAIXA            
	ON FLANBAIXA.CODCOLIGADA = FLAN.CODCOLIGADA            
	and flanbaixa.idlan = flan.idlan            
	LEFT JOIN TFFORMAPAGTO tf                                    
	ON tf.IDFORMAPAGTO = FLANBAIXA.IDFORMAPAGTO                                    
	AND FLANBAIXA.CODCOLIGADA = tf.CODCOLIGADA             
	LEFT JOIN ZMDSPLETIVOINA let            
	on let.IDPERLET = SPLETIVO.IDPERLET and let.CODCOLIGADA = SPLETIVO.CODCOLIGADA            
              
            
	')TESTE            
            
	INNER JOIN  TB_GI_TAB_FATURA_255 WITH (NOLOCK)                                         
	ON teste.CODCOLIGADA = TB_GI_TAB_FATURA_255.CODCOLIGADA                         
	AND teste.idlan = TB_GI_TAB_FATURA_255.idlan            
	WHERE                                           
	--FLAN.STATUSLAN = 4 AND                                           
	NFOUDUP in(1,0)                                          
	AND isnull(TB_GI_TAB_FATURA_255.DATAEMISSAO,[DATA COMPENSA]) IS NOT NULL              
            
	 --FORMAT(teste.databaixa,'yyyyMM') >= '202412'            
            
	 ) t             
	LEFT JOIN   OPENQUERY([DTOTVS02],'select CODCFO,CGCCFO,NOME from FCFO WITH (NOLOCK)') as FCFO            
	ON FCFO.CODCFO  = T.CODCFO              
            
	LEFT JOIN  OPENQUERY([DTOTVS02],'select CODUSUARIO,NOME,STATUS from GUSUARIO WITH (NOLOCK) ') as GUSUARIO                       
	ON GUSUARIO.CODUSUARIO = t.LOGIN_USUARIO                           
             
              
	LEFT JOIN  TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)                       
	on  m.CODCFO collate Latin1_General_CI_AS = FCFO.CODCFO  and m.IDPERLET = t.IDPERLET                           
            
            
            
	left join (            
	select  DISTINCT             
	h.ra,            
	m.TIPO_CURSO,            
	m.CURSO,            
	--m.MODALIDADE_CURSO,            
	h.idacordo,             
	h.DATA,            
	h.CODTIPOCURSO,            
	m.IDPERLET,            
	case             
	when spl.CODPERLET like 'E' then 'Educação a Distância'             
	when spl.CODPERLET like 'E' then 'Semidigital EAD'             
	when spl.CODPERLET like 'P' then 'Pós Graduação EAD/SEMI'             
	Else 'Ensino Superior' END as TIPO_CURSO_VALID            
            
	from openquery([DTOTVS02],'SELECT IDACORDO,DATA,saluno.* FROM FACORDO             
	inner join  saluno            
	on saluno.codcfo = facordo.codcfo            
            
	 ') h            
	inner join  TB_BI_MATRICULAS_FAM_GI m            
	on m.RA collate Latin1_General_CI_AS  = h.ra             
	--and m.CODTIPOCURSO = h.CODTIPOCURSO            
	--and m.TIPOMATRICULA in ('matricula','Matrícula')            
	inner join openquery([DTOTVS02],'SELECT * FROM SPLETIVO WITH (NOLOCK)') spl            
	on h.data between spl.DTINICIO and spl.DTFIM and spl.idperlet <> 172            
	and h.DATA >= spl.dtinicio            
	and spl.IDPERLET = m.idperlet            
            
		) y            
            
		on y.ra = t.ra and y.idacordo = t.ID_ACORDO and m.CURSO = y.curso            
             
	LEFT JOIN  OPENQUERY([DTOTVS02],'select CODCOLIGADA,IDLAN,IDPARCELA from SLAN WITH (NOLOCK)') as SLAN            
	on slan.IDLAN = t.IDLAN            
             
	LEFT JOIN  OPENQUERY([DTOTVS02],'select CODCOLIGADA,IDPARCELA,RA,CODCONTRATO,IDPERLET,PARCELA,VALOR from sparcela  WITH (NOLOCK)  ') as sparcela                
	on sparcela.ra = t.RA    and slan.IDPARCELA = sparcela.IDPARCELA                   
             
	 LEFT JOIN openquery([DTOTVS02],'SELECT IDACORDO,            
            
	(select top 1 rel.IDLAN from facordorel rel WITH (NOLOCK)             
	inner join FLAN WITH (NOLOCK)             
	on FLAN.IDLAN = rel.IDLAN             
	where rel.idacordo = facordorel.idacordo and flan.idlan = facordorel.idlan and FLAN.statuslan = 3 order by rel.idlan) class1            
            
	FROM FACORDOREL             
            
	--WHERE IDACORDO =''70902''             
            
	') h            
            
	on h.idacordo = t.id_acordo            
	--and facordorel.IDBAIXA is not null            
            
	INNER JOIN openquery([DTOTVS02],'SELECT IDLAN,STATUSLAN,DATAVENCIMENTO FROM FLAN WITH (NOLOCK) ') FLAN            
            
	on FLAN.IDLAN = h.class1            
                 
              
	) T            
            
            
	 left JOIN             
            
             
	openquery([DTOTVS02],'            
	declare @var1 Datetime            
	set @var1 = ''2025-07-24 07:29:33''            
	SELECT            
	DISTINCT             
	RA,             
	IDHABILITACAOFILIAL,            
	min(DTMATRICULA) DTMATRICULA,            
	min(sstatus.descricao) status,            
	--m.codstatus,            
	sm.IDPERLET,            
	spletivo.DTINICIO,    
	spletivo.DTFIM            
	FROM TOTVSAUDIT.SMATRICPL sm            
	inner join spletivo            
	on sm.IDPERLET = spletivo.IDPERLET             
	inner join sstatus on sstatus.codstatus = sm.codstatus and sm.codcoligada = sstatus.codcoligada and sm.codcoligada = 1            
            
	--and cast(@var1 as datetime) <= DTFIM            
            
	WHERE             
	--RA = ''00360650'' and             
	AUDITACTION = ''I''             
	and spletivo .IDPERLET <> 172             
	--and spletivo .IDPERLET = 492            
	--and sm.idperlet = 502            
	--and sm.DTMATRICULA <= spletivo.DTFIM             
	and DTMATRICULA >= ''2020-01-01 00:00:00''            
	group by            
	RA,             
	sm.IDPERLET,            
	spletivo.DTINICIO,            
	spletivo.DTFIM,            
	IDHABILITACAOFILIAL            
            
            
            
	order by DTMATRICULA DESC') w            
	on w.ra = T.ra and w.idperlet = T.IDPERLET and w.IDHABILITACAOFILIAL = t.idhabilitacaofilial            
            
            
            
            
	WHERE            
	--T.ORDEM = 1 and            
	-- T.id_acordo = '244979' and             
	  t.DATA_BAIXA >= '2025-01-01 00:00:00'          
	--and t.IDLAN = '4383527'            
	--and T.ra = '00360650'      
	) t      
	where t.ORDEM = 1
END