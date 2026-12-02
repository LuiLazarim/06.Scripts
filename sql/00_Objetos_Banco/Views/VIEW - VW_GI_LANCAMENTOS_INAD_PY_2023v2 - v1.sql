USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext VW_GI_LANCAMENTOS_INAD_PY_2023v2

CREATE OR ALTER view VW_GI_LANCAMENTOS_INAD_PY_2023v2 as                                     
SELECT DISTINCT                           
-- v.CODCOLIGADA,                                
 CPF,                                                                  
max(DATA_EMISSAO) DATA_EMISSAO,                                                                  
max(DATA_VENCIMENTO)  DATA_VENCIMENTO,                                                                  
max(DIAS_ATRASO) Dias_Atraso,                                                                  
v.RA,                                                                  
NOME_ALUNO,                                                                  
IIF(ZMDSPLETIVOINA.INATIVA = 1, 'Inativo', 'Ativo') AS ATIVIDADE,                                                                  
max(CODCFO2) COD_CLIENTE,                                                                  
min(NOME_CLIENTE) as NOME_CLIENTE,                                                                  
max(STATUS_COBR) STATUS_COBR,                                                                  
Max(CODTDO) CODTDO,                                                                  
Max(TIPO_DOCUMENTO) TIPO_DOCUMENTO,                                                                  
max(REFERENCIA) Referencia,                                                                  
max(DATA_BAIXA) DATA_BAIXA,                                                                  
max(DATA_CONTABIL) DATA_CONTABIL,                                                                  
sum(VALOR_ORIGINAL) VALOR_ORIGINAL,                                                                  
max(BOLSAS) BOLSAS,                                                                  
sum(ORIGINAL_BAIXADO) ORIGINAL_BAIXADO,                                                                  
sum(VALOR_BAIXA) VALOR_BAIXA,                                                                  
sum(Valor_ABerto) VALOR_ABERTO,                                                                  
max(DATA_ATUALIZACAO) DATA_ATUALIZACAO,                                                                  
max(v.IDPERLET) IDPERLET,                                                                  
CURSO ,                                                        
max(CODCFO2) CODCFO               
  from(                                                                                          
 SELECT                                
 y.CODCOLIGADA,                                
 y.CPF,                                                                  
y.DATA_EMISSAO,                                                                  
y.DATA_VENCIMENTO,                                                                  
y.DIAS_ATRASO,                                                                  
y.RA,                                                                  
y.NOME_ALUNO,                                                                  
--y.ATIVIDADE,                                                                  
--y.COD_CLIENTE,                                                                  
y.NOME_CLIENTE,                                                                  
y.STATUS_COBR,                                                                  
y.CODTDO,                                                                  
y.TIPO_DOCUMENTO,                                                                  
y.REFERENCIA,                                                                  
y.DATA_BAIXA,                                                                  
y.DATA_CONTABIL,                                                                  
y.VALOR_ORIGINAL,                                                                  
y.BOLSAS,                                                                  
y.ORIGINAL_BAIXADO,                                                                  
y.VALOR_BAIXA,                                                  
y.VALOR_ABERTO,      
y.DATA_ATUALIZACAO,                 
max(m.idperlet) as IDPERLET,                                                                  
max(m.CURSO) CURSO  ,                                                              
y.CODCFO2                  
 FROM (               
SELECT * FROM OPENQUERY([DTOTVS02],'                
SELECT DISTINCT                
FCFO.CODCOLIGADA,                
PPESSOA.CPF                
,FLAN.DATAEMISSAO AS DATA_EMISSAO                
,FLAN.DATAVENCIMENTO AS DATA_VENCIMENTO                
,DATEDIFF(day, CAST(FLAN.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) AS DIAS_ATRASO                
,SPARCELA.RA AS RA                
,PPESSOA.NOME AS NOME_ALUNO                      
,FCFO.NOME AS NOME_CLIENTE                
,IIF(FCFOCOMPL.STATUSCOBR IN (''13200''), ''Negativado'', ''Não Negativado'') AS STATUS_COBR                
,FLAN.CODTDO AS CODTDO                
,FTDO.DESCRICAO AS TIPO_DOCUMENTO                
,FLAN.IDLAN AS REFERENCIA                
,(                
SELECT TOP 1 CASE                
WHEN FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)                
THEN NULL                
ELSE FLANBAIXA.DATABAIXA                
END                
FROM FLANBAIXA WITH (NOLOCK)                
WHERE STATUS <> 1                
AND DATABAIXA > CAST(GETDATE() AS DATE)                
AND IDLAN = FLAN.IDLAN                
AND CODCOLIGADA = FLAN.CODCOLIGADA                
ORDER BY IDBAIXA                
) AS DATA_BAIXA                
,(                
SELECT TOP 1 CASE                
WHEN FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)                
THEN NULL                
ELSE FLANBAIXA.DATACONTABILIZBX                
END                
FROM FLANBAIXA (NOLOCK)                
WHERE STATUS <> 1                
AND DATACONTABILIZBX > CAST(GETDATE() AS DATE)                
AND IDLAN = FLAN.IDLAN                
AND CODCOLIGADA = FLAN.CODCOLIGADA                
ORDER BY IDBAIXA                
) AS DATA_CONTABIL                
,cast(FLAN.VALORORIGINAL as numeric(18,2)) AS VALOR_ORIGINAL                
,cast(ISNULL(FLAN.VALOROP7, 0) as numeric(18,2)) AS BOLSAS                
,cast(ISNULL((                
SELECT SUM(VALORORIGINAL - VALOROP7)                
FROM FLANBAIXA (NOLOCK)                
WHERE STATUS <> 1                
AND IDLAN = FLAN.IDLAN                
AND CODCOLIGADA = FLAN.CODCOLIGADA                
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)                
), 0) as numeric(18,2)) AS ORIGINAL_BAIXADO                
,cast(ISNULL((                
SELECT SUM(VALORBAIXA)                
FROM FLANBAIXA (NOLOCK)                
WHERE STATUS <> 1                
AND IDLAN = FLAN.IDLAN                
AND CODCOLIGADA = FLAN.CODCOLIGADA                
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)                
), 0) as numeric(18,2)) AS VALOR_BAIXA                
,cast(ISNULL(FLAN.VALORORIGINAL, 0) - ISNULL(FLAN.VALOROP7, 0) - ISNULL((                
SELECT SUM(VALORORIGINAL - VALOROP7)                
FROM FLANBAIXA (NOLOCK)                
WHERE STATUS <> 1                
AND IDLAN = FLAN.IDLAN                
AND CODCOLIGADA = FLAN.CODCOLIGADA                
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE) ), 0) as numeric(18,2)) AS VALOR_ABERTO                
,GETDATE() AS DATA_ATUALIZACAO                
,SCURSO.NOME CURSO                       
,ppessoa.estado                
,ppessoa.cidade                
           
,FCFO.CODCFO as CODCFO2                
,case when folhapag = ''T'' then 1 else 0 END as folhapag              
FROM FLAN (NOLOCK)                
INNER JOIN FCFO (NOLOCK) ON FLAN.CODCOLCFO = FCFO.CODCOLIGADA                
AND FLAN.CODCFO = FCFO.CODCFO                
LEFT JOIN FLANBAIXA (NOLOCK) ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA                
AND FLAN.IDLAN = FLANBAIXA.IDLAN                
AND ( FLANBAIXA.STATUS <> 1                
OR FLANBAIXA.STATUS IS NULL )                
AND FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)                
INNER JOIN FTDO (NOLOCK) ON FLAN.CODTDO = FTDO.CODTDO                
AND FLAN.CODCOLIGADA=FTDO.CODCOLIGADA                
LEFT JOIN SLAN (NOLOCK) ON SLAN.IDLAN = FLAN.IDLAN                
AND SLAN.CODCOLIGADA = FLAN.CODCOLIGADA                
LEFT JOIN SPARCELA (NOLOCK) ON SPARCELA.IDPARCELA = SLAN.IDPARCELA                
AND SPARCELA.CODCOLIGADA = SLAN.CODCOLIGADA         
LEFT JOIN SCONTRATO (NOLOCK) ON SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA                
AND SPARCELA.CODCONTRATO = SCONTRATO.CODCONTRATO                
AND SPARCELA.IDPERLET = SCONTRATO.IDPERLET                
AND SCONTRATO.RA = SPARCELA.RA                
LEFT JOIN SHABILITACAOFILIAL (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCONTRATO.CODCOLIGADA                
AND SHABILITACAOFILIAL.IDHABILITACAOFILIAL=SCONTRATO.IDHABILITACAOFILIAL                
LEFT JOIN SHABILITACAOALUNOCOMPL (NOLOCK)              
on SHABILITACAOALUNOCOMPL.idhabilitacaofilial = SHABILITACAOFILIAL.idhabilitacaofilial              
and SHABILITACAOALUNOCOMPL.ra = scontrato.ra and SHABILITACAOALUNOCOMPL.codcoligada = SHABILITACAOFILIAL.codcoligada              
LEFT JOIN STIPOCURSO ON SHABILITACAOFILIAL.CODTIPOCURSO=STIPOCURSO.CODTIPOCURSO                
AND SHABILITACAOFILIAL.CODCOLIGADA=STIPOCURSO.CODCOLIGADA                
LEFT JOIN SCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCURSO.CODCOLIGADA                
AND SHABILITACAOFILIAL.CODCURSO=SCURSO.CODCURSO                
LEFT JOIN FCFOCOMPL (NOLOCK) ON FCFOCOMPL.CODCFO = FCFO.CODCFO                
AND FCFOCOMPL.CODCOLIGADA=FCFO.CODCOLIGADA                
LEFT JOIN SALUNO (NOLOCK) ON SALUNO.RA = SPARCELA.RA                
AND SALUNO.CODCOLIGADA = SPARCELA.CODCOLIGADA                
LEFT JOIN PPESSOA (NOLOCK) ON PPESSOA.CODIGO = SALUNO.CODPESSOA                
LEFT JOIN SMATRICPL (NOLOCK) ON SMATRICPL.RA = SALUNO.RA                
AND SMATRICPL.CODCOLIGADA = SALUNO.CODCOLIGADA                
AND SMATRICPL.IDPERLET IN ( SELECT SPLETIVO.IDPERLET FROM SPLETIVO LEFT JOIN ZMDSPLETIVOINA (NOLOCK) ON SPLETIVO.CODCOLIGADA = ZMDSPLETIVOINA.CODCOLIGADA                
AND SPLETIVO.IDPERLET = ZMDSPLETIVOINA.IDPERLET WHERE ISNULL(ZMDSPLETIVOINA.INATIVA,0)=0)                
left join ZMDSPLETIVOINA (NOLOCK)               
on ZMDSPLETIVOINA.IDPERLET = SMATRICPL.IDPERLET                        
      
WHERE FLAN.DATAEMISSAO < DATEADD(DAY, 1, CAST(GETDATE() AS DATE))                
AND ( FLAN.STATUSLAN IN (0,4)                
OR ( FLAN.STATUSLAN IN (1,3) AND FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)))      
AND FLAN.NFOUDUP <> 1       
AND FLAN.PAGREC = 1      
AND FLAN.IDFAT IS NULL       
AND FLAN.CODTDO IN (                
''0032'',                
''0045''              
,''0007''                
,''0020''                
,''1000''                
,''1001''                
,''1002''                
,''9214''                
,''0507''                
,''0511''                
,''0019''                
,''0512''                
,''0611''                
,''0607''                
,''0612''                
,''0609''                
,''0048''                
)                
AND FLAN.CODCFO NOT IN (                
''A39283''                
,''F00002''                
,''C00167''                
,''C10001''                
,''C10002''                
,''A00002''                
)                
AND (                
FCFOCOMPL.STATUSJUR IS NULL                
OR FCFOCOMPL.STATUSJUR IN (                
''13100'',                
''13200''                
)                
)                
AND FLAN.DATAVENCIMENTO BETWEEN DATEADD(YEAR, - 5, CAST(GETDATE() AS DATE)) AND DATEADD(DAY, - 1, CAST(GETDATE() AS DATE))                
AND FLAN.IDLAN NOT IN (                
SELECT A.IDLAN                
FROM FACORDOREL A (NOLOCK)                
INNER JOIN FLAN B (NOLOCK) ON A.IDLAN = B.IDLAN                
AND A.CODCOLIGADA = B.CODCOLIGADA                
WHERE A.CLASSIFICACAO = 2                
AND B.CODTDO <> ''9214''                
)                
AND FLAN.CODCOLIGADA = 1             
')           
  where folhapag = 0              
  UNION                   
SELECT * FROM OPENQUERY([DTOTVS02],'
SELECT DISTINCT
FCFO.CODCOLIGADA
,PPESSOA.CPF
,FLAN.DATAEMISSAO AS DATA_EMISSAO
,FLAN.DATAVENCIMENTO AS DATA_VENCIMENTO
,DATEDIFF(day, CAST(FLAN.DATAVENCIMENTO AS DATE), CAST(GETDATE() AS DATE)) AS DIAS_ATRASO
,SPARCELA.RA AS RA
,PPESSOA.NOME AS NOME_ALUNO 
,FCFO.NOME AS NOME_CLIENTE
,IIF(FCFOCOMPL.STATUSCOBR IN (''13200''), ''Negativado'', ''Não Negativado'') AS STATUS_COBR 
,FLAN.CODTDO AS CODTDO
,FTDO.DESCRICAO AS TIPO_DOCUMENTO
,FLAN.IDLAN AS REFERENCIA
,(
SELECT TOP 1 CASE
WHEN FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)
THEN NULL
ELSE FLANBAIXA.DATABAIXA
END
FROM FLANBAIXA (NOLOCK)
WHERE STATUS <> 1
AND DATABAIXA > CAST(GETDATE() AS DATE)
AND IDLAN = FLAN.IDLAN
AND CODCOLIGADA = FLAN.CODCOLIGADA
ORDER BY IDBAIXA ) AS DATA_BAIXA
,(SELECT TOP 1 CASE
WHEN FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)
THEN NULL
ELSE FLANBAIXA.DATACONTABILIZBX
END
FROM FLANBAIXA (NOLOCK)
WHERE STATUS <> 1
AND DATACONTABILIZBX > CAST(GETDATE() AS DATE)
AND IDLAN = FLAN.IDLAN
AND CODCOLIGADA = FLAN.CODCOLIGADA
ORDER BY IDBAIXA) AS DATA_CONTABIL
,cast(FLAN.VALORORIGINAL as numeric(18,2)) AS VALOR_ORIGINAL
,cast(ISNULL(FLAN.VALOROP7, 0) as numeric(18,2)) AS BOLSAS
,cast(ISNULL((
SELECT SUM(VALORORIGINAL - VALOROP7)
FROM FLANBAIXA (NOLOCK)
WHERE STATUS <> 1
AND IDLAN = FLAN.IDLAN
AND CODCOLIGADA = FLAN.CODCOLIGADA
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)
), 0) as numeric(18,2)) AS ORIGINAL_BAIXADO
,Cast(ISNULL((
SELECT SUM(VALORBAIXA)
FROM FLANBAIXA (NOLOCK)
WHERE STATUS <> 1
AND IDLAN = FLAN.IDLAN
AND CODCOLIGADA = FLAN.CODCOLIGADA
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)
), 0) as numeric(18,2)) AS VALOR_BAIXA
,cast(ISNULL(FLAN.VALORORIGINAL, 0) - ISNULL(FLAN.VALOROP7, 0) - ISNULL((
SELECT SUM(VALORORIGINAL - VALOROP7)
FROM FLANBAIXA (NOLOCK)
WHERE STATUS <> 1
AND IDLAN = FLAN.IDLAN
AND CODCOLIGADA = FLAN.CODCOLIGADA
AND FLANBAIXA.DATABAIXA <= CAST(GETDATE() AS DATE)
), 0) as numeric(18,2)) AS VALOR_ABERTO
,GETDATE() AS DATA_ATUALIZACAO
,SCURSO.NOME 
,ppessoa.estado
,ppessoa.cidade 
,FCFO.CODCFO as CODCFO2
,case when folhapag = ''T'' then 1 else 0 END as folhapag
FROM FLAN (NOLOCK)
INNER JOIN FCFO (NOLOCK) ON FLAN.CODCOLCFO = FCFO.CODCOLIGADA
AND FLAN.CODCFO = FCFO.CODCFO
LEFT JOIN FLANBAIXA (NOLOCK) ON FLAN.CODCOLIGADA = FLANBAIXA.CODCOLIGADA AND FLAN.IDLAN = FLANBAIXA.IDLAN
AND (
FLANBAIXA.STATUS <> 1
OR FLANBAIXA.STATUS IS NULL
)
AND FLANBAIXA.DATACONTABILIZBX > CAST(GETDATE() AS DATE)
INNER JOIN FTDO (NOLOCK) ON FLAN.CODTDO = FTDO.CODTDO
AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA
LEFT JOIN FACORDOREL (NOLOCK) ON FLAN.IDLAN = FACORDOREL.IDLAN
AND FACORDOREL.CODCOLIGADA = FLAN.CODCOLIGADA
LEFT JOIN FACORDO (NOLOCK) ON FACORDO.IDACORDO = FACORDOREL.IDACORDO
AND FACORDO.CODCOLIGADA = FACORDOREL.CODCOLIGADA
LEFT JOIN SLAN (NOLOCK) ON SLAN.IDLAN = FLAN.IDLAN
AND SLAN.CODCOLIGADA = FLAN.CODCOLIGADA
LEFT JOIN SPARCELA (NOLOCK) ON SPARCELA.IDPARCELA = SLAN.IDPARCELA
AND SPARCELA.CODCOLIGADA = SLAN.CODCOLIGADA
LEFT JOIN SCONTRATO (NOLOCK) ON SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA
AND SPARCELA.CODCONTRATO = SCONTRATO.CODCONTRATO
AND SPARCELA.IDPERLET = SCONTRATO.IDPERLET 
AND SCONTRATO.RA = SPARCELA.RA
LEFT JOIN SHABILITACAOFILIAL (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCONTRATO.CODCOLIGADA
AND SHABILITACAOFILIAL.IDHABILITACAOFILIAL=SCONTRATO.IDHABILITACAOFILIAL
LEFT JOIN STIPOCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODTIPOCURSO=STIPOCURSO.CODTIPOCURSO
AND SHABILITACAOFILIAL.CODCOLIGADA=STIPOCURSO.CODCOLIGADA
LEFT JOIN SCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA=SCURSO.CODCOLIGADA
AND SHABILITACAOFILIAL.CODCURSO=SCURSO.CODCURSO
LEFT JOIN SHABILITACAOALUNOCOMPL (NOLOCK)
on SHABILITACAOALUNOCOMPL.idhabilitacaofilial = SHABILITACAOFILIAL.idhabilitacaofilial
and SHABILITACAOALUNOCOMPL.ra = SCONTRATO.ra and SHABILITACAOALUNOCOMPL.codcoligada = SHABILITACAOFILIAL.codcoligada
LEFT JOIN FCFOCOMPL (NOLOCK) ON FCFOCOMPL.CODCFO = FCFO.CODCFO
AND FCFOCOMPL.CODCOLIGADA=FCFO.CODCOLIGADA
LEFT JOIN SALUNO (NOLOCK) ON SALUNO.RA = SPARCELA.RA
AND SALUNO.CODCOLIGADA = SPARCELA.CODCOLIGADA
LEFT JOIN PPESSOA (NOLOCK) ON PPESSOA.CODIGO = SALUNO.CODPESSOA
LEFT JOIN SMATRICPL (NOLOCK) ON SMATRICPL.RA = SALUNO.RA
AND SMATRICPL.CODCOLIGADA = SALUNO.CODCOLIGADA
AND SMATRICPL.IDPERLET IN (
SELECT SPLETIVO.IDPERLET FROM SPLETIVO
LEFT JOIN ZMDSPLETIVOINA (NOLOCK) ON SPLETIVO.CODCOLIGADA = ZMDSPLETIVOINA.CODCOLIGADA AND
SPLETIVO.IDPERLET=ZMDSPLETIVOINA.IDPERLET
WHERE ISNULL(ZMDSPLETIVOINA.INATIVA,0)=0
)
left join ZMDSPLETIVOINA (NOLOCK)
on ZMDSPLETIVOINA.IDPERLET = SMATRICPL.IDPERLET
WHERE FLAN.DATAEMISSAO < DATEADD(DAY, 1, CAST(GETDATE() AS DATE))
AND (
FLAN.STATUSLAN IN (
0
,4
)
OR (
FLAN.STATUSLAN IN (
1
,3
)
AND FLANBAIXA.DATABAIXA > CAST(GETDATE() AS DATE)
)
)
AND FLAN.NFOUDUP <> 1
AND FLAN.PAGREC = 1
AND (
FCFOCOMPL.STATUSJUR IS NULL
OR FCFOCOMPL.STATUSJUR IN (
''13100'',
''13200''
)
)
AND FLAN.DATAVENCIMENTO BETWEEN DATEADD(YEAR, - 5, CAST(GETDATE() AS DATE)) AND DATEADD(DAY, - 1, CAST(GETDATE() AS DATE))
AND FLAN.IDFAT IS NULL
AND (
FACORDO.STATUSEFETIVADO = ''4''
OR FACORDO.STATUSEFETIVADO IS NULL
)
AND FLAN.CODTDO IN (
''0009''
,''0042''
,''0043''
,''0509''
,''9112''
,''0045''
,''0611''
,''0607''
,''0612''
,''0609''
)
AND FLAN.CODCFO NOT IN (
''A39283''
,''F00002''
,''C00167''
,''C10001''
,''C10002''
,''A00002''
) AND FLAN.CODCOLIGADA = 1
 ') h              
  where h.folhapag = 0              
 ) Y                                            
 inner join VW_BI_MATRICULAS_FAM_GI m  WITH (NOLOCK)        
 on m.ra collate Latin1_General_CI_AS = Y.RA                           
   WHERE                    
 y.dias_atraso between 1 and 1825                      
 group by                                      
    y.CODCOLIGADA,                                 
 y.CPF,                                                                  
y.DATA_EMISSAO,                                                                  
y.DATA_VENCIMENTO,                                        
y.DIAS_ATRASO,                                                                  
y.RA,                                     
y.NOME_ALUNO,                                                                                                                          
y.NOME_CLIENTE,                                                                  
y.STATUS_COBR,                                  
y.CODTDO,                                                                  
y.TIPO_DOCUMENTO,                                                                  
y.REFERENCIA,                                                                  
y.DATA_BAIXA,                           
y.DATA_CONTABIL,                                     
y.VALOR_ORIGINAL,                                                                  
y.BOLSAS,                                                                  
y.ORIGINAL_BAIXADO,                                                                  
y.VALOR_BAIXA,                                                                  
y.VALOR_ABERTO,                                                                  
y.DATA_ATUALIZACAO,                                        
y.CODCFO2,                                
y.CURSO                                                       
 ) v                                                   
 left join OPENQUERY([DTOTVS02],'SELECT * FROM ZMDSPLETIVOINA WITH (NOLOCK)') ZMDSPLETIVOINA                                             
 on ZMDSPLETIVOINA.IDPERLET = v.IDPERLET                                                
 where v. ra collate Latin1_General_CI_AS not in (              
 select m.ra from VW_BI_MATRICULAS_BOLSA m  WITH (NOLOCK) where m.codbolsa IN (2,62,75)               
 and m.ra collate Latin1_General_CI_AS = v.ra and              
 m.CURSO = v.CURSO)               
 group by         
 CPF,                                                                  
v.RA,                                 
v.CODCOLIGADA,                                
NOME_ALUNO,                                             
ZMDSPLETIVOINA.INATIVA,                                    
CODCFO2,                                
CURSO 