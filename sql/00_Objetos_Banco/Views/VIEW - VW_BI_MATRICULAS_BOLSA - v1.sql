USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC sp_helptext VW_BI_MATRICULAS_BOLSA

CREATE OR ALTER VIEW VW_BI_MATRICULAS_BOLSA AS                                 
                           
SELECT * FROM OPENQUERY ([DTOTVS02],'                        
SELECT   DISTINCT                         
AL.RA                            
,PP.CODIGO AS CODPESSOA                            
,PP.CPF                            
,PP.NOME                            
,SPL.IDPERLET                            
,SP.CODPERLET                            
,SP.CODFILIAL                            
,SS.CODSTATUS                            
,SS.DESCRICAO AS STATUS                            
,SPL.IDHABILITACAOFILIAL                            
,SPL.PERIODO                            
,SPL.CODTIPOMAT                            
,STM.DESCRICAO AS TIPOMATRICULA                            
,C.CODCURSO                            
,C.NOME AS CURSO                            
,T.NOME AS TURNO                            
,STI.DESCRICAO AS FORMAINGRESSO                            
,CPS.CODCAMPUS                            
,CPS.DESCRICAO AS POLO                            
,SPL.DTMATRICULA                            
,STC.CODTIPOCURSO                            
,STC.NOME AS TIPO_CURSO                            
,SMC.DESCRICAO AS MODALIDADE_CURSO                            
,SGRADE.PERIODO AS PERIODO_MAX         
,AL.CODCFO      
,SB.CODBOLSA    
,bol.NOME as BOLSA    
FROM  SMATRICPL SPL  WITH (NOLOCK)                          
 INNER JOIN  SHABILITACAOFILIAL SHF WITH (NOLOCK) ON SHF.IDHABILITACAOFILIAL = SPL.IDHABILITACAOFILIAL                            
 INNER JOIN  SCURSO C WITH (NOLOCK) ON C.CODCURSO = SHF.CODCURSO AND C.CODTIPOCURSO = SHF.CODTIPOCURSO                            
 INNER JOIN  SSTATUS SS WITH (NOLOCK) ON SS.CODSTATUS = SPL.CODSTATUS                            
 INNER JOIN  SALUNO AL WITH (NOLOCK) ON AL.RA = SPL.RA                            
 INNER JOIN  PPESSOA PP WITH (NOLOCK) ON PP.CODIGO = AL.CODPESSOA                            
 INNER JOIN  SHABILITACAOALUNO SHA WITH (NOLOCK) ON SHA.IDHABILITACAOFILIAL = SPL.IDHABILITACAOFILIAL AND SHA.RA = SPL.RA                            
 INNER JOIN  SPLETIVO SP WITH (NOLOCK) ON SP.IDPERLET = SPL.IDPERLET                            
 INNER JOIN  STIPOCURSO STC WITH (NOLOCK) ON STC.CODTIPOCURSO = C.CODTIPOCURSO AND STC.CODCOLIGADA = SPL.CODCOLIGADA                            
 LEFT JOIN  SMODALIDADECURSO SMC WITH (NOLOCK) ON SMC.CODMODALIDADECURSO = C.CODMODALIDADECURSO AND SMC.CODCOLIGADA = C.CODCOLIGADA                            
 LEFT JOIN  STURNO T WITH (NOLOCK) ON T.CODTURNO = SHF.CODTURNO AND T.CODTIPOCURSO =  SHF.CODTIPOCURSO                            
 LEFT JOIN  SBOLSAALUNO SB WITH (NOLOCK) on SB.RA = SPL.RA and SPL.IDPERLET = SB.IDPERLET and sb.codcoligada    = spl.CODCOLIGADA  -- and SB.ATIVA = ''S''             
 LEFT JOIN  SBOLSA bol WITH (NOLOCK) on SB.CODBOLSA = bol.CODBOLSA and bol.CODCOLIGADA =  SB.CODCOLIGADA                                   
    
 LEFT JOIN  STIPOMATRICULA STM WITH (NOLOCK) ON STM.CODTIPOMAT = SPL.CODTIPOMAT                            
 LEFT JOIN  STIPOINGRESSO STI WITH (NOLOCK) ON STI.CODTIPOINGRESSO = SHA.CODTIPOINGRESSO AND STI.CODTIPOCURSO = SHF.CODTIPOCURSO                            
 LEFT JOIN  SCAMPUS CPS WITH (NOLOCK) ON CPS.CODCAMPUS = SHA.CODCAMPUS                           
  LEFT JOIN (SELECT MAX(CODPERIODO) PERIODO,                          
          CODGRADE,                          
          CODCURSO,                          
          CODHABILITACAO,                          
          CODCOLIGADA                          
         FROM   SPERIODO (NOLOCK)                          
   WHERE  CODPERIODO <> 99                          
         GROUP  BY CODGRADE,                          
          CODCURSO,                          
          CODHABILITACAO,                          
          CODCOLIGADA) SGRADE                          
      ON SHF.CODCOLIGADA = SGRADE.CODCOLIGADA                          
      AND SHF.CODCURSO = SGRADE.CODCURSO                          
  AND SHF.CODHABILITACAO = SGRADE.CODHABILITACAO                          
      AND SHF.CODGRADE = SGRADE.CODGRADE             
               
                           
   ')       m    
    
    
--   where ra = '00358635'