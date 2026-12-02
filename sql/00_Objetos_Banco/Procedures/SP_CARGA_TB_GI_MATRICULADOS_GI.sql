USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC SP_HELPTEXT SP_CARGA_TB_GI_MATRICULADOS_GI

CREATE OR ALTER PROCEDURE SP_CARGA_TB_GI_MATRICULADOS_GI AS    
BEGIN    
    SET NOCOUNT ON;    
    
    BEGIN TRY    
    
        -- 1. Limpa a tabela    
        DELETE FROM TB_GI_MATRICULADOS_GI;    
    
        -- 2. Insere os novos dados    
        WITH UltimoPeriodo AS (    
            SELECT     
                RA,     
                PERIODO,    
                ROW_NUMBER() OVER (PARTITION BY RA ORDER BY IDPERLET DESC) as RN    
            FROM TB_BI_MATRICULAS_FAM_GI WITH (NOLOCK)    
        )    
        INSERT INTO TB_GI_MATRICULADOS_GI (    
            curso,    
            TIPO_CURSO,    
            NOVO,    
            RA,    
            Inscricao,    
            CPF,    
            PERIODO,    
            codperlet,    
            STATUS,    
            tipomatricula,    
            DATAMAT,    
            DATAINS,    
            DATAMATS,    
            IDCONSULTOR,    
            CONSULTORORIGEM,    
            IDHABILITACAOFILIAL    
        )    
        SELECT DISTINCT    
            a.curso,    
            CASE     
                WHEN a.tipo_curso = 'Educação a Distância' THEN 'EAD'    
                WHEN a.tipo_curso = 'Ensino Superior' THEN 'PRESENCIAL'    
                WHEN a.tipo_curso = 'Pós Graduação EAD/SEMI' THEN 'PÓS'    
                WHEN a.tipo_curso = 'Semipresencial' THEN 'Semipresencial'    
                WHEN a.tipo_curso = 'Semidigital EAD' THEN 'Semidigital EAD'    
                ELSE 'SEMI'     
            END AS TIPO_CURSO,    
            'CALOURO' AS NOVO,    
            a.RA,    
            i.CODPSINSCRICAO,    
            m.CPF,    
            up.PERIODO,    
            a.codperlet,    
            CASE     
                WHEN m.STATUS LIKE '%Transf%' THEN 'Matriculado'     
                ELSE m.STATUS     
            END AS STATUS,    
            m.tipomatricula,    
            CONVERT(DATE, a.DATA_MATRICULA, 103),    
            CONVERT(DATE, i.reccreatedon, 103),    
            SUBSTRING(CAST(up.PERIODO AS VARCHAR(250)), 8, 4),    
            CASE     
                WHEN m.tipomatricula = 'Retomada de Vínculo' THEN ' '     
                ELSE i.IDCONSULTOR     
            END,    
            pslead.CONSULTORORIGEM,    
            m.IDHABILITACAOFILIAL    
        FROM TB_GI_NOVO_FAM_MATRICULAS a WITH (NOLOCK)    
    
        INNER JOIN TB_BI_MATRICULAS_FAM_GI m WITH (NOLOCK)     
            ON m.ra = a.ra COLLATE Latin1_General_CI_AS     
            AND a.IDPERLET = m.IDPERLET     
            AND a.CURSO = m.CURSO COLLATE Latin1_General_CI_AS    
    
        LEFT JOIN UltimoPeriodo up     
            ON up.RA = m.ra AND up.RN = 1    
    
        LEFT JOIN dbpsfam..PSPESSOA p WITH (NOLOCK)     
            ON p.CPF = m.CPF COLLATE Latin1_General_CI_AS    
    
        LEFT JOIN dbpsfam..PSINSCRICAO i WITH (NOLOCK)     
            ON i.CODPSPESSOA = p.CODPSPESSOA     
            AND i.IDPERLET = a.IDPERLET     
            AND i.ra = m.ra COLLATE SQL_Latin1_General_CP1_CI_AI    
            AND i.codcurso = m.CODCURSO COLLATE SQL_Latin1_General_CP1_CI_AI    
    
        LEFT JOIN dbpsfam..PSLEAD pslead WITH (NOLOCK)     
            ON pslead.CODPSINSCRICAO = i.CODPSINSCRICAO     
    
        LEFT JOIN dbpsfam..PSPESSOA pspessoa WITH (NOLOCK)     
            ON pspessoa.CODPSPESSOA = i.CODPSPESSOA     
            AND pspessoa.CODCOLIGADA = i.CODCOLIGADA    
    
        LEFT JOIN DBPSFAM..PSINSTITUICAOENSINOMEDIO WITH (NOLOCK)     
            ON PSINSTITUICAOENSINOMEDIO.CODPSUSUARIO = PSPESSOA.CODPSUSUARIO    
    
        WHERE a.IDPERLET IN (490,491,492,494,495,496,493,502,503,505,504,514,515,516,517,521,523,527, 552, 553, 554, 555, 556)  
        AND (    
            m.STATUS IN (    
                'matrículado','matriculado',     
                'Pré matriculado',     
                'Pré matriculado (menores)',    
                'Cancelado',    
                'Semipresencial',    
                'Semidigital EAD'    
            )     
            OR m.STATUS LIKE '%Transf%'    
        )    
    AND m.tipomatricula IN (    
            'Matricula',    
            'retomada de vinculo',    
            'Matrícula',    
            'retomada de vínculo'    
        )    
        AND (    
            (m.CODTIPOMAT IN (1,25) AND m.tipo_curso = 'Ensino Superior') OR    
            (m.CODTIPOMAT IN (8,9,10,11,13,24) AND m.tipo_curso = 'Educação a Distância') OR    
            (m.CODTIPOMAT IN (37) AND m.tipo_curso = 'Semipresencial') OR    
            (m.CODTIPOMAT IN (19,26) AND m.tipo_curso = 'Semidigital EAD')    
        );    
    
    END TRY    
    BEGIN CATCH    
        -- Tratamento de erro    
        SELECT     
            ERROR_NUMBER() AS ERRO_NUMERO,    
            ERROR_MESSAGE() AS ERRO_MENSAGEM;    
    END CATCH    
    
END;    
  