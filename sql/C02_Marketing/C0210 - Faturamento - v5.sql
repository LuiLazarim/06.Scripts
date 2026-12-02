USE DB_INFO_GERENCIAIS_FAM;
GO

EXEC SP_GI_ATUALIZA_INPORT_TV

BEGIN
WITH cte_origem_rm AS (
    SELECT * FROM OPENQUERY([DTOTVS02], '
        SELECT 
            SCONTRATO.RA AS [RA ALUNO],
            SBOLSAALUNO.idbolsaaluno,
            SBOLSAALUNO.idperlet,
            SMATRICPL.IDHABILITACAOFILIAL,
            FLAN.IDLAN,
            G.VALOR AS [VALOR DA MENSALIDADE (Preço de Balcao)],
            SBOLSAALUNO.PARCELAINICIAL,
            SBOLSAALUNO.PARCELAFINAL,
            (SBOLSAALUNO.PARCELAFINAL - SBOLSAALUNO.PARCELAINICIAL) + 1 AS [PARCELAS PLANO],
            CASE 
                WHEN ROW_NUMBER() OVER(PARTITION BY SCONTRATO.RA, SMATRICPL.IDHABILITACAOFILIAL, SBOLSAALUNO.PARCELAINICIAL, SBOLSAALUNO.PARCELAFINAL, FLAN.IDLAN ORDER BY FLAN.IDLAN) = 2 
                THEN 0.0000 ELSE FLAN.VALORBAIXADO END AS VALORBAIXADO,
            FLAN.STATUSLAN,
            SBOLSAALUNO.ATIVA,
            SBOLSAALUNO.DESCONTO AS [DESCONTO e BOLSA],
            CASE 
                WHEN SBOLSA.NOME IN (''FAM - CONVENÇÃO COLETIVA'',''PROUNI'',''CONTRAPARTIDA FAM'') THEN ''bolsa 100%''
                WHEN SBOLSA.NOME IN (''Matrícula R$ 99,00'',''Mensalidade R$ 99,00'',''Matrícula R$ 79,00'',''Matrícula'') THEN ''Mensalidade 99''
                WHEN SBOLSA.NOME IN (''DISPENSA DE DISCIPLINA'',''ANTECIPAÇÃO SEMESTRAL'') THEN ''DISPENSA DE DISCIPLINA''
                WHEN SBOLSA.NOME IN (''Isenção de Matrícula'',''ISENÇÃO REABERTURA DE MATRÍCULA '') THEN ''Isento MATRICULA''
                WHEN SBOLSA.NOME IN (''Isenção de Mensalidade'') THEN ''Isento MENSALIDADE''
                ELSE ''OUTRAS BOLSAS''
            END AS [RESUMO_PLANOS]
        FROM SCONTRATO WITH (NOLOCK)
        INNER JOIN SBOLSAALUNO WITH (NOLOCK) ON SBOLSAALUNO.RA = SCONTRATO.RA AND SBOLSAALUNO.IDPERLET = SCONTRATO.IDPERLET AND SBOLSAALUNO.CODCONTRATO = SCONTRATO.CODCONTRATO
        INNER JOIN SBOLSA WITH (NOLOCK) ON SBOLSA.CODBOLSA = SBOLSAALUNO.CODBOLSA
        LEFT JOIN SPARCPLANO G WITH (NOLOCK) ON G.CODPLANOPGTO = SCONTRATO.CODPLANOPGTO AND G.IDPERLET = SCONTRATO.IDPERLET
        INNER JOIN SPARCELA WITH (NOLOCK) ON SCONTRATO.RA = SPARCELA.RA AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET AND SPARCELA.PARCELA = G.PARCELA AND SPARCELA.CODSERVICO = SBOLSAALUNO.CODSERVICO
        LEFT JOIN SLAN WITH (NOLOCK) ON SPARCELA.IDPARCELA = SLAN.IDPARCELA
        LEFT JOIN FLAN WITH (NOLOCK) ON SLAN.IDLAN = FLAN.IDLAN
        LEFT JOIN SMATRICPL WITH (NOLOCK) ON SCONTRATO.RA = SMATRICPL.RA AND SCONTRATO.IDPERLET = SMATRICPL.IDPERLET
        LEFT JOIN SPLETIVO WITH (NOLOCK) ON SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA AND SPLETIVO.IDPERLET = SMATRICPL.IDPERLET 
        WHERE SPARCELA.TIPOPARCELA = ''P'' AND SBOLSA.TIPODESC = ''P'' AND FLAN.VALORBAIXADO IS NOT NULL
        AND SPLETIVO.CODPERLET IN (''2026/2'',''E2026/2'',''S2026/2'',''SP2026/2'')
    ')
),
cte_lead_unico AS (
    SELECT RA, IDPERLET, CONSULTORORIGEM FROM (
        SELECT i.RA, i.IDPERLET, l.CONSULTORORIGEM,
               ROW_NUMBER() OVER(PARTITION BY i.RA, i.IDPERLET ORDER BY i.CODPSINSCRICAO DESC) as RN_LEAD
        FROM DBPSFAM..PSINSCRICAO i WITH (NOLOCK)
        INNER JOIN DBPSFAM..PSLEAD l WITH (NOLOCK) ON l.CODPSINSCRICAO = i.CODPSINSCRICAO
    ) t WHERE RN_LEAD = 1
),
cte_matriculas_base AS (
    SELECT 
        M.RA AS [RA ALUNO], M.DTMATRICULA, M.TIPOMATRICULA, M.CODPERLET,
        M.IDPERLET, M.MODALIDADE_CURSO AS HABILITACAO, M.CODCURSO, M.CURSO AS [CURSO ALUNO], M.TURNO, M.IDHABILITACAOFILIAL, 
        M.STATUS AS [STATUS MATRICULA], M.TIPO_CURSO, M.CODFILIAL, R.IDLAN,
        R.[VALOR DA MENSALIDADE (Preço de Balcao)], R.[PARCELAS PLANO], R.VALORBAIXADO, 
        R.[RESUMO_PLANOS], R.[DESCONTO e BOLSA], R.ATIVA, M.BOLSAATIVA AS [STATUS BOLSA BI],
        ROW_NUMBER() OVER(PARTITION BY M.RA, M.CURSO, M.IDPERLET, R.[RESUMO_PLANOS], R.IDLAN ORDER BY R.PARCELAINICIAL) AS ORDEM_PLANOS
    FROM cte_origem_rm R
    INNER JOIN TB_BI_MATRICULAS M WITH (NOLOCK) ON M.RA collate Latin1_General_CI_AS = R.[RA ALUNO] 
        AND M.IDPERLET = R.IDPERLET AND M.IDHABILITACAOFILIAL = R.IDHABILITACAOFILIAL AND M.idbolsaaluno = R.idbolsaaluno
    WHERE M.CODPERLET IN ('2026/2','E2026/2','S2026/2','SP2026/2')
      AND M.STATUS IN ('pré matriculado','Matriculado','Matrícula Trancada','Cancelado','Transf. de Modalidade','Transf. de Curso','Transf. de Turno','Transf. de Matriz','Transf. de Campus/Unidade','Transf. Interna','Pré Matriculado (Menores)','Pré Matriculado')
      AND M.TIPOMATRICULA IN ('Matrícula','Retomada de vinculo','Retomada de Vínculo','Matricula','Rematricula','Rematrícula')
),
cte_pivoted AS (
    SELECT 
        [RA ALUNO], DTMATRICULA, TIPOMATRICULA, CODPERLET, IDPERLET, 
        HABILITACAO, CODCURSO, [CURSO ALUNO], TURNO, IDHABILITACAOFILIAL, [STATUS MATRICULA], TIPO_CURSO,
        ATIVA, [VALOR DA MENSALIDADE (Preço de Balcao)], CODFILIAL, [PARCELAS PLANO], [STATUS BOLSA BI],
        IDLAN, VALORBAIXADO,
        ISNULL([bolsa 100%], 0) AS [bolsa 100%],
        ISNULL([DISPENSA DE DISCIPLINA], 0) AS [DISPENSA DE DISCIPLINA],
        ISNULL([Mensalidade 99], 0) AS [Mensalidade 99],
        ISNULL([OUTRAS BOLSAS], 0) AS [OUTRAS BOLSAS],
        ISNULL([Isento MATRICULA], 0) AS [Isento MATRICULA],
        ISNULL([Isento MENSALIDADE], 0) AS [Isento MENSALIDADE]
    FROM (
        SELECT * FROM cte_matriculas_base WHERE ORDEM_PLANOS = 1
    ) AS src
    PIVOT (AVG([DESCONTO e BOLSA]) FOR [RESUMO_PLANOS] IN ([bolsa 100%], [DISPENSA DE DISCIPLINA], [Mensalidade 99], [OUTRAS BOLSAS], [Isento MATRICULA], [Isento MENSALIDADE])) pvt
),
cte_agrupado AS (
    SELECT 
        p.[RA ALUNO], p.DTMATRICULA, 
        CASE 
            WHEN p.CODFILIAL = 1 AND p.TIPO_CURSO LIKE '%Educa%' THEN 'EaD' 
            WHEN p.CODFILIAL = 1 AND p.TIPO_CURSO LIKE '%Semipresencial%' THEN 'Paulista' 
			WHEN p.CODFILIAL = 51 AND p.TIPO_CURSO LIKE '%Semipresencial%' THEN 'Mooca' 
            WHEN p.CODFILIAL = 1 AND p.TIPO_CURSO LIKE '%Superior%' THEN 'Paulista' 
			WHEN p.CODFILIAL = 51 AND p.TIPO_CURSO LIKE '%Superior%' THEN 'Mooca' 
            ELSE NULL 
		END AS UNIDADE,
        p.ATIVA AS [STATUS DA BOLSA ATIVA OU INATIVA],
        p.TIPOMATRICULA, p.CODPERLET AS [PERIODO ALUNO], p.IDPERLET, p.HABILITACAO, p.CODCURSO, p.[CURSO ALUNO], p.TURNO,
        p.IDHABILITACAOFILIAL, p.[STATUS MATRICULA], p.TIPO_CURSO, p.[VALOR DA MENSALIDADE (Preço de Balcao)],
        AVG(p.[bolsa 100%]) AS [bolsa 100%],
        AVG(p.[DISPENSA DE DISCIPLINA]) AS [DISPENSA DE DISCIPLINA],
        AVG(p.[Mensalidade 99]) AS [Mensalidade 99],
        AVG(p.[OUTRAS BOLSAS]) AS [OUTRAS BOLSAS],
        AVG(p.[Isento MATRICULA]) AS [Isento MATRICULA],
        AVG(p.[Isento MENSALIDADE]) AS [Isento MENSALIDADE],
        COUNT(DISTINCT p.IDLAN) AS [PARCELAS PAGAMENTO],
        MAX(p.[PARCELAS PLANO]) AS [PARCELAS PLANO],
        SUM(p.VALORBAIXADO) AS VALORBAIXADO,
        CASE WHEN L.CONSULTORORIGEM LIKE '%PROGRAMA-PARCEIRO%' THEN 'Parceiro' ELSE L.CONSULTORORIGEM END AS PARCEIRO_N_PARCEIRO
    FROM cte_pivoted p
    LEFT JOIN cte_lead_unico L ON L.RA collate Latin1_General_CI_AS = p.[RA ALUNO] AND L.IDPERLET = p.IDPERLET
    GROUP BY 
        p.[RA ALUNO], p.DTMATRICULA, p.CODFILIAL, p.TIPO_CURSO, p.ATIVA, p.TIPOMATRICULA, p.CODPERLET, p.IDPERLET, 
        p.HABILITACAO, p.CODCURSO, p.[CURSO ALUNO], p.TURNO, p.IDHABILITACAOFILIAL, p.[STATUS MATRICULA], p.[VALOR DA MENSALIDADE (Preço de Balcao)],
        L.CONSULTORORIGEM
),
cte_estimativa_base AS (
    SELECT *,
    iif([STATUS MATRICULA] in('Transf. de Modalidade','MATRICULADO','Transf. de Curso') and [STATUS DA BOLSA ATIVA OU INATIVA]='N',
        iif(cast(isnull([bolsa 100%],0.0) as decimal(12,2))>0,0,
            iif(VALORBAIXADO > 0 ,
                ((((VALORBAIXADO)))),

                iif(cast(isnull([Isento MATRICULA],0.0) as decimal)>0,

                    (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal)-(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal)*    (isnull([OUTRAS BOLSAS],0.0)/100)))-((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal)-(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [PARCELAS PAGAMENTO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),

                    iif(isnull([Isento MENSALIDADE],0.0) is null and [Isento MATRICULA]>0 and [Mensalidade 99]>0,
                        (((([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS])))*[PARCELAS PAGAMENTO]))+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
                        iif(cast(isnull([Mensalidade 99],0) as decimal)>0.0,
                            CASE WHEN [PARCELAS PAGAMENTO] = 1 and [STATUS MATRICULA] not in ('Matriculado','Matrículado') and TIPOMATRICULA not in ('matricula','matrícula') THEN
                                cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) -(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * isnull([DISPENSA DE DISCIPLINA],0.0)/100)) * (cast(isnull([Mensalidade 99],0.0) as decimal)/100)
                            ELSE 
                                (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [PARCELAS PLANO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100)))
                            END,
                            (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull(isnull([DISPENSA DE DISCIPLINA],0.0),0)/100))) * [PARCELAS PAGAMENTO]) 
                        )
                    )
                )
            )
        ),
        iif([STATUS MATRICULA] in ('Cancelado','Matricula Trancada','Matrícula Trancada'),
            iif([bolsa 100%]>0,0,
                iif([Isento MENSALIDADE] <= 0.0 and cast([Isento MATRICULA] as decimal)>0 and cast([Mensalidade 99] as decimal)<=0.0,
                    ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [PARCELAS PAGAMENTO]),
                    iif([Isento MATRICULA]>0 and cast([Mensalidade 99] as decimal)>0 ,
                        ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [PARCELAS PAGAMENTO]) +([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
                        iif(cast([Mensalidade 99] as decimal)>0,
                            CASE WHEN [PARCELAS PAGAMENTO] = 1 THEN
                                cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) -(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [DISPENSA DE DISCIPLINA]/100)) * (cast([Mensalidade 99] as decimal)/100)
                            ELSE 
                                ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) -(cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * [DISPENSA DE DISCIPLINA]/100)) * [PARCELAS PAGAMENTO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100)))
                            END,
                            (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [PARCELAS PAGAMENTO]) 
                        )
                    )
                )
            ),
            iif([bolsa 100%]>0 ,0,
                iif([Isento MENSALIDADE] >0 and [Isento MATRICULA]>0 and [Mensalidade 99]>0,
                    (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [PARCELAS PLANO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
                    iif([Isento MENSALIDADE] is null and [Isento MATRICULA]>0 and [Mensalidade 99]>0,
                        (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [PARCELAS PLANO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
                        iif([Mensalidade 99]>0,
                            (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull([DISPENSA DE DISCIPLINA],0)/100))) * [PARCELAS PLANO])+([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*([Mensalidade 99]/100))),
                            (((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100)))- ((cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) - (cast([VALOR DA MENSALIDADE (Preço de Balcao)] as decimal) * (isnull([OUTRAS BOLSAS],0.0)/100))) * (isnull(isnull([DISPENSA DE DISCIPLINA],0.0),0)/100))) * [PARCELAS PLANO]) 
                        )
                    )
                )
            )
        )
    ) AS ESTIMATIVA_BASE
    FROM cte_agrupado
)
SELECT 
    [RA ALUNO],
    DTMATRICULA,
    UNIDADE,
    [STATUS DA BOLSA ATIVA OU INATIVA],
    TIPOMATRICULA,
    [PERIODO ALUNO],
    IDPERLET,
    HABILITACAO,
    CODCURSO,
    [CURSO ALUNO],
    TURNO,
    IDHABILITACAOFILIAL,
    [STATUS MATRICULA],
    TIPO_CURSO,
    [VALOR DA MENSALIDADE (Preço de Balcao)],
    [bolsa 100%],
    [DISPENSA DE DISCIPLINA],
    [Mensalidade 99],
    [OUTRAS BOLSAS],
    [Isento MATRICULA],
    [Isento MENSALIDADE],
    [PARCELAS PAGAMENTO],
    [PARCELAS PLANO],
    
    CASE 
        WHEN PARCEIRO_N_PARCEIRO = 'Parceiro' AND TIPO_CURSO = 'Ensino Superior' THEN (VALORBAIXADO - (VALORBAIXADO * (25.00/100)))
        WHEN PARCEIRO_N_PARCEIRO = 'Parceiro' AND TIPO_CURSO = 'Educação a Distância' THEN (VALORBAIXADO - (VALORBAIXADO * (40.00/100)))
        ELSE VALORBAIXADO 
    END AS VALORBAIXADO,
    
    CASE 
        WHEN PARCEIRO_N_PARCEIRO = 'Parceiro' AND TIPO_CURSO = 'Ensino Superior' THEN
            ([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))-([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))) * (96.00/100)) +
            (CAST(([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS]/100) - ((([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * (ISNULL([OUTRAS BOLSAS],0.0)/100))) * ((25.00)/100)))) AS DECIMAL(12,2)) * [PARCELAS PLANO])

        WHEN PARCEIRO_N_PARCEIRO = 'Parceiro' AND TIPO_CURSO = 'Educação a Distância' THEN
            ([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))-([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))) * (100.00/100)) +
            (CAST(([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS]/100) - ((([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * (ISNULL([OUTRAS BOLSAS],0.0)/100))) * ((40.00)/100)))) AS DECIMAL(12,2)) * [PARCELAS PLANO])

        WHEN PARCEIRO_N_PARCEIRO = 'Parceiro' AND TIPO_CURSO = 'Semipresencial' THEN
            ([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))-([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * ([Mensalidade 99]/100))) * (85.00/100)) +
            (CAST(([VALOR DA MENSALIDADE (Preço de Balcao)]-([VALOR DA MENSALIDADE (Preço de Balcao)]*[OUTRAS BOLSAS]/100) - ((([VALOR DA MENSALIDADE (Preço de Balcao)] - ([VALOR DA MENSALIDADE (Preço de Balcao)] * (ISNULL([OUTRAS BOLSAS],0.0)/100))) * ((15.00)/100)))) AS DECIMAL(12,2)) * [PARCELAS PLANO])

        ELSE IIF(ESTIMATIVA_BASE IS NULL AND [bolsa 100%] IS NOT NULL, VALORBAIXADO, ESTIMATIVA_BASE)
    END AS ESTIMATIVA

FROM cte_estimativa_base;
END;