USE DB_INFO_GERENCIAIS_FAM;
GO

EXEC SP_TB_GI_LANCAMENTOS_INAD_PY_2023v2
EXEC PRC_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR

select 
ra + ' ' as ra,
cpf + ' ' as CPF,
nome + ' ' as NOME, 
tipo_mailing + ' ' as TIPO_MAILING, 
dias_atraso + ' ' as DIAS_ATRASO, 
replace(valor_aberto,'.',',')+ ' ' as valor_aberto , 
nome_mailing + ' ' as nome_mailing, 
convert(varchar ,data_atualizacao,103)  + ' ' as  DATA
FROM TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2