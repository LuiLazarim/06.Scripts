USE DB_INFO_GERENCIAIS_FAM;
GO

CREATE OR ALTER VIEW VW_TB_GI_EXTRATO_CAIXA_PBI AS  
  
SELECT          
	X.CODFILIAL AS Filial,           
	replace(CAST(VALOR AS numeric(17,2)),'.',',') as VALOR,    
	X.HISTORICO AS Histórico,          
	MP.CODFORMAPAGTO AS [Meio de Pagamento],          
	X.CODCXA AS [Conta/Caixa],          
	I.NUMPARCELAS AS [Número da parcela do cartão],          
	X.USUARIOCRIACAO AS [Usuário de Criação],          
	X.DATA AS [Data],          
	CASE X.CONTABIL          
		WHEN 0 THEN 'Não contábil'          
		WHEN 1 THEN 'Contábil'          
		WHEN 3 THEN 'A contabilizar'          
	END AS [Tipo Contábil],          
	X.DATACOMPENSACAO AS [Data de Compensação],          
	X.CODCCUSTO AS [Centro de Custo],          
	X.DATACRIACAO AS [Data de Criação],          
	CASE T.IDMODELO          
		WHEN 1 THEN 'BuyPage Cielo'          
		WHEN 2 THEN 'Checkout Cielo'          
		WHEN 3 THEN 'SiTef'          
		WHEN 4 THEN 'e-Rede'          
		WHEN 5 THEN 'IFrame Getnet'          
		WHEN 6 THEN 'CyberSource'          
		WHEN 7 THEN 'Adyen'          
	END AS [Operadora do Cartão],          
	CASE I.BANDEIRA          
		WHEN 1  THEN 'Visa'          
		WHEN 2  THEN 'Mastercard'          
		WHEN 3  THEN 'ELO'          
		WHEN 4  THEN 'Dinners'          
		WHEN 5  THEN 'American Express'          
		WHEN 6  THEN 'Aura'          
		WHEN 7  THEN 'JCB'          
		WHEN 8  THEN 'Discover'          
		WHEN 9  THEN 'Hipercard'          
		WHEN 10 THEN 'Credz'          
		WHEN 11 THEN 'Cabal'          
		WHEN 12 THEN 'CrediShop'          
		WHEN 13 THEN 'Soro Cred'          
	END AS [Bandeira do Cartão],          
	X.CARTAOTID AS [Id da Transação (TID)]          
          
FROM DTOTVS01.CKGWZO_170332_RM_PD.DBO.FXCX X WITH (NOLOCK)          
	LEFT JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.TFORMAPAGTO MP WITH (NOLOCK) ON X.CODCOLIGADA = MP.CODCOLIGADA AND X.IDFORMAPAGTO = MP.IDFORMAPAGTO          
	LEFT JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.FINTEGRACAOCARTAO I WITH (NOLOCK) ON X.CODCOLIGADA = I.CODCOLIGADA AND X.CARTAOTID = I.IDPROCESSO          
	LEFT JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.FINTEGRACAOTRANSACAO T WITH (NOLOCK) ON I.CODCOLIGADA = T.CODCOLIGADA AND I.IDTRANSACAO = T.IDTRANSACAO          
          
WHERE 
	X.CODCOLIGADA = 1          
	--AND X.DATACOMPENSACAO BETWEEN '20220101' AND '20221231'          
	AND X.CODCXA in('13175','13069','13070','13176')          
	--AND X.DATACOMPENSACAO is not null 