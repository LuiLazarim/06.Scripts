WITH vinculo_docente_unico AS (
    -- Garante grão 1:1 (Curso + Docente) mesmo se o professor estiver em múltiplas turmas/sections
    SELECT 
        e.course_id,
        e.user_id,
        MAX(e.workflow_state) AS status_vinculo_docente,
        MAX(e.last_activity_at) AS ultimo_acesso_disciplina,
        SUM(COALESCE(TRY_CAST(e.total_activity_time AS DOUBLE), 0)) AS tempo_total_segundos
    FROM "canvas-database-2"."enrollments" e
    INNER JOIN "canvas-database-2"."courses" c 
        ON e.course_id = c.id
    WHERE e.type = 'TeacherEnrollment'
      AND e.workflow_state = 'active'
      AND c.workflow_state IN ('available', 'completed')
      AND c.created_at >= '2026-01-01 00:00:00'
    GROUP BY e.course_id, e.user_id
),
materiais_curso AS (
    SELECT 
        context_id AS course_id,
        user_id,
        COUNT(id) AS qtd_arquivos_disponibilizados,
        MAX(created_at) AS ultimo_upload_material
    FROM "canvas-database-2"."attachments"
    WHERE context_type = 'Course'
      AND file_state = 'available'
      AND user_id IS NOT NULL
    GROUP BY context_id, user_id
),
avisos_docente AS (
    SELECT 
        context_id AS course_id,
        user_id,
        COUNT(id) AS qtd_avisos_e_topicos_criados,
        COUNT(CASE WHEN type = 'Announcement' THEN id END) AS qtd_apenas_avisos,
        COUNT(CASE WHEN type != 'Announcement' OR type IS NULL THEN id END) AS qtd_apenas_foruns,
        MAX(created_at) AS ultimo_aviso_postado
    FROM "canvas-database-2"."discussion_topics"
    WHERE context_type = 'Course'
      AND workflow_state = 'active'
      AND user_id IS NOT NULL
    GROUP BY context_id, user_id
),
correcoes_docente AS (
    SELECT 
        a.context_id AS course_id,
        CAST(s.grader_id AS VARCHAR) AS user_id,
        COUNT(s.id) AS qtd_atividades_corrigidas,
        MAX(s.graded_at) AS ultima_correcao_realizada,
        ROUND(AVG(
            CASE 
                WHEN s.submitted_at IS NOT NULL AND s.graded_at >= s.submitted_at 
                THEN date_diff(
                    'hour', 
                    from_iso8601_timestamp(CAST(s.submitted_at AS VARCHAR)), 
                    from_iso8601_timestamp(CAST(s.graded_at AS VARCHAR))
                ) / 24.0 
            END
        ), 1) AS media_dias_para_corrigir
    FROM "canvas-database-2"."submissions" s
    INNER JOIN "canvas-database-2"."assignments" a 
        ON s.assignment_id = a.id
    WHERE a.context_type = 'Course'
      AND s.grader_id IS NOT NULL 
      AND TRY_CAST(s.grader_id AS BIGINT) > 0 
      AND s.workflow_state = 'graded'
    GROUP BY a.context_id, CAST(s.grader_id AS VARCHAR)
)
SELECT 
    v.course_id,
    v.user_id,
    v.status_vinculo_docente,
    v.ultimo_acesso_disciplina,
    ROUND(v.tempo_total_segundos / 3600.0, 2) AS horas_totais_na_disciplina,
    COALESCE(m.qtd_arquivos_disponibilizados, 0) AS qtd_arquivos_do_docente,
    m.ultimo_upload_material,
    COALESCE(av.qtd_avisos_e_topicos_criados, 0) AS qtd_avisos_e_foruns_totais,
    COALESCE(av.qtd_apenas_avisos, 0) AS qtd_avisos_mural,
    COALESCE(av.qtd_apenas_foruns, 0) AS qtd_foruns_discussao,
    av.ultimo_aviso_postado,
    COALESCE(cor.qtd_atividades_corrigidas, 0) AS qtd_correcoes_feitas_pelo_docente,
    cor.ultima_correcao_realizada,
    cor.media_dias_para_corrigir
FROM vinculo_docente_unico v
LEFT JOIN materiais_curso m 
    ON v.course_id = m.course_id AND CAST(v.user_id AS VARCHAR) = CAST(m.user_id AS VARCHAR)
LEFT JOIN avisos_docente av 
    ON v.course_id = av.course_id AND CAST(v.user_id AS VARCHAR) = CAST(av.user_id AS VARCHAR)
LEFT JOIN correcoes_docente cor 
    ON v.course_id = cor.course_id AND CAST(v.user_id AS VARCHAR) = cor.user_id;