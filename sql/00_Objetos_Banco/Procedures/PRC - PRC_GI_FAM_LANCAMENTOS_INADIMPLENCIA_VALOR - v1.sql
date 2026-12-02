USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext PRC_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR

CREATE OR ALTER PROCEDURE PRC_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR AS                                                               
BEGIN
	TRUNCATE TABLE TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2                               
               
	INSERT INTO TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX                         
	select * from  TB_GI_LANCAMENTOS_INAD_PY_2023v2 y            
          
	where codcfo not in (            
            
	'F09206'            
	)            
	--AND DATA_VENCIMENTO BETWEEN '2023-08-01 00:00:00.000' AND '2023-08-31 23:59:59.000'            
                
	DELETE FROM TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX WHERE REFERENCIA IN (select idlan from openquery([DTOTVS02],'select IDLAN,seguroeducacional from flancompl WITH (NOLOCK)  where seguroeducacional = ''sim'' ') h where h.idlan = REFERENCIA)           
  
    
     
                                
	-- 2) CRIAR A TABELA TEMPORÁRIA QUE SERÁ UTILIZADA NA CRIAÇÃO DO MAILING                                
	INSERT INTO                         
	TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX_MAILING -- SELECT * FROM #TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_MAILING                                
	SELECT                                
	 *                                 
	FROM (                                
	 SELECT /*DISTINCT*/                                
	  lan.NOME_ALUNO,                                
	  lan.cpf,                                 
	  LAN.RA,                                
	  LAN.VALOR_ABERTO,    -- !!!! INCLUSAO DA COLUNA NOVA                                
	  --MAX(DIAS_ATRASO) DIAS_ATRASO,                                
	  lan.DIAS_ATRASO,                                
	  lan.IDPERLET,                                
	  ATIVIDADE,                                
	  --0 AS IDPERLET,                                
	  spl.CODTIPOCURSO ,                                
	  RTRIM(LTRIM(UPPER(lan.CURSO))) AS CURSO  ,            
	  lan.codcfo            
	 FROM                                 
	  TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX Lan                                  
	  LEFT JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SPLETIVO SPL ON                                 
	   spl.IDPERLET = lan.IDPERLET                                  
	 WHERE                                 
	  LAN.ra is not null                                
	  --AND lan.ra = '020012'                                
	 --GROUP BY                                 
	  --lan.NOME_ALUNO, lan.cpf, LAN.ra, ATIVIDADE, spl.CODTIPOCURSO, LAN.VALOR_ABERTO                                  
	) B                                
	;                                
	--                                 
	WITH AUX AS (                 
	select * from (            
	 SELECT                                 
	  *,                                
	  RANK() OVER (PARTITION BY x.ra ORDER BY x.atividade ) AS RANK ,            
	   RANK() OVER (PARTITION BY x.ra ORDER BY x.idperlet ) AS RANK2              
	 FROM (                           
	  SELECT /*DISTINCT*/                                
	   a.ra COLLATE SQL_Latin1_General_CP1_CI_AS AS RA                                
	   ,CAST(CPF AS varchar(20)) COLLATE SQL_Latin1_General_CP1_CI_AS AS CPF                                
	   ,a.nome_aluno NOME                                 
	   ,'Aluno' Tipo_Mailing                                
	   ,a.dias_atraso AS DIAS_EM_ATRASO                                
	   ,a.valor_aberto AS VALOR_ABERTO                                
	   ,a.atividade                                
	   ,cast(a.idperlet as int) IDPERLET                                
	   ,a.curso                                
	   ,a.codtipocurso                                
	   ,CASE                                 
		WHEN a.curso  = 'MEDICINA' AND a.ATIVIDADE = 'Ativo'         THEN 'MEDICINA_ATIVO'                                
		WHEN a.curso  = 'MEDICINA' AND a.ATIVIDADE = 'Inativo'         THEN 'MEDICINA_INATIVO'                                
		WHEN a.curso != 'MEDICINA' AND a.ATIVIDADE = 'Ativo' AND a.codtipocurso = 1   THEN 'PRESENCIAL_ATIVO'                                
		WHEN a.curso != 'MEDICINA' AND a.ATIVIDADE = 'Inativo'  AND a.codtipocurso = 1   THEN 'PRESENCIAL_INATIVO'                                
		WHEN a.curso != 'MEDICINA' AND a.ATIVIDADE = 'Ativo' AND a.codtipocurso in (3, 4, 5) THEN 'EAD_ATIVO'                                
		WHEN a.curso != 'MEDICINA' AND a.ATIVIDADE = 'Inativo'  AND a.codtipocurso in (3, 4, 5) THEN 'EAD_INATIVO'                                
	   END AS FLAG_CURSO                           
	   ,CASE                                 
		WHEN a.curso  = 'MEDICINA'        THEN 1                                 
		WHEN a.curso != 'MEDICINA' AND a.codtipocurso = 1  THEN 2                                 
		WHEN a.curso != 'MEDICINA' AND a.codtipocurso in (3,4) THEN 3                          END AS flag_rank                                
	   ,GETDATE() DATA_ATUALIZACAO            
	   ,a.codcfo as codcfo            
	  FROM                                 
	   TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX_MAILING A                                 
	  --ORDER BY a.RA COLLATE SQL_Latin1_General_CP1_CI_AS                                
	  --WHERE a.ra = '00231162'                                 
	)x )b          WHERE                                 
	  b.rank = 1                
	  and b.RANK2 = 1                         
	),                                
	aux_flag_curso AS (                                
	 SELECT                                 
	   aux.ra                                 
	  ,max(aux.DIAS_EM_ATRASO) DIAS_EM_ATRASO                                
	  ,aux.flag_curso                                
	 FROM aux                                
	 WHERE                                 
	  aux.rank = 1                
	  and AUX.RANK2 = 1              
	 GROUP BY                                
	  aux.ra, aux.flag_curso                                
	),                                
	--select * from aux_flag_curso                                
	aux_flag AS (                                
	 SELECT                                 
	   AUX.RA                                
	  ,AUX.CPF                                
	  ,AUX.NOME                                
	  ,AUX.Tipo_Mailing                                
	  ,max(AUX.DIAS_EM_ATRASO)   AS DIAS_ATRASO                             
	  ,SUM(AUX.VALOR_ABERTO)    AS VALOR_ABERTO                                
	  ,aux_flag_curso.flag_curso AS FLAG_CURSO                                
	  ,AUX.Data_Atualizacao              
	  ,AUX.CODCFO as CODCFO            
	 FROM                                 
	  AUX                                
	  JOIN aux_flag_curso ON                                
	   aux_flag_curso.RA = aux.RA                                
	 --WHERE                                 
                               
	 GROUP BY                                
	  AUX.RA, aux.CPF, aux.NOME, aux.Tipo_Mailing, aux.Data_Atualizacao,aux_flag_curso.flag_curso , AUX.codcfo                         
	)                                
	--SELECT                                 
	-- *                                 
	INSERT INTO                                 
	 TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_VALOR_2                                 
	--FROM(                                
	 SELECT                                 
	  f.ra, f.cpf, UPPER(f.nome) AS nome, f.tipo_mailing, f.dias_atraso, f.valor_aberto, /*f.flag_curso,*/                                
	  UPPER(CASE                                 
		WHEN f.flag_curso = 'MEDICINA_ATIVO'   AND f.valor_aberto <= 2000 THEN 'Inst_Inadimplentes_Ativos_MED_ATE_2000'                      
	   WHEN f.flag_curso = 'EAD_ATIVO'        AND f.valor_aberto <= 2000 THEN 'Inst_Inadimplentes_Ativos_EAD_POS_ATE_2000'                           
	   WHEN f.flag_curso = 'PRESENCIAL_ATIVO' AND f.valor_aberto <= 2000 THEN 'Inst_Inadimplentes_Ativos_PRES_ATE_2000'                      
	   WHEN f.flag_curso = 'MEDICINA_ATIVO'   AND f.valor_aberto  > 2000 THEN 'Inst_Inadimplentes_Ativos_MED_ACIMA_2000'                      
	   WHEN f.flag_curso = 'EAD_ATIVO'        AND f.valor_aberto  > 2000 THEN 'Inst_Inadimplentes_Ativos_EAD_POS_ACIMA_2000'                           
	   WHEN f.flag_curso = 'PRESENCIAL_ATIVO' AND f.valor_aberto  > 2000 THEN 'Inst_Inadimplentes_Ativos_PRES_ACIMA_2000'                      
                         
	   WHEN f.flag_curso IN ('EAD_INATIVO', 'PRESENCIAL_INATIVO') AND f.dias_atraso BETWEEN 5 AND 360 AND f.valor_aberto <= 2000  THEN 'Inst_Inadimplentes_Inativos_Demais_5a360_ATE_2000'                                
	   WHEN f.flag_curso IN ('EAD_INATIVO', 'PRESENCIAL_INATIVO') AND f.dias_atraso BETWEEN 5 AND 360 AND f.valor_aberto  > 2000  THEN 'Inst_Inadimplentes_Inativos_Demais_5a360_ACIMA_2000'                                
	   WHEN f.flag_curso = 'MEDICINA_INATIVO'       AND f.dias_atraso BETWEEN 5 AND 360 AND f.valor_aberto <= 2000  THEN 'Inst_Inadimplentes_Inativos_MED_5a360_ATE_2000'                          
	   WHEN f.flag_curso = 'MEDICINA_INATIVO'       AND f.dias_atraso BETWEEN 5 AND 360 AND f.valor_aberto  > 2000  THEN 'Inst_Inadimplentes_Inativos_MED_5a360_ACIMA_2000'                          
                      
	   WHEN f.flag_curso IN ('EAD_INATIVO', 'PRESENCIAL_INATIVO') AND f.dias_atraso BETWEEN 361 AND 540 AND f.valor_aberto <= 2000  THEN 'Inst_Inadimplentes_Inativos_Demais_361a540_ATE_2000'                                
	   WHEN f.flag_curso IN ('EAD_INATIVO', 'PRESENCIAL_INATIVO') AND f.dias_atraso BETWEEN 361 AND 540 AND f.valor_aberto  > 2000  THEN 'Inst_Inadimplentes_Inativos_Demais_361a540_ACIMA_2000'                                
	   WHEN f.flag_curso = 'MEDICINA_INATIVO'       AND f.dias_atraso BETWEEN 361 AND 540 AND f.valor_aberto <= 2000  THEN 'Inst_Inadimplentes_Inativos_MED_361a540_ATE_2000'                          
	   WHEN f.flag_curso = 'MEDICINA_INATIVO'       AND f.dias_atraso BETWEEN 361 AND 540 AND f.valor_aberto  > 2000  THEN 'Inst_Inadimplentes_Inativos_MED_361a540_ACIMA_2000'                          
                      
	   WHEN f.flag_curso IN ('EAD_INATIVO', 'PRESENCIAL_INATIVO') AND f.dias_atraso > 540 AND f.valor_aberto <= 2000  THEN 'Inst_Inadimplentes_Inativos_Demais_540_ATE_2000'                                
	   WHEN f.flag_curso IN ('EAD_INATIVO', 'PRESENCIAL_INATIVO') AND f.dias_atraso > 540 AND f.valor_aberto  > 2000  THEN 'Inst_Inadimplentes_Inativos_Demais_540_ACIMA_2000'                                
	   WHEN f.flag_curso = 'MEDICINA_INATIVO'       AND f.dias_atraso > 540 AND f.valor_aberto <= 2000  THEN 'Inst_Inadimplentes_Inativos_MED_540_ATE_2000'                          
	   WHEN f.flag_curso = 'MEDICINA_INATIVO'       AND f.dias_atraso > 540 AND f.valor_aberto  > 2000  THEN 'Inst_Inadimplentes_Inativos_MED_540_ACIMA_2000'                    
	  END                      
	  ) AS nome_mailing,                                
	  f.data_atualizacao,            
	  f.codcfo as codcfo            
	 FROM                                
	  aux_flag as f                                
	 WHERE FLAG_CURSO                                
	  IS NOT NULL                                
                          
	TRUNCATE TABLE TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX                                             
              
	TRUNCATE TABLE TMP_TB_GI_FAM_LANCAMENTOS_INADIMPLENCIA_AUX_MAILING                          
	--)X                                
                                  
END 