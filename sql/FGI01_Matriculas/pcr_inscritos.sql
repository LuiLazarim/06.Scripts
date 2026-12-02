--CREATE OR ALTER procedure PRC_GI_INSCRITOS_FINALIZACOES as                                      
    
DROP table TB_GI_FAM_INSCRICOES_2025               
     
 IF OBJECT_ID('tempdb..#BASE') IS NOT NULL DROP TABLE #BASE;    
    
SELECT *,    
    TRY_CONVERT(DATE, DATA_INSCRICAO, 103) AS DATA_INSCRICAO_DATE,    
    REPLACE(REPLACE(REPLACE(CODPERLET,'E',''),'S',''),'P','') AS CODPERLET_TRATADO    
INTO #BASE    
FROM VW_GI_INSCRICOES_2022 WITH (NOLOCK)    
WHERE REPLACE(REPLACE(REPLACE(CODPERLET,'E',''),'S',''),'P','')     
      IN ('2022/1','2022/2','2023/1','2023/2','2024/1','2024/2','2025/1','2025/2','2026/1','2026/2');    
    
CREATE INDEX IX_BASE_1 ON #BASE (NUMERO_INSCRICAO, IDPERLET);    
CREATE INDEX IX_BASE_2 ON #BASE (DATA_INSCRICAO_DATE);    
    
IF OBJECT_ID('tempdb..#PSLEAD') IS NOT NULL DROP TABLE #PSLEAD;    
    
SELECT     
    CASE     
        WHEN CODPSINSCRICAO IS NULL THEN CODPSLEAD     
        ELSE CODPSINSCRICAO     
    END AS CODPSINSCRICAO,    
    UTMCAMPAIGN,    
    UTMMEDIUM,    
    UTMSOURCE,    
    CONSULTORORIGEM,    
    IDCONSULTOR,    
    RECCREATEDON    
INTO #PSLEAD    
FROM dbpsfam..PSLEAD WITH (NOLOCK);    
    
CREATE INDEX IX_PSLEAD_1 ON #PSLEAD (CODPSINSCRICAO, RECCREATEDON);    
    
SELECT DISTINCT          
    a119.PROCESSO_SELETIVO,                                      
    a119.NUMERO_INSCRICAO,             
    PSLEAD.CODPSINSCRICAO,          
    a119.CPF,                                      
    a119.CODPERLET,                                      
    a119.STATUS_INSCRICAO,                                      
    a119.APROVADO,                                      
    a119.DATA_INSCRICAO,                                      
    a119.CIDADE,                                      
    a119.ESTADO,                                      
    a119.FORMA_INGRESSO,                                      
    a119.CURSO,                                      
    a119.TURNO,                                      
    a119.CONVENIO,                                      
    a119.[STATUS REQ. AVALIACAO],                                      
    a119.[STATUS REQ. DOCUMENTAÇÃO],                                      
    a119.[STATUS REQ. ENEM],                                      
    a119.[STATUS REQ. HISTÓRICO],                                      
    a119.[STATUS REQ. DOCUMENTAÇÃO DE MATRÍCULA],                                      
    
    ISNULL(a119.CUPOM_PROMOCIONAL,PSLEAD.IDCONSULTOR)  AS CUPOM_PROMOCIONAL,                                      
    PSLEAD.CONSULTORORIGEM,                                      
    
    m.UTMSOURCE,                                      
    m.DESCRICAO,                                      
    
    PSEMPRESA.NOMEFANTASIA AS EMPRESA_PARCEIRA,                                      
    PSINSTITUICAOENSINOMEDIO.COLEGIO,                                      
    
    a119.[TAXA DE INSCRICAO],                                      
    a119.nome,                                      
    
    PSLEAD.RECCREATEDON AS DATA_INSCRICAO_INSCOMP,                                      
    PSINSCRICAO.RECCREATEDON AS DATA_INSCRICAO_COMP,                                      
    PSAPROVACAO.RECCREATEDON AS DATAAPROVACAO,                                      
    PSCONTRATO.RECCREATEDON AS DT_PRE_MATRICULA,                                      
    
    CASE     
        WHEN a119.CURSO = 'Medicina' THEN PSLANBAIXA.DATABAIXA      
    END AS DT_PG_TAXA_INSC,                                      
    
    PSPESSOA.DTNASCIMENTO,                                      
    PSENDERECO.ENDERECO AS RUA,                                      
    PSPESSOA.ESTADONATAL,                                      
    PSPESSOA.SEXO,                                      
    PSCORRACA.NOME AS ETNIA,                                      
    PSENDERECO.CEP,                                      
    a119.EMAIL,                                      
    
    CASE                                       
        WHEN a119.PROCESSO_SELETIVO LIKE '%MOOCA%' THEN 'CAMPUS MOOCA'                                      
        WHEN a119.PROCESSO_SELETIVO LIKE '%PAULISTA%' THEN 'CAMPUS PAULISTA'                                      
        ELSE a119.PROCESSO_SELETIVO                                      
    END AS CAMPUS,                                      
    
    CASE     
        WHEN ISNULL(a119.CUPOM_PROMOCIONAL,PSLEAD.IDCONSULTOR) LIKE '%campanha_modo_turbo%'     
        THEN 'campanha_modo_turbo'     
        ELSE '-'     
    END AS CAMPANHA,                                      
    
    VIITF.INSTITUICAO,                                      
    a119.TELEFONE,                            
    
    PSPROGRAMAPARCEIRO.CNPJ,                                      
    PSPROGRAMAPARCEIRO.RAZAOSOCIAL,                                      
    PSCONSULTORPARCEIRO.NOME AS NOME_CONSULTOR_PARCEIRO,                   
    
    PSSISTEMA.NOME AS IDENTIFICACAO,                                      
    PSLEAD.UTMCAMPAIGN,                                      
    PSLEAD.UTMMEDIUM,                                      
    
    PSPESSOA.ENSINOMEDIOEJA,                        
    PSPESSOA.SERIE,                      
    
    SCAMPUS.DESCRICAO AS [CAMPUS/POLO],                  
    
    CASE     
        WHEN PSINSCRICAO.TREINEIRO = 1 THEN 'TREINEIRO'     
        ELSE '-'     
    END AS TREINEIRO     
     
INTO TB_GI_FAM_INSCRICOES_2025    
    
FROM #BASE a119    
    
LEFT JOIN dbpsfam..PSINSCRICAO WITH (NOLOCK)    
    ON PSINSCRICAO.CODPSINSCRICAO = a119.NUMERO_INSCRICAO    
    AND PSINSCRICAO.IDPERLET = a119.IDPERLET    
    
LEFT JOIN #PSLEAD PSLEAD    
    ON PSLEAD.CODPSINSCRICAO = a119.NUMERO_INSCRICAO    
    AND PSLEAD.RECCREATEDON >= a119.DATA_INSCRICAO_DATE    
    AND PSLEAD.RECCREATEDON < DATEADD(DAY,1,a119.DATA_INSCRICAO_DATE)    
    
LEFT JOIN TB_GI_FAM_LEADS_MIDIA m WITH (NOLOCK)    
    ON m.CODPSINSCRICAO = a119.NUMERO_INSCRICAO    
    AND m.IDPERLET_INSCRICAO = a119.IDPERLET    
    
LEFT JOIN dbpsfam..PSPESSOA WITH (NOLOCK)    
    ON PSPESSOA.CODPSPESSOA = PSINSCRICAO.CODPSPESSOA    
    
LEFT JOIN DBPSFAM..PSENDERECO WITH (NOLOCK)    
    ON PSENDERECO.CODPSPESSOA = PSPESSOA.CODPSPESSOA    
    
LEFT JOIN DBPSFAM..PSCORRACA WITH (NOLOCK)    
    ON PSCORRACA.CODPSCORRACA = PSPESSOA.CODPSCORRACA    
    
LEFT JOIN DBPSFAM..PSINSTITUICAOENSINOMEDIO WITH (NOLOCK)    
    ON PSINSTITUICAOENSINOMEDIO.CODPSUSUARIO = PSPESSOA.CODPSUSUARIO    
    
LEFT JOIN DBPSFAM..PSBOLSADOCUMENTOVALIDACAO WITH (NOLOCK)    
    ON PSBOLSADOCUMENTOVALIDACAO.CODCOLIGADA = PSINSCRICAO.CODCOLIGADA    
    AND PSBOLSADOCUMENTOVALIDACAO.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO    
    
LEFT JOIN DBPSFAM..PSEMPRESA WITH (NOLOCK)    
    ON PSEMPRESA.CODCOLIGADA = PSBOLSADOCUMENTOVALIDACAO.CODCOLIGADA    
    AND REPLACE(REPLACE(REPLACE(PSEMPRESA.CNPJ,'.',''),'-',''),'/','') = PSBOLSADOCUMENTOVALIDACAO.DOCUMENTO    
    
LEFT JOIN DBPSFAM.dbo.PSAPROVACAO WITH (NOLOCK)    
    ON PSAPROVACAO.CODPSAPROVACAO = PSINSCRICAO.CODPSAPROVACAO    
    
LEFT JOIN dbpsfam..PSCONTRATO WITH (NOLOCK)    
    ON PSCONTRATO.CODPSINSCRICAO = a119.NUMERO_INSCRICAO    
    AND PSCONTRATO.STATUS = 1    
    
LEFT JOIN DBPSFAM.dbo.PSLAN PSLANINSCRICAO WITH (NOLOCK)    
    ON PSLANINSCRICAO.CODPSINSCRICAO = a119.NUMERO_INSCRICAO    
    
LEFT JOIN DBPSFAM.dbo.PSLANBAIXA PSLANBAIXA WITH (NOLOCK)    
    ON PSLANBAIXA.CODPSLAN = PSLANINSCRICAO.CODPSLAN    
    
LEFT JOIN TB_GI_INSCRICOES_IES_TRANSF_PORTADOR_INSC VIITF WITH (NOLOCK)    
    ON VIITF.CODPSINSCRICAO = a119.NUMERO_INSCRICAO    
    AND VIITF.IDPERLET = a119.IDPERLET    
    
LEFT JOIN DBPSFAM..PSCONSULTORPARCEIRO WITH (NOLOCK)    
    ON RTRIM(LTRIM(SUBSTRING(PSCONSULTORPARCEIRO.IDCONSULTOR,    
        CHARINDEX('_',PSCONSULTORPARCEIRO.IDCONSULTOR)+1,100)))    
    =    
    RTRIM(LTRIM(SUBSTRING(ISNULL(PSLEAD.CONSULTORORIGEM,PSLEAD.IDCONSULTOR),    
        CHARINDEX('_',ISNULL(PSLEAD.CONSULTORORIGEM,PSLEAD.IDCONSULTOR))+1,100)))    
    
LEFT JOIN DBPSFAM..PSPROGRAMAPARCEIRO WITH (NOLOCK)    
    ON PSPROGRAMAPARCEIRO.CODPSPROGRAMAPARCEIRO = PSCONSULTORPARCEIRO.CODPSPROGRAMAPARCEIRO    
    
LEFT JOIN DBPSFAM..PSSISTEMA WITH (NOLOCK)    
    ON PSSISTEMA.CODPSSISTEMA = PSINSCRICAO.CODPSSISTEMA    
    
LEFT JOIN OPENQUERY([DTOTVS01],'SELECT * FROM SCAMPUS WITH (NOLOCK)') SCAMPUS    
    ON SCAMPUS.CODCAMPUS = PSINSCRICAO.CODCAMPUS;