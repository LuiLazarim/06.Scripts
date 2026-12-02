USE DB_INFO_GERENCIAIS_FAM;
GO

SET NOCOUNT ON;

-- ========================================================================================
-- Bloco 0 - Execus�o de Procedures
-- ========================================================================================

--EXEC SP_GI_ATUALIZA_BI_MATRICULAS
--EXEC SP_GI_PARCELAS_Financeiro

-- ========================================================================================
-- Bloco 1 - Extra��o de Dados Externos (Isolando o OPENQUERY)
-- ========================================================================================
IF OBJECT_ID('tempdb..#SALUNO') IS NOT NULL DROP TABLE #SALUNO;
IF OBJECT_ID('tempdb..#CONTACAIXA') IS NOT NULL DROP TABLE #CONTACAIXA;

-- Extrai apenas as colunas estritamente necess�rias
SELECT 
    RA COLLATE DATABASE_DEFAULT AS RA, 
    RECCREATEDON 
INTO #SALUNO 
FROM OPENQUERY([DTOTVS02], 'SELECT RA, RECCREATEDON FROM SALUNO (NOLOCK)');

SELECT 
    FORMAPAGTO COLLATE DATABASE_DEFAULT AS FORMAPAGTO, 
    CODCXA 
INTO #CONTACAIXA 
FROM OPENQUERY([DTOTVS02], '
SELECT DISTINCT TFORMAPAGTO.DESCFORMAPAGTO AS FORMAPAGTO, FXCX.CODCXA 
FROM TFORMAPAGTO (NOLOCK) LEFT JOIN FXCX (NOLOCK) ON FXCX.IDFORMAPAGTO = TFORMAPAGTO.IDFORMAPAGTO AND FXCX.CODCOLIGADA = TFORMAPAGTO.CODCOLIGADA
WHERE FXCX.CODCXA IN (''10000'',''11000'',''13069'',''13070'',''13106'',''13110'',''13151'',''13174'',''13175'',''13176'',''11200'')
');

-- �ndice para garantir o Join local imediato
CREATE CLUSTERED INDEX CIX_SALUNO_RA ON #SALUNO(RA);

-- ========================================================================================
-- Bloco 2 - Processamento e Agrega��o via CTEs
-- ========================================================================================
WITH CTE_BASE_PARCELAS AS (
    SELECT DISTINCT
        M.RA COLLATE DATABASE_DEFAULT AS RA,
        M.NOME COLLATE DATABASE_DEFAULT AS NOME,
        M.CODPERLET COLLATE DATABASE_DEFAULT AS CODPERLET,
        M.CURSO COLLATE DATABASE_DEFAULT AS CURSO,
        M.TIPO_CURSO COLLATE DATABASE_DEFAULT AS TIPO_CURSO,
        M.TIPOMATRICULA COLLATE DATABASE_DEFAULT AS TIPOMATRICULA,
        ISNULL(PSLEAD.CONSULTORORIGEM, PSINSCRICAO.IDCONSULTOR) COLLATE DATABASE_DEFAULT AS IDCONSULTOR,
        PSLEAD.CONSULTORORIGEM COLLATE DATABASE_DEFAULT AS CONSULTORORIGEM,
        SA.RECCREATEDON AS DTMATRICULA,
        CAST(P.BAIXA AS DATETIME) AS DATA_BAIXA,
        P.IDLAN,
        ISNULL(P.VALORBAIXA, 0) AS VALORBAIXA,
        -- Classifica��o de Planos centralizada
        CASE 
            WHEN P.DOCUMENTO IN ('EAD - Mensalidade', 'SEMI - Mensalidade', 'Mensalidade', 'Adiantamento Cliente', 'SMP - Mensalidade', 'SMD - Mensalidade', 'Mensalidade Medicina') THEN 'Mensalidade'
            WHEN P.DOCUMENTO IN ('Antecipa��o de Matricula', 'Antecipa��o de Mensalidade', 'EAD - Antecipa��o de Matr�cula', 'EAD - Antecipa��o de Mensalidade', 'SEMI - Antecipa��o de Matr�cula', 'SEMI - Antecipa��o de Mensalidade', 'SMP - Antecipa��o de Mensalidade', 'SMP - Antecipa��o de Matr�cula') 
                 AND M.TIPOMATRICULA IN ('matricula', 'matr�cula') THEN 'Matricula'
            WHEN P.DOCUMENTO IN ('Antecipa��o de Matricula', 'Antecipa��o de Mensalidade', 'EAD - Antecipa��o de Matr�cula', 'EAD - Antecipa��o de Mensalidade', 'SEMI - Antecipa��o de Matr�cula', 'SEMI - Antecipa��o de Mensalidade', 'SMP - Antecipa��o de Mensalidade', 'SMP - Antecipa��o de Matr�cula') 
                 AND M.TIPOMATRICULA IN ('Rematricula', 'Rematr�cula') THEN 'Rematricula'
            WHEN P.DOCUMENTO IN ('Acordos', 'EAD - Acordos', 'SEMI - Acordos', 'SMD - Acordos', 'Acordo Judicial', 'Acordos - Ao pagar primeira Parcela') THEN 'Acordo'
            ELSE 'Outros'
        END AS RESUMO_PLANOS
    FROM DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS M WITH (NOLOCK)
    INNER JOIN #SALUNO SA 
        ON SA.RA = M.RA COLLATE DATABASE_DEFAULT
    INNER JOIN DB_INFO_GERENCIAIS_FAM..TB_PARCELAS_INFO_GER P WITH (NOLOCK)
        ON P.RA COLLATE DATABASE_DEFAULT = M.RA COLLATE DATABASE_DEFAULT 
        AND P.CODPERLET COLLATE DATABASE_DEFAULT = M.CODPERLET COLLATE DATABASE_DEFAULT 
        AND P.CODFILIAL = M.CODFILIAL 
        AND P.CURSO COLLATE DATABASE_DEFAULT = M.CURSO COLLATE DATABASE_DEFAULT
	INNER JOIN #CONTACAIXA CX
		ON CX.FORMAPAGTO COLLATE DATABASE_DEFAULT = P.FORMADEPAGAMENTO
    LEFT JOIN DBPSFAM..PSINSCRICAO PSINSCRICAO WITH (NOLOCK) 
        ON PSINSCRICAO.RA COLLATE DATABASE_DEFAULT = M.RA COLLATE DATABASE_DEFAULT 
        AND PSINSCRICAO.CODFILIAL = M.CODFILIAL 
    LEFT JOIN DBPSFAM..PSLEAD PSLEAD WITH (NOLOCK) 
        ON PSLEAD.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
    INNER JOIN DBPSFAM..PSCONTRATO WITH (NOLOCK) 
        ON PSCONTRATO.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
    WHERE P.DOCUMENTO IN (
        'Mensalidade', 'Antecipa��o de Matricula', 'Antecipa��o de Mensalidade', 'Antecipa��o de Parcelas', 
        'EAD - Antecipa��o de Matr�cula', 'EAD - Mensalidade', 'SEMI - Mensalidade', 'Mensalidade Medicina',
        'SEMI - Antecipa��o de Matr�cula', 'Acordos', 'EAD - Acordos', 'SEMI - Acordos',
        'Acordo Judicial', 'Acordos - Ao pagar primeira Parcela', 
		'SMP - Mensalidade', 'SMP - Antecipa��o de Mensalidade', 'SMD - Acordos', 'SMP - Antecipa��o de Matr�cula', 'SMD - Mensalidade'
    ) AND P.STATUS_LCTO = 'BAIXADO'
    AND CAST(P.BAIXA AS DATETIME) >= '2026-06-01' AND CAST(P.BAIXA AS DATETIME) < '2026-07-01'
    AND PSLEAD.CONSULTORORIGEM LIKE '%PROGRAMA-PARCEIRO_Parceiro%' 
    AND PSCONTRATO.APTOINTEGRACAO = 1 
    AND REPLACE(REPLACE(REPLACE(REPLACE(M.CODPERLET, 'E', ''), 'S', ''), 'P', ''), 'SP', '') IN ('2024/1', '2024/2', '2025/1', '2025/2', '2026/1', '2026/2')
),

CTE_AGREGADA AS (
    SELECT 
        B.RA,
        B.NOME,
        MAX(B.CODPERLET) AS CODPERLET,
        B.CURSO,
        B.TIPO_CURSO,
        MAX(B.TIPOMATRICULA) AS TIPOMATRICULA,
        B.IDCONSULTOR,
        B.CONSULTORORIGEM,
        CAST(MAX(B.DATA_BAIXA) AS DATE) AS DATA_ULT_BAIXA,
        B.DTMATRICULA,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Matricula' THEN B.VALORBAIXA ELSE 0.00 END) AS Matricula,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Mensalidade' THEN B.VALORBAIXA ELSE 0.00 END) AS Mensalidade,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Acordo' THEN B.VALORBAIXA ELSE 0.00 END) AS Acordo,
        SUM(CASE WHEN B.RESUMO_PLANOS = 'Rematricula' THEN B.VALORBAIXA ELSE 0.00 END) AS Rematricula,
		SUM(B.VALORBAIXA) AS Total,
        PARC.CNPJ,
        PARC.RAZAOSOCIAL,
        B.IDLAN
    FROM CTE_BASE_PARCELAS B
    -- Padroniza��o na quebra de ID do Consultor para cruzamento
    LEFT JOIN DBPSFAM..PSCONSULTORPARCEIRO CP WITH (NOLOCK) 
        ON LTRIM(RTRIM(SUBSTRING(CP.IDCONSULTOR, CHARINDEX('_', CP.IDCONSULTOR) + 1, 100))) COLLATE DATABASE_DEFAULT = 
           LTRIM(RTRIM(SUBSTRING(ISNULL(B.CONSULTORORIGEM, B.IDCONSULTOR), CHARINDEX('_', ISNULL(B.CONSULTORORIGEM, B.IDCONSULTOR)) + 1, 100))) COLLATE DATABASE_DEFAULT
    LEFT JOIN DBPSFAM..PSPROGRAMAPARCEIRO PARC WITH (NOLOCK) 
        ON PARC.CODPSPROGRAMAPARCEIRO = CP.CODPSPROGRAMAPARCEIRO
    GROUP BY 
        B.RA, B.NOME, B.CURSO, B.TIPO_CURSO, B.IDCONSULTOR, B.CONSULTORORIGEM, B.DTMATRICULA, PARC.CNPJ, PARC.RAZAOSOCIAL, B.IDLAN
),

CTE_DEDUP AS (
    -- Flag de deduplica��o mantendo a regra do script original
    SELECT *,
        ROW_NUMBER() OVER(
            PARTITION BY RA, NOME, CURSO, IDCONSULTOR, CONSULTORORIGEM, DTMATRICULA, IDLAN 
            ORDER BY CNPJ DESC
        ) AS [ROW]
    FROM CTE_AGREGADA
)

-- ========================================================================================
-- Bloco 3 - Consolida��o Final
-- ========================================================================================
SELECT 
    RA,
    NOME,
    MAX(CODPERLET) AS CODPERLET,
    CURSO,
    TIPO_CURSO,
    MAX(TIPOMATRICULA) AS TIPOMATRICULA,
    IDCONSULTOR,
    CONSULTORORIGEM,
    MAX(DATA_ULT_BAIXA) AS DATA_ULT_BAIXA,
    DTMATRICULA,
    SUM(Matricula) AS Matricula,
    SUM(Mensalidade) AS Mensalidade,
    SUM(Acordo) AS Acordo,
    SUM(Rematricula) AS Rematricula,
	SUM(Total) AS Total,
    CNPJ,
    RAZAOSOCIAL
FROM CTE_DEDUP
WHERE [ROW] < 2 
AND Total > 0 
--AND RA = 'E0551421'
GROUP BY 
    RA,
    NOME,
    CURSO,
    TIPO_CURSO,
    IDCONSULTOR,
    CONSULTORORIGEM,
    DTMATRICULA,
    CNPJ,
    RAZAOSOCIAL
ORDER BY 2

OPTION (RECOMPILE); -- Garante que o plano de execu��o n�o armazene cache sujo de par�metros

-- Limpeza
IF OBJECT_ID('tempdb..#SALUNO') IS NOT NULL DROP TABLE #SALUNO;
IF OBJECT_ID('tempdb..#CONTACAIXA') IS NOT NULL DROP TABLE #CONTACAIXA;