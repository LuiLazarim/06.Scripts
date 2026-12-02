SELECT * FROM OPENQUERY([DTOTVS02], '
    SELECT definition 
    FROM sys.all_sql_modules 
    WHERE 
		object_id = OBJECT_ID(''VW_INTEGRA_FIN_SF'')
		OR object_id = OBJECT_ID(''VW_SF_ACADEMICO'')
		OR object_id = OBJECT_ID(''VW_SF_ACCOUNT_CTE'')
		OR object_id = OBJECT_ID(''VW_SF_CONTACT'')
')
