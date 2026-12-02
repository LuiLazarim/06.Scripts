SELECT * FROM OPENQUERY([DTOTVS02],'
	SELECT * FROM TABELA
')

SELECT * FROM OPENQUERY ([DTOTVS02],'
	SELECT * FROM GLINKSREL AS G
	WHERE G.MASTERTABLE LIKE ''%TABELA%''
')

SELECT * FROM GLINKSREL AS G
	WHERE G.MASTERTABLE LIKE '%TABELA%'

SELECT 
    OBJECT_NAME(object_id) AS ProcedureName,
    definition
FROM sys.sql_modules
WHERE 
	definition LIKE '%TB_BI_MATRICULAS_FAM_GI%'
	AND OBJECTPROPERTY(object_id, 'IsProcedure') = 1;

SELECT * FROM OPENQUERY ([DTOTVS01],'
	SELECT 
		cols.TABLE_NAME AS [Tabela Origem],
		cols.COLUMN_NAME AS [Coluna],
		cols.DATA_TYPE AS [Tipo],
		fk_tab.name AS [Tabela Destino (Referenciada)],
		fk_col.name AS [Coluna Destino (PK)]
	FROM INFORMATION_SCHEMA.COLUMNS cols
	LEFT JOIN sys.foreign_key_columns fkc 
		ON fkc.parent_object_id = OBJECT_ID(cols.TABLE_SCHEMA + ''.'' + cols.TABLE_NAME)
		AND fkc.parent_column_id = COLUMNPROPERTY(OBJECT_ID(cols.TABLE_SCHEMA + ''.'' + cols.TABLE_NAME), cols.COLUMN_NAME, ''ColumnId'')
	LEFT JOIN sys.tables fk_tab 
		ON fkc.referenced_object_id = fk_tab.object_id
	LEFT JOIN sys.columns fk_col 
		ON fkc.referenced_object_id = fk_col.object_id 
		AND fkc.referenced_column_id = fk_col.column_id
	WHERE cols.TABLE_NAME = ''TABELA''
	ORDER BY cols.TABLE_NAME, cols.ORDINAL_POSITION;
')

SELECT * FROM OPENQUERY([DTOTVS02], '
    SELECT definition 
    FROM sys.all_sql_modules 
    WHERE object_id = OBJECT_ID(''VIEW'')
')


SELECT * FROM DTOTVS02.CKGWZO_170332_RM_PD.DBO.TABELA AS TB;