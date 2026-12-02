USE DB_INFO_GERENCIAIS_FAM;
GO

CREATE OR ALTER PROCEDURE SP_GI_FAM_MAILING_GENERICO_SMS_PONTUAL AS 
BEGIN
    SET NOCOUNT ON;

    -- ========================================================================================
    -- 0. Limpeza de ambiente
    -- ========================================================================================
    IF OBJECT_ID('tempdb..#TempPessoa') IS NOT NULL DROP TABLE #TempPessoa;
    TRUNCATE TABLE TB_GI_MAILING_GENERICO;

    -- ========================================================================================
    -- 1. Extração de dados remotos
    -- ========================================================================================
    -- Substitui a consulta direta de 4 partes pelo OPENQUERY para evitar gargalo de rede
    SELECT CPF, TELEFONE1, TELEFONE2 
    INTO #TempPessoa
    FROM OPENQUERY([DTOTVS02], 'SELECT CPF, TELEFONE1, TELEFONE2 FROM [CKGWZO_170332_RM_PD].dbo.[PPESSOA] (NOLOCK)');

    -- Índice clusterizado para garantir performance no JOIN subsequente
    CREATE CLUSTERED INDEX CIX_TempPessoa_CPF ON #TempPessoa(CPF);

    -- ========================================================================================
    -- 2. Transformação e Carga (ETL)
    -- ========================================================================================
    -- Correção de sintaxe: O INSERT estava separado do bloco SELECT principal no legado
    INSERT INTO TB_GI_MAILING_GENERICO
    SELECT DISTINCT
        i.NOME_ALUNO AS NOME,
        i.CPF AS CPF,
        REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(ISNULL(p.TELEFONE1, p.TELEFONE2),'(',''),')',''),'-',''),' ',''),'+','') AS TELEFONE,
        i.ATIVIDADE,
        CASE 
            WHEN i.VALOR_ABERTO <= 0 THEN i.VALOR_ORIGINAL 
            ELSE i.VALOR_ABERTO 
        END AS VALOR_ABERTO,
        m.TIPO_CURSO,
        i.DIAS_ATRASO AS DIAS_ATRASO,
        i.CURSO,
        m.PERIODO,
        m.PERIODO_MAX
    FROM vw_gi_lancamentos_inad_py_2023v2 i (NOLOCK)
    LEFT JOIN TB_BI_MATRICULAS_FAM_GI m (NOLOCK) 
        ON m.RA COLLATE DATABASE_DEFAULT = i.RA COLLATE DATABASE_DEFAULT 
        AND i.IDPERLET = m.IDPERLET
    LEFT JOIN #TempPessoa p 
        ON p.CPF COLLATE DATABASE_DEFAULT = m.CPF COLLATE DATABASE_DEFAULT
    WHERE 
        i.TIPO_DOCUMENTO <> 'Dependência de Disciplina'
        AND NOT EXISTS (
            SELECT 1 
            FROM VW_GI_FAM_Acordo_Andamento j (NOLOCK)
            WHERE j.RA COLLATE DATABASE_DEFAULT = i.RA COLLATE DATABASE_DEFAULT
        );

    -- ========================================================================================
    -- 3. Limpeza final de memória
    -- ========================================================================================
    IF OBJECT_ID('tempdb..#TempPessoa') IS NOT NULL DROP TABLE #TempPessoa;

END;
GO