USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC SP_GI_STATUS_JUR;
--EXEC SP_GI_FAM_MAILING_GENERICO_SMS_PONTUAL;
--EXEC SP_GI_COLCHAO_QUEBRA_NOVO;

-- ========================================================================================
-- 0. Preparação e Extração Local
-- ========================================================================================
IF OBJECT_ID('tempdb..#TempPessoa') IS NOT NULL DROP TABLE #TempPessoa;

-- Matando o OPENQUERY no meio do JOIN principal
SELECT CPF, ESTADO, CIDADE, SEXO, DTNASCIMENTO, TELEFONE1, TELEFONE2
INTO #TempPessoa
FROM OPENQUERY([DTOTVS02], 'SELECT DISTINCT CPF, ESTADO, CIDADE, SEXO, DTNASCIMENTO, TELEFONE1, TELEFONE2 FROM PPESSOA (NOLOCK)');

-- Índice para Join instantâneo
CREATE CLUSTERED INDEX CIX_TempPessoa_CPF ON #TempPessoa(CPF);

-- ========================================================================================
-- 1. Regras de Negócio e Agregação
-- ========================================================================================
WITH CTE_Matricula_Recente AS (
    -- Elimina subqueries correlacionadas na cláusula SELECT (Row-by-Row scan)
    SELECT 
        CPF, 
        STATUS, 
        CODPERLET,
        ROW_NUMBER() OVER (PARTITION BY CPF ORDER BY DTMATRICULA DESC) AS RN
    FROM TB_BI_MATRICULAS_FAM_GI (NOLOCK)
)
SELECT DISTINCT      
    dbo.FN_LIMPA_TELEFONE(t.TELEFONE) AS TELEFONE,       
    LEFT(t.NOME, CHARINDEX(' ', t.NOME + ' ') - 1) AS PRI_NOME,      
    t.CPF,  
    t.var_1 AS AUX1,   
    t.EMAIL AS AUX2,   
    IIF(t.var4 = 'MEDICINA', 'MEDICINA', t.var2) AS AUX3,    
    t.var3 AS AUX4,   
    t.var4 AS AUX5,      
    t.var5 AS AUX6,   
    p.ESTADO COLLATE DATABASE_DEFAULT AS ESTADO,  
    p.CIDADE COLLATE DATABASE_DEFAULT AS CIDADE,  
    DATEDIFF(YEAR, p.DTNASCIMENTO, GETDATE()) AS IDADE, 
    p.SEXO COLLATE DATABASE_DEFAULT AS SEXO,
    t.periodo_max AS PERIODO_CURSO,
    'FAM COBRANÇA_' + CONVERT(VARCHAR(10), GETDATE(), 112) AS LISTA,
    m.RA,
    m_rec.STATUS AS STATUS, 
    m_rec.CODPERLET AS PERIODO,
    CASE 
        WHEN historica.ID_ACORDO > 0 
             AND NOT EXISTS (
                 SELECT 1 
                 FROM TB_GI_COB_COLCHAO_ACORDOS_FAM q (NOLOCK) 
                 WHERE q.idacordo = quebra.idacordo 
                   AND q.cpf COLLATE DATABASE_DEFAULT = quebra.cpf COLLATE DATABASE_DEFAULT
                   AND q.cpf COLLATE DATABASE_DEFAULT = historica.CPF COLLATE DATABASE_DEFAULT
             ) THEN 3 
        WHEN quebra.status_acordo IN ('QUebrado', 'OUTROS') THEN 1
        WHEN quebra.status_acordo = 'Em andamento' THEN 2 
        ELSE 0 
    END AS HISTORICO_ACORDO,
    PSLEAD.CONSULTORORIGEM AS CONSULTORORIGEM,  
    SUBSTRING(t.CPF, 6, 2) AS RDG     
FROM TB_GI_MAILING_GENERICO t (NOLOCK)
LEFT JOIN #TempPessoa p 
    ON p.CPF COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT
LEFT JOIN TB_BI_MATRICULAS_FAM_GI m (NOLOCK)
    ON m.cpf COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT
LEFT JOIN CTE_Matricula_Recente m_rec 
    ON m_rec.CPF COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT 
    AND m_rec.RN = 1
LEFT JOIN TB_GI_COB_COLCHAO_ACORDOS_FAM quebra (NOLOCK)
    ON quebra.cpf COLLATE DATABASE_DEFAULT = t.cpf COLLATE DATABASE_DEFAULT
LEFT JOIN TB_GI_COB_HISTORICO_BAIXAS_FAM historica (NOLOCK)
    ON historica.cpf COLLATE DATABASE_DEFAULT = t.CPF COLLATE DATABASE_DEFAULT
LEFT JOIN DBPSFAM..PSINSCRICAO (NOLOCK)
    ON PSINSCRICAO.RA COLLATE DATABASE_DEFAULT = m.RA COLLATE DATABASE_DEFAULT 
    AND PSINSCRICAO.IDPERLET = m.IDPERLET
LEFT JOIN DBPSFAM..PSLEAD (NOLOCK)
    ON PSLEAD.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO
WHERE  
    LEN(t.TELEFONE) >= 11
    AND dbo.FN_VALIDA_CELULAR(t.TELEFONE) <> 0;

-- ========================================================================================
-- 2. Limpeza de Memória
-- ========================================================================================
IF OBJECT_ID('tempdb..#TempPessoa') IS NOT NULL DROP TABLE #TempPessoa;