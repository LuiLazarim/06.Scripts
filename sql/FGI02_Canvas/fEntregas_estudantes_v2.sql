WITH cursos_alvo AS (
    SELECT id AS course_id
    FROM "canvas-database-2"."courses"
    WHERE created_at >= '2026-01-01 00:00:00'
      AND workflow_state IN ('available', 'completed')
),
alunos_ativos AS (
    -- Evita trazer submissões órfãs de alunos que trancaram/saíram da disciplina
    SELECT DISTINCT course_id, user_id
    FROM "canvas-database-2"."enrollments"
    WHERE type = 'StudentEnrollment'
      AND workflow_state = 'active'
)
SELECT 
    s.id AS submission_id,
    a.context_id AS course_id,
    s.user_id,
    a.id AS assignment_id,
    a.title AS nome_atividade,
    CASE 
        WHEN TRY_CAST(a.points_possible AS DOUBLE) = 0.0 
             OR LOWER(a.title) LIKE '%revisão%' 
             OR LOWER(a.title) LIKE '%diagnóstica%' 
            THEN 'Não Compõe Média / Diagnóstica'
        WHEN TRY_CAST(a.points_possible AS DOUBLE) = 6.0 
             OR LOWER(a.title) LIKE '%ao2%' 
             OR LOWER(a.title) LIKE '%prova oficial%' 
            THEN 'Avaliação Oficial (AO2)'
        WHEN TRY_CAST(a.points_possible AS DOUBLE) = 1.0 
             OR (LOWER(a.title) LIKE '%atividade%' AND TRY_CAST(a.points_possible AS DOUBLE) > 0.0 AND NOT a.points_possible IS NULL)
            THEN 'Atividade Contínua (1 Pt)'
        ELSE 'Outros / Personalizado'
    END AS categoria_atividade_erp,
    TRY_CAST(a.points_possible AS DOUBLE) AS pontos_possiveis,
    TRY_CAST(s.score AS DOUBLE) AS nota_tirada,
    CASE 
        WHEN TRY_CAST(a.points_possible AS DOUBLE) > 0 AND s.score IS NOT NULL 
        THEN ROUND((TRY_CAST(s.score AS DOUBLE) / TRY_CAST(a.points_possible AS DOUBLE)) * 100, 2)
        ELSE NULL 
    END AS percentual_aproveitamento,
    s.workflow_state AS status_correcao,
    -- Substituição do s.late pela comparação matemática de datas protegida
    CASE 
        WHEN s.submitted_at IS NOT NULL 
             AND a.due_at IS NOT NULL 
             AND from_iso8601_timestamp(CAST(s.submitted_at AS VARCHAR)) > from_iso8601_timestamp(CAST(a.due_at AS VARCHAR)) 
        THEN 'Sim'
        ELSE 'Não'
    END AS entregue_com_atraso,
    -- Só é pendente se não entregou, não foi avaliado direto e não foi abonado
    CASE 
        WHEN s.submitted_at IS NULL AND s.workflow_state != 'graded' AND COALESCE(s.excused, false) = false THEN 'Sim'
        ELSE 'Não'
    END AS nao_entregue_pendente,
    -- Identifica a fila de trabalho do professor (entregue pelo aluno, mas ainda sem nota)
    CASE 
        WHEN s.workflow_state = 'submitted' OR s.workflow_state = 'pending_review' THEN 1
        ELSE 0
    END AS flag_aguardando_correcao_docente,
    a.due_at AS prazo_da_atividade,
    s.submitted_at AS data_entrega,
    s.graded_at AS data_correcao
FROM "canvas-database-2"."submissions" s
INNER JOIN "canvas-database-2"."assignments" a 
    ON s.assignment_id = a.id
INNER JOIN cursos_alvo ca 
    ON a.context_id = ca.course_id
INNER JOIN alunos_ativos aa 
    ON a.context_id = aa.course_id AND s.user_id = aa.user_id
WHERE a.context_type = 'Course'
  AND s.workflow_state <> 'deleted'
  AND a.workflow_state = 'published';