/* ============================================================================
   ADAPTAÇÃO DO RELATÓRIO C0210 PARA O DASHBOARD DA DIRETORIA (fFaturamento)
   Objetivo: "Menos é mais" — adicionar apenas 3 colunas derivadas ao C0210:
     1. SEGMENTO_DIRETORIA (alimenta diretamente os 5 cards)
     2. TIPO_ALUNO         (Ingressos | Veteranos | DP/ADAP)
     3. SEMANA_CAMPANHA    (Semana 1 = menor DTMATRICULA do PERIODO_LETIVO até o máximo)
   ============================================================================ */

/* ----------------------------------------------------------------------------
   PARTE 1: COMO ADAPTAR O FINAL DO "C0210 - Faturamento Geral - v3.sql"
   1) No filtro de período letivo do C0210, inclua os semestres pares anteriores
      para permitir a comparação (ex.: 2027/1 x 2026/1 e 2026/2 x 2025/2):
      WHERE PL.CODPERLET IN ('2025/2', '2026/1', '2026/2', '2027/1')

   2) Envolva o SELECT final do C0210 em uma CTE chamada BASE_C0210 e use o
      SELECT abaixo na saída final:
   ---------------------------------------------------------------------------- */

WITH BASE_C0210 AS (
    -- >>> Cole aqui o SELECT final atual do C0210 - Faturamento Geral - v3.sql <<<
    SELECT
        RA,
        CAST(DTMATRICULA AS DATE) AS DTMATRICULA,
        UNIDADE,
        STATUS_BOLSA,
        TIPO_MATRICULA,
        GRUPO_MATRICULA,
        PERIODO_LETIVO,
        IDPERLET,
        MODALIDADE,
        CODCURSO,
        CURSO,
        TURNO,
        STATUS,
        TIPO_CURSO,
        VALOR_BAIXADO_REGULAR,
        VALOR_BAIXADO_ACORDO,
        VALOR_BAIXADO_DPADAP,
        VALOR_BAIXADO_TOTAL,
        VALOR_ESTIMATIVA
    FROM SUA_QUERY_C0210_ATUAL
),
MIN_DATA_PL AS (
    -- Menor data de matrícula registrada em cada Período Letivo
    SELECT
        PERIODO_LETIVO,
        MIN(DTMATRICULA) AS DT_INICIO_CAMPANHA
    FROM BASE_C0210
    WHERE DTMATRICULA IS NOT NULL
    GROUP BY PERIODO_LETIVO
)
SELECT
    B.*,

    -- 1. Segmento dos 5 Cards da Diretoria
    CASE
        WHEN B.CODCURSO = '018' THEN 'Medicina'
        WHEN B.MODALIDADE = 'Presencial' THEN 'Presencial (s/ Med)'
        WHEN B.MODALIDADE IN ('EaD', 'Semidigital') THEN 'EaD + Semi-Digital'
        WHEN B.MODALIDADE = 'Semipresencial' THEN 'Semi-Presencial'
        ELSE 'Outros'
    END AS SEGMENTO_DIRETORIA,

    -- 2. Divisão Ingressos vs Veteranos (compatível com fMeta)
    CASE
        WHEN B.GRUPO_MATRICULA = 'DP/ADAP' THEN 'DP/ADAP'
        WHEN B.TIPO_MATRICULA = 'Matrícula' THEN 'Ingressos'
        WHEN B.TIPO_MATRICULA IN ('Rematrícula', 'Retomada de Vínculo') THEN 'Veteranos'
        ELSE 'Outros'
    END AS TIPO_ALUNO,

    -- 3. Semana de Campanha: começa no dia 1 (menor DTMATRICULA do PL) e conta até o máximo
    M.DT_INICIO_CAMPANHA,
    CASE
        WHEN B.DTMATRICULA IS NULL THEN NULL
        ELSE (DATEDIFF(DAY, M.DT_INICIO_CAMPANHA, B.DTMATRICULA) / 7) + 1
    END AS SEMANA_CAMPANHA

FROM BASE_C0210 B
LEFT JOIN MIN_DATA_PL M
    ON M.PERIODO_LETIVO = B.PERIODO_LETIVO;


/* ============================================================================
   PARTE 2 (OPCIONAL): GERAR CURVA HISTÓRICA REAL DE INGRESSOS E VETERANOS
   Use esta consulta sobre o histórico do C0210 (ex.: últimos 2 anos fechados)
   para atualizar a aba "02_Curva_Semanal" do Excel com a curva real de
   rematrícula (Veteranos) e captação (Ingressos).
   ============================================================================ */

/*
WITH HIST AS (
    SELECT
        RIGHT(PERIODO_LETIVO, 1) AS SEMESTRE,
        MODALIDADE,
        CODCURSO,
        CURSO,
        CASE
            WHEN GRUPO_MATRICULA = 'DP/ADAP' THEN 'DP/ADAP'
            WHEN TIPO_MATRICULA = 'Matrícula' THEN 'Ingressos'
            ELSE 'Veteranos'
        END AS TIPO_ALUNO,
        (DATEDIFF(DAY, MIN(CAST(DTMATRICULA AS DATE)) OVER (PARTITION BY PERIODO_LETIVO), CAST(DTMATRICULA AS DATE)) / 7) + 1 AS SEMANA_NUM,
        RA
    FROM SUA_QUERY_C0210_HISTORICO
    WHERE DTMATRICULA IS NOT NULL
      AND GRUPO_MATRICULA = 'Regular'
      AND PERIODO_LETIVO IN ('2024/1', '2024/2', '2025/1', '2025/2', '2026/1')
),
POR_SEMANA AS (
    SELECT
        SEMESTRE,
        MODALIDADE,
        CODCURSO,
        CURSO,
        TIPO_ALUNO,
        SEMANA_NUM,
        COUNT(DISTINCT RA) AS QTD_ALUNOS
    FROM HIST
    GROUP BY SEMESTRE, MODALIDADE, CODCURSO, CURSO, TIPO_ALUNO, SEMANA_NUM
)
SELECT
    SEMESTRE,
    MODALIDADE,
    CODCURSO,
    CURSO,
    TIPO_ALUNO,
    SEMANA_NUM,
    QTD_ALUNOS,
    CAST(QTD_ALUNOS AS DECIMAL(18,6))
        / NULLIF(SUM(QTD_ALUNOS) OVER (PARTITION BY SEMESTRE, MODALIDADE, CODCURSO, TIPO_ALUNO), 0) AS PCT_SEMANA
FROM POR_SEMANA
ORDER BY SEMESTRE, TIPO_ALUNO, MODALIDADE, CODCURSO, SEMANA_NUM;
*/
