USE DB_INFO_GERENCIAIS_FAM;
GO

CREATE OR ALTER VIEW VW_GI_INSCRICOES_IES_TRANSF_PORTADOR_INSC AS                      
SELECT DISTINCT                      
    PP.NOME,                      
    PI.CODPSINSCRICAO AS NUMERO_INSCRICAO,                      
    SPL.CODPERLET,                      
    PI.IDPERLET,                      
    PI.CODPSINSCRICAO,                      
    M.PROCESSO_SELETIVO AS MODADLIDADE, -- Mantido o typo original para não quebrar o downstream do Python/Power BI                      
    M.STATUS_INSCRICAO AS STATUS_MATRICULA,                      
    M.FORMA_INGRESSO,                      
    M.APROVADO AS APROVADOS,                      
    CASE 
        WHEN PSI.NOME <> 'CANCELADA' AND PC.STATUS IS NOT NULL THEN 'PRÉ MATRICULADO' 
        ELSE PSI.NOME 
    END AS STATUS_INSCRICAO,                       
    CASE 
        WHEN PSA.DESCRICAO = 'APROVADO' THEN 'SIM' 
        ELSE 'NÃO' 
    END AS APROVADO,                      
    PI.RECCREATEDON AS DT_INSCRICAO,                      
    SC.NOME AS CURSO,                     
    '-' AS EMAIL,                      
    '-' AS TELEFONE,                      
    PRA.instituicao                      
FROM DBPSFAM.dbo.PSREQANALISE PRA (NOLOCK)                      
INNER JOIN DBPSFAM.dbo.PSREQUISITOS PR (NOLOCK)                      
    ON PRA.CODPSREQUISITOS = PR.CODPSREQUISITOS                      
INNER JOIN DBPSFAM.dbo.PSINSCRICAO PI (NOLOCK)                      
    ON PI.CODPSINSCRICAO = PR.CODPSINSCRICAO                      
INNER JOIN DBPSFAM.dbo.PSPESSOA PP (NOLOCK)                      
    ON PP.CODPSPESSOA = PI.CODPSPESSOA                      
-- Fim do SELECT *: Trazendo apenas a carga necessária do Linked Server
INNER JOIN OPENQUERY([DTOTVS02], 'SELECT IDPERLET, CODPERLET FROM SPLETIVO (NOLOCK)') SPL                      
    ON SPL.IDPERLET = PI.IDPERLET                      
INNER JOIN OPENQUERY([DTOTVS02], 'SELECT CODTIPOCURSO FROM STIPOCURSO (NOLOCK)') STC                      
    ON STC.CODTIPOCURSO = PI.CODTIPOCURSO                      
INNER JOIN OPENQUERY([DTOTVS02], 'SELECT CODCURSO, NOME FROM SCURSO (NOLOCK)') SC                      
    ON SC.CODCURSO = PI.CODCURSO                      
LEFT JOIN DBPSFAM.dbo.PSSTATUSINSCRICAO PSI (NOLOCK) 
    ON PSI.CODPSSTATUSINSCRICAO = PI.CODPSSTATUSINSCRICAO                      
LEFT JOIN DBPSFAM.dbo.PSAPROVACAO PA (NOLOCK) 
    ON PA.CODPSAPROVACAO = PI.CODPSAPROVACAO                      
LEFT JOIN DBPSFAM.dbo.PSSTATUSAPROVACAO PSA (NOLOCK) 
    ON PSA.CODPSSTATUSAPROVACAO = PA.CODPSSTATUSAPROVACAO                      
LEFT JOIN DBPSFAM.dbo.PSCONTRATO PC (NOLOCK)                  
    ON PC.CODPSINSCRICAO = PI.CODPSINSCRICAO 
    AND PC.CODBOLSA = PI.CODBOLSA 
    AND PC.CODCOLIGADA = PI.CODCOLIGADA                      
LEFT JOIN dbo.VW_GI_INSCRICOES_2022 M (NOLOCK)                  
    ON M.NUMERO_INSCRICAO = PI.CODPSINSCRICAO 
    AND M.IDPERLET = PI.IDPERLET                       
WHERE PRA.instituicao IS NOT NULL                       
  AND REPLACE(REPLACE(REPLACE(LTRIM(RTRIM(SPL.CODPERLET)), 'E', ''), 'S', ''), 'P', '') IN ('2024/1', '2024/2', '2025/1', '2025/2', '2026/1', '2026/2','2027/1');
GO