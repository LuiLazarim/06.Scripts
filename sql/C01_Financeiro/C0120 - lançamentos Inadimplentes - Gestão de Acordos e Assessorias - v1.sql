USE DB_INFO_GERENCIAIS_FAM;
GO

BEGIN
SELECT DISTINCT
	l.codcfo,
	l.ra,
	l.cpf,
	l.nome,
	l.tipo_mailing,
	l.dias_atraso,
	l.valor_aberto,
	case when v.COBTERCEIRIZADA = 'SIM' then 'ASSESSORIA BARCELOS' else  l.nome_mailing END AS NOME_MAILING,
	l.data_atualizacao
FROM TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2 (NOLOCK) l
	inner join TB_gi_lancamentos_inad_py_2023v2 p (NOLOCK)
		ON l.ra collate SQL_Latin1_General_CP1_CI_AS = p.RA collate SQL_Latin1_General_CP1_CI_AS  
	left join OPENQUERY([DTOTVS02],'select distinct IDLAN,COBTERCEIRIZADA from FLANCOMPL (NOLOCK)') v
		ON v.idlan = p.Referencia                          
WHERE l.codcfo not in ('F09206') 
	AND	l.ra collate SQL_Latin1_General_CP1_CI_AS in (
		select DISTINCT RA from TB_GI_ACORDOS_PBI (NOLOCK)
		where STATUS_LCTO = 'EM ABERTO' and PARCELA= 1 and VALORBAIXA is null  
			and cast(DTVENCIMENTO as datetime) >= GETDATE()-1)
END;

BEGIN
SELECT DISTINCT
	l.codcfo,
	l.ra,
	l.cpf,
	l.nome,
	l.tipo_mailing,
	l.dias_atraso,
	l.valor_aberto,
	case when v.COBTERCEIRIZADA = 'SIM' then 'ASSESSORIA BARCELOS' else  l.nome_mailing END AS NOME_MAILING,
	l.data_atualizacao
FROM TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2 (NOLOCK) l
	inner join TB_gi_lancamentos_inad_py_2023v2 (NOLOCK) p
		on l.ra collate SQL_Latin1_General_CP1_CI_AS = p.RA collate SQL_Latin1_General_CP1_CI_AS  
	left join OPENQUERY([DTOTVS02],'select distinct IDLAN,COBTERCEIRIZADA from FLANCOMPL (NOLOCK)') v
		on v.idlan = p.Referencia                          
where l.codcfo not in ('F09206') 
	AND	l.ra collate SQL_Latin1_General_CP1_CI_AS in (
		select DISTINCT RA from TB_GI_ACORDOS_PBI (NOLOCK)
		where  STATUS_LCTO = 'EM ABERTO' and  VALORBAIXA is null  
			and cast(DTVENCIMENTO as datetime) >= GETDATE()-1)
END;