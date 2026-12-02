WITH cursos_alvo AS (
    SELECT id AS course_id
    FROM "canvas-database-2"."courses"
    WHERE created_at >= '2026-01-01 00:00:00'
      AND workflow_state IN ('available', 'completed')
)
SELECT 
    CAST(w.course_id AS BIGINT) AS course_id,
    CAST(w.user_id AS BIGINT) AS user_id,
    -- Converte a string ISO 8601 corretamente e ajusta para o fuso de Bras�lia
    CAST(AT_TIMEZONE(from_iso8601_timestamp(w."timestamp"), 'America/Sao_Paulo') AS DATE) AS data_acesso,
    COUNT(*) AS qtd_interacoes
FROM "canvas-database-2"."web_logs" w
INNER JOIN cursos_alvo ca 
    ON CAST(w.course_id AS BIGINT) = ca.course_id
WHERE w."timestamp" >= CAST(current_date - interval '12' day AS VARCHAR)
  AND w.course_id IS NOT NULL 
  AND w.user_id IS NOT NULL
GROUP BY 
    CAST(w.course_id AS BIGINT),
    CAST(w.user_id AS BIGINT),
    CAST(AT_TIMEZONE(from_iso8601_timestamp(w."timestamp"), 'America/Sao_Paulo') AS DATE);