WITH atividades_curso AS (
    SELECT 
        context_id AS course_id,
        COUNT(id) AS qtd_atividades_criadas,
        MAX(updated_at) AS ultima_atualizacao_atividade
    FROM "canvas-database-2"."assignments"
    WHERE context_type = 'Course'
      AND workflow_state = 'published'
    GROUP BY context_id
),
cursos_unicos AS (
    SELECT *, 
           ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC) AS rn
    FROM "canvas-database-2"."courses"
    WHERE workflow_state IN ('available', 'completed')
      AND created_at >= '2026-01-01 00:00:00' 
),
periodos_unicos AS (
    SELECT id, name, start_at, end_at, 
           ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC) AS rn
    FROM "canvas-database-2"."enrollment_terms"
),
contas_unicas AS (
    SELECT id, name, 
           ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC) AS rn
    FROM "canvas-database-2"."accounts"
)
SELECT 
    c.id AS course_id,
    c.name AS nome_disciplina,
    CASE 
        WHEN LOWER(c.name) LIKE '%projeto interdisciplinar%' THEN 'PI'
        WHEN LOWER(c.name) LIKE '%est_gio%' OR LOWER(c.name) LIKE '%pr_ticas jur_dicas%' THEN 'Estágio'
        WHEN LOWER(c.name) LIKE '%trabalho de conclus_o%' OR LOWER(c.name) LIKE '%projeto final%' OR LOWER(c.name) LIKE '%tcc%' THEN 'TCC'   
        WHEN LOWER(c.name) LIKE '%adap%' OR LOWER(c.name) LIKE '%dp%' THEN 'DP/ADAP'
        WHEN LOWER(c.name) LIKE '%core curriculum%' OR LOWER(c.name) LIKE '%libras%' THEN 'Core Curriculum'
        WHEN LOWER(c.name) LIKE '%capacita fam%' OR LOWER(c.name) LIKE '%curso livre%' OR LOWER(c.name) LIKE '%start fam%' OR LOWER(c.name) LIKE '%rally%' THEN 'Cursos Livres'
        ELSE 'Regular'
    END AS classificacao_disciplina,
    c.course_code AS sigla_disciplina,
    c.sis_source_id AS codigo_turma_erp,
    c.enrollment_term_id AS periodo_letivo_id,
    t.name AS nome_periodo_letivo,
    a.name AS unidade_ou_curso_pai,
    c.workflow_state AS status_disciplina,
    c.created_at AS data_criacao_disciplina,
    c.updated_at AS ultima_atualizacao_disciplina,
    COALESCE(c.start_at, t.start_at) AS data_inicio,
    COALESCE(c.conclude_at, t.end_at) AS data_fim,
    COALESCE(ac.qtd_atividades_criadas, 0) AS qtd_atividades_no_curso,
    ac.ultima_atualizacao_atividade
FROM cursos_unicos c
LEFT JOIN atividades_curso ac 
    ON c.id = ac.course_id
LEFT JOIN periodos_unicos t 
    ON c.enrollment_term_id = t.id AND t.rn = 1
LEFT JOIN contas_unicas a 
    ON c.account_id = a.id AND a.rn = 1
WHERE c.rn = 1;