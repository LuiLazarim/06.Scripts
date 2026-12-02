select 
	*,
	cast(((y.[VALOR_DO_CURSO] - ((y.VALOR_DO_CURSO * [OUTRAS BOLSAS])/100)) * y.[DISPENSA DE DISCIPLINA])/100 as decimal(12,2)) as [VALOR COM DESCONTO DISCIPLINA]
	--iif([ESTIMATIVA] is null and [bolsa 100%] is not null,[VALORBAIXADO],[ESTIMATIVA]) as [ESTIMATIVA]
from (
	select            
		CURSO,    
		CODPERLET,    
		RA,    
		NOME,    
		CODCLIFOR,    
		CLIFOR,    
		CODCONTRATO,    
		PARCELA,    
		DTVENCIMENTO,    
		TIPOPARCELA,    
		IDLAN,    
		FORMADEPAGAMENTO,    
		VALORORIGINAL,    
		DOCUMENTO,    
		STATUS_LCTO,    
		CODPLANOPGTO,    
		VALORD9 as VALOR_DO_CURSO,          
		CODFILIAL,    
		MATRICULA,    
		BAIXA, 

		cast(avg([DISPENSA DE DISCIPLINA]) as decimal(12,2)) as 'DISPENSA DE DISCIPLINA',
		cast(avg([OUTRAS BOLSAS]) as decimal(12,2)) as  'OUTRAS BOLSAS',

		DATA_ATUALIZACAO    
       
       
	from openquery([DTOTVS02],'                                                      
		SELECT DISTINCT 
			SCURSO.NOME AS CURSO,        
			SBOLSA.NOME AS BOLSA,
			CASE 
				WHEN sbolsa.NOME IN (''FAM - CONVENÇÃO COLETIVA'',''PROUNI'',''CONTRAPARTIDA FAM'') THEN ''bolsa 100%''
				WHEN sbolsa.NOME IN (''Matrícula R$ 99,00'',''Mensalidade R$ 99,00'') THEN ''Mensalidade 99''
				WHEN sbolsa.NOME IN (''DISPENSA DE DISCIPLINA'',''ANTECIPAÇÃO SEMESTRAL'') THEN ''DISPENSA DE DISCIPLINA''
				WHEN sbolsa.NOME IN (''Isenção de Matrícula'',''ISENÇÃO REABERTURA DE MATRÍCULA '') THEN ''Isento MATRICULA''
				WHEN sbolsa.NOME IN (''Isenção de Mensalidade'') THEN ''Isento MENSALIDADE''
				ELSE ''OUTRAS BOLSAS''
			END RESUMO_PLANOS,
			SPLETIVO.CODPERLET,                  
			SALUNO.RA,                  
			PPESSOA.NOME,                  
			FLAN.CODCFO AS CODCLIFOR,                  
			FCFO.NOME AS CLIFOR,                  
			SCONTRATO.CODCONTRATO,                  
			SPARCELA.PARCELA,                  
			SPARCELA.DTVENCIMENTO,                  
			SPARCELA.TIPOPARCELA,                                       
			FLAN.IDLAN,                  
			tf.DESCFORMAPAGTO AS FORMADEPAGAMENTO,                  
			FLAN.VALORORIGINAL,                  
			FTDO.DESCRICAO AS DOCUMENTO,                  
			CASE                  
				WHEN FLAN.STATUSLAN = 0 THEN ''EM ABERTO''                  
				WHEN FLAN.STATUSLAN = 1 THEN ''BAIXADO''                  
				WHEN FLAN.STATUSLAN = 2 THEN ''CANCELADO''                  
				WHEN FLAN.STATUSLAN = 3 THEN ''BAIXADO POR ACORDO''                  
				WHEN FLAN.STATUSLAN = 4 THEN ''BAIXADO PARCIALMENTE''                  
				ELSE ''''                  
			END AS STATUS_LCTO,                  
			SCONTRATO.CODPLANOPGTO,                  
			TABELAPRECO.VALORD9,                                                   
			SCONTRATO.CODFILIAL,                  
			SSTATUS.DESCRICAO AS ''MATRICULA'',                  
			FLAN.DATABAIXA AS ''BAIXA'' ,      
			FLANBAIXA.DATACANCELBAIXA,    
			sbolsaaluno.DESCONTO as [DESCONTO e BOLSA],
			getdate() as DATA_ATUALIZACAO        
    
		FROM SALUNO (NOLOCK)                   
			INNER JOIN  PPESSOA (NOLOCK)                  
				ON SALUNO.CODPESSOA = PPESSOA.CODIGO                  
			INNER JOIN SCONTRATO (NOLOCK)                 
				ON SALUNO.RA = SCONTRATO.RA                  
				AND SALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA                
			INNER JOIN  SPARCELA (NOLOCK)                
				ON SCONTRATO.RA = SPARCELA.RA                  
				AND SCONTRATO.CODCONTRATO = SPARCELA.CODCONTRATO                  
				AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET                  
				AND SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA                  
			INNER JOIN SLAN (NOLOCK)                
				ON SPARCELA.IDPARCELA = SLAN.IDPARCELA                  
				AND SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA                  
			INNER JOIN FLAN (NOLOCK)                
				ON SLAN.IDLAN = FLAN.IDLAN     
				AND FLAN.CODCOLIGADA = SLAN.CODCOLIGADA                  
			INNER JOIN FCFO (NOLOCK)               
				ON FLAN.CODCFO = FCFO.CODCFO                  
				AND FCFO.CODCOLIGADA = FLAN.CODCOLCFO                  
			INNER JOIN SMATRICPL (NOLOCK)                  
				ON SCONTRATO.IDPERLET = SMATRICPL.IDPERLET                  
				AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL                  
				AND SCONTRATO.RA = SMATRICPL.RA                  
				AND SMATRICPL.CODCOLIGADA = SCONTRATO.CODCOLIGADA                  
			INNER JOIN SSTATUS (NOLOCK)                 
				ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA                  
				AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS                  
			INNER JOIN SHABILITACAOFILIAL (NOLOCK)                
				ON SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL                  
				AND SHABILITACAOFILIAL.CODCOLIGADA = SMATRICPL.CODCOLIGADA                  
			INNER JOIN SCURSO (NOLOCK)                
				ON SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO                  
				AND SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA                  
			INNER JOIN FTDO (NOLOCK)                
				ON FLAN.CODTDO = FTDO.CODTDO                  
				AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA                  
			INNER JOIN SPLETIVO (NOLOCK)               
				ON SMATRICPL.IDPERLET = SPLETIVO.IDPERLET                  
				AND SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA                  
			LEFT JOIN SBOLSAALUNO (NOLOCK)                 
				on SBOLSAALUNO.RA = scontrato.RA and SBOLSAALUNO.IDPERLET  =SPARCELA.IDPERLET 
				and SBOLSAALUNO.CODSERVICO = sparcela.CODSERVICO and sparcela.CODCONTRATO = SBOLSAALUNO.CODCONTRATO        
				AND SBOLSAALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA                  
				AND SBOLSAALUNO.DESCONTO <> ''100.00''                  
				AND SBOLSAALUNO.TIPODESC = ''P''      
				and sparcela.PARCELA  between  SBOLSAALUNO.PARCELAINICIAL and  SBOLSAALUNO.PARCELAFINAL 
			LEFT JOIN FLANBAIXA (NOLOCK)                 
				ON FLANBAIXA.IDLAN = FLAN.IDLAN                  
				AND FLANBAIXA.CODCOLIGADA = FLAN.CODCOLIGADA 
			left join SBOLSA WITH (NOLOCK) 
				on SBOLSA.CODBOLSA = SBOLSAALUNO.CODBOLSA
				and sbolsa.CODCOLIGADA = SBOLSAALUNO.CODCOLIGADA
			LEFT JOIN ZMDCMPSPARC01 TABELAPRECO (NOLOCK)                   
				ON SCONTRATO.CODPLANOPGTO = TABELAPRECO.CODPLANOPGTO                  
				AND TABELAPRECO.CODSERVIÇO = SPARCELA.CODSERVICO                  
				AND TABELAPRECO.CODPARCELA = SPARCELA.PARCELA                  
				AND TABELAPRECO.ID = SCONTRATO.IDPERLET                  
				AND SCONTRATO.TIPOCONTRATO = ''P''        
			left join  TFFORMAPAGTO tf (NOLOCK)             
				on tf.IDFORMAPAGTO = FLANBAIXA.IDFORMAPAGTO                  
				AND FLANBAIXA.CODCOLIGADA = tf.CODCOLIGADA                  
		WHERE 
			SPARCELA.TIPOPARCELA IN ( ''P'', ''E'' )                  
			AND FLAN.CODTDO IN ( 0007, 0019, 0507, 0607, 1000)                  
			-- AND SPARCELA.PARCELA =:PLN_$B$2 ,                
			AND rtrim(ltrim(replace(replace(replace(SPLETIVO.CODPERLET,''E'',''''),''S'',''''),''P'',''''))) in (''2024/1'',''2024/2'',''2025/1'',''2025/2'') 
			-- AND FLAN.CODCFO NOT IN ( ''F00002'', ''A39283'' )                  
			-- AND FLAN.STATUSLAN not in(''2'')                  
			AND FLANBAIXA.DATACANCELBAIXA IS NULL        
			and flan.DATACANCELBAIXA is null   
	') t    
	 		 
	pivot(
		sum([DESCONTO e BOLSA])
		for [RESUMO_PLANOS]
		in ([bolsa 100%],[DISPENSA DE DISCIPLINA],[Mensalidade 99],[Isento MATRICULA],[Isento MENSALIDADE],[OUTRAS BOLSAS])
	) PivotTable 

	group by
		[RA],
		CURSO,
		CODPERLET,
		NOME,
		CODCLIFOR,
		CLIFOR,
		CODCONTRATO,
		PARCELA,
		DTVENCIMENTO,
		TIPOPARCELA,
		IDLAN,
		FORMADEPAGAMENTO,
		VALORORIGINAL,
		DOCUMENTO,
		CODFILIAL,
		MATRICULA,
		baixa,
		DATA_ATUALIZACAO,
		STATUS_LCTO,
		CODPLANOPGTO,
		VALORD9

	-- and t.IDLAN = '3209504'    
	ORDER  BY 3, 8 offset 0 rows     
	
) y
where 
	y.[DISPENSA DE DISCIPLINA] > 0
	AND y.VALOR_DO_CURSO is not null
	and y.STATUS_LCTO not in ('BAIXADO POR ACORDO')
	--and ra = '010351'