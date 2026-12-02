WITH cursos_alvo AS (
    -- Filtra os cursos alvo e já conta o total real de atividades publicadas de cada disciplina
    SELECT 
        c.id AS course_id,
        COUNT(DISTINCT a.id) AS total_atividades_curso
    FROM "canvas-database-2"."courses" c
    LEFT JOIN "canvas-database-2"."assignments" a 
        ON c.id = a.context_id 
        AND a.context_type = 'Course' 
        AND a.workflow_state = 'published'
    WHERE c.created_at >= '2026-01-01 00:00:00'
      AND c.workflow_state IN ('available', 'completed')
    GROUP BY c.id
),
matriculas_unicas AS (
    -- Garante grão 1:1 (Curso + Aluno) evitando duplicar métricas se o aluno estiver em 2 sections
    SELECT 
        MAX(e.id) AS enrollment_id,
        e.course_id,
        e.user_id,
        MAX(e.workflow_state) AS status_matricula,
        MIN(e.created_at) AS data_matricula,
        MAX(e.last_activity_at) AS ultimo_acesso_disciplina,
        SUM(COALESCE(TRY_CAST(e.total_activity_time AS DOUBLE), 0)) AS tempo_total_segundos
    FROM "canvas-database-2"."enrollments" e
    INNER JOIN cursos_alvo ca ON e.course_id = ca.course_id
    WHERE e.type = 'StudentEnrollment'
      AND e.workflow_state = 'active'
    GROUP BY e.course_id, e.user_id
),
entregas_aluno AS (
    SELECT 
        a.context_id AS course_id,
        s.user_id,
        COUNT(DISTINCT CASE 
            WHEN (s.submitted_at IS NOT NULL OR s.workflow_state = 'graded') 
                 AND COALESCE(s.excused, false) = false 
            THEN a.id 
        END) AS qtd_atividades_entregues,
        COUNT(DISTINCT CASE 
            WHEN s.excused = true THEN a.id 
        END) AS qtd_atividades_abonadas,
        -- Usa a flag nativa s.late (que respeita prazos individuais) ou fallback da comparação de datas
		COUNT(DISTINCT CASE 
            WHEN s.submitted_at IS NOT NULL 
                 AND a.due_at IS NOT NULL 
                 AND from_iso8601_timestamp(CAST(s.submitted_at AS VARCHAR)) > from_iso8601_timestamp(CAST(a.due_at AS VARCHAR))
            THEN a.id 
        END) AS qtd_entregas_atrasadas,
        ROUND(AVG(TRY_CAST(s.score AS DOUBLE)), 2) AS media_notas_atividades,
        MAX(s.submitted_at) AS data_ultima_entrega
    FROM "canvas-database-2"."assignments" a
    INNER JOIN cursos_alvo ca ON a.context_id = ca.course_id
    INNER JOIN "canvas-database-2"."submissions" s ON a.id = s.assignment_id
    WHERE a.context_type = 'Course'
      AND a.workflow_state = 'published'
      AND s.workflow_state != 'deleted'
    GROUP BY a.context_id, s.user_id
),
foruns_aluno AS (
    SELECT 
        dt.context_id AS course_id,
        de.user_id,
        COUNT(de.id) AS qtd_posts_forum,
        MAX(de.created_at) AS ultima_interacao_forum
    FROM "canvas-database-2"."discussion_entries" de
    INNER JOIN "canvas-database-2"."discussion_topics" dt ON de.discussion_topic_id = dt.id
    INNER JOIN cursos_alvo ca ON dt.context_id = ca.course_id
    WHERE dt.context_type = 'Course'
      AND dt.workflow_state = 'active'
      AND de.workflow_state = 'active'
    GROUP BY dt.context_id, de.user_id
)
SELECT 
    m.enrollment_id,
    m.course_id,
    m.user_id,
    m.status_matricula,
    m.data_matricula,
    m.ultimo_acesso_disciplina,
    CASE 
        WHEN m.ultimo_acesso_disciplina IS NULL THEN 1 
        ELSE 0 
    END AS flag_nunca_acessou,
    ROUND(m.tempo_total_segundos / 3600.0, 2) AS horas_totais_estudo,
    ca.total_atividades_curso AS total_atividades_previstas,
    COALESCE(ent.qtd_atividades_entregues, 0) AS qtd_atividades_entregues,
    COALESCE(ent.qtd_entregas_atrasadas, 0) AS qtd_entregas_atrasadas,
    -- Atividades pendentes reais (previstas da disciplina menos entregues e abonadas)
    GREATEST(
        ca.total_atividades_curso 
        - COALESCE(ent.qtd_atividades_entregues, 0) 
        - COALESCE(ent.qtd_atividades_abonadas, 0), 
        0
    ) AS qtd_atividades_pendentes,
    ent.media_notas_atividades,
    ent.data_ultima_entrega,
    COALESCE(f.qtd_posts_forum, 0) AS qtd_participacoes_forum,
    f.ultima_interacao_forum
FROM matriculas_unicas m
INNER JOIN cursos_alvo ca 
    ON m.course_id = ca.course_id
LEFT JOIN entregas_aluno ent 
    ON m.course_id = ent.course_id AND CAST(m.user_id AS VARCHAR) = CAST(ent.user_id AS VARCHAR)
LEFT JOIN foruns_aluno f 
    ON m.course_id = f.course_id AND CAST(m.user_id AS VARCHAR) = CAST(f.user_id AS VARCHAR);