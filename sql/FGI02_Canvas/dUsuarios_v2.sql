WITH login_unico AS (
    SELECT 
        user_id,
        sis_user_id AS ra_ou_matricula_erp,
        unique_id AS login_usuario,
        last_login_at AS ultimo_login_geral_ava,
        current_login_at AS login_atual_ava,
        ROW_NUMBER() OVER (
            PARTITION BY user_id 
            ORDER BY last_login_at DESC NULLS LAST, updated_at DESC
        ) AS rn
    FROM "canvas-database-2"."pseudonyms"
    WHERE workflow_state = 'active'
      AND sis_user_id IS NOT NULL
      AND TRIM(sis_user_id) != ''
)
SELECT 
    u.id AS user_id,
    u.name AS nome_completo,
    u.sortable_name AS nome_ordenavel,
    l.ra_ou_matricula_erp,
    l.login_usuario,
    l.ultimo_login_geral_ava,
    l.login_atual_ava
FROM "canvas-database-2"."users" u
INNER JOIN login_unico l 
    ON u.id = l.user_id AND l.rn = 1
WHERE u.workflow_state IN ('registered', 'pre_registered')