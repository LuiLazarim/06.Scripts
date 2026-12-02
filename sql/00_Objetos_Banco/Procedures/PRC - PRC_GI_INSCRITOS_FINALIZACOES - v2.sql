USE DB_INFO_GERENCIAIS_FAM;
GO

CREATE OR ALTER PROCEDURE PRC_GI_INSCRITOS_FINALIZACOES_V2 AS                                          
BEGIN        
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        -- ========================================================================================
        -- Bloco 1 - Preparação das Tabelas Temporárias (Com Índices Otimizados)
        -- ========================================================================================
        IF OBJECT_ID('tempdb..#BASE') IS NOT NULL DROP TABLE #BASE;        
        IF OBJECT_ID('tempdb..#PSLEAD') IS NOT NULL DROP TABLE #PSLEAD;
        IF OBJECT_ID('tempdb..#SCAMPUS') IS NOT NULL DROP TABLE #SCAMPUS;

        SELECT 
            *, 
            TRY_CONVERT(DATE, DATA_INSCRICAO, 103) AS DATA_INSCRICAO_DATE
        INTO #BASE        
        FROM VW_GI_INSCRICOES_2022 (NOLOCK)        
        WHERE REPLACE(REPLACE(REPLACE(CODPERLET,'E',''),'S',''),'P','') IN ('2025/1','2025/2','2026/1','2026/2','2027/1');        
        
        CREATE CLUSTERED INDEX CIX_BASE ON #BASE (NUMERO_INSCRICAO, IDPERLET);        
        CREATE NONCLUSTERED INDEX IX_BASE_DATA ON #BASE (DATA_INSCRICAO_DATE);        
        
        SELECT         
            ISNULL(CODPSINSCRICAO, CODPSLEAD) AS CODPSINSCRICAO,        
            UTMCAMPAIGN,        
            UTMMEDIUM,        
            UTMSOURCE,        
            CONSULTORORIGEM,        
            IDCONSULTOR,        
            RECCREATEDON        
        INTO #PSLEAD        
        FROM DBPSFAM.dbo.PSLEAD (NOLOCK);        
        
        CREATE CLUSTERED INDEX CIX_PSLEAD ON #PSLEAD (CODPSINSCRICAO, RECCREATEDON);        
        
        SELECT CODCAMPUS, DESCRICAO 
        INTO #SCAMPUS 
        FROM OPENQUERY([DTOTVS02], 'SELECT CODCAMPUS, DESCRICAO FROM SCAMPUS (NOLOCK)');
        
        CREATE CLUSTERED INDEX CIX_SCAMPUS ON #SCAMPUS (CODCAMPUS);

        -- ========================================================================================
        -- Bloco 2 - Gerenciamento DDL/DML Seguro
        -- ========================================================================================
        IF OBJECT_ID('dbo.TB_GI_FAM_INSCRICOES_2025', 'U') IS NULL
        BEGIN
            SELECT TOP 0 1 AS Placeholder INTO TB_GI_FAM_INSCRICOES_2025;
        END
        ELSE
        BEGIN
            TRUNCATE TABLE TB_GI_FAM_INSCRICOES_2025;
        END

        -- ========================================================================================
        -- Bloco 3 - Inserção Consolidada
        -- ========================================================================================
        INSERT INTO TB_GI_FAM_INSCRICOES_2025
        SELECT DISTINCT              
            B.PROCESSO_SELETIVO,                                           
            B.NUMERO_INSCRICAO,                 
            L.CODPSINSCRICAO,              
            B.CPF,                                           
            B.CODPERLET,                                           
            B.STATUS_INSCRICAO,                                           
            B.APROVADO,                                           
            B.DATA_INSCRICAO,                                           
            B.CIDADE,                                           
            B.ESTADO,                                           
            B.FORMA_INGRESSO,                                           
            B.CURSO,                                           
            B.TURNO,                                           
            B.CONVENIO,                                           
            B.[STATUS REQ. AVALIACAO],                                           
            B.[STATUS REQ. DOCUMENTAÇÃO],                                           
            B.[STATUS REQ. ENEM],                                           
            B.[STATUS REQ. HISTÓRICO],                                           
            B.[STATUS REQ. DOCUMENTAÇÃO DE MATRÍCULA],                                           
            ISNULL(B.CUPOM_PROMOCIONAL, L.IDCONSULTOR) AS CUPOM_PROMOCIONAL,                                           
            L.CONSULTORORIGEM,                                           
            M.UTMSOURCE,                                           
            M.DESCRICAO,                                           
            EMP.NOMEFANTASIA AS EMPRESA_PARCEIRA,                                           
            IEM.COLEGIO,                                           
            B.[TAXA DE INSCRICAO],                                           
            B.nome,                                           
            L.RECCREATEDON AS DATA_INSCRICAO_INSCOMP,                                           
            PI.RECCREATEDON AS DATA_INSCRICAO_COMP,                                           
            PA.RECCREATEDON AS DATAAPROVACAO,                                           
            PC.RECCREATEDON AS DT_PRE_MATRICULA,                                           
            CASE WHEN B.CURSO = 'Medicina' THEN PBX.DATABAIXA END AS DT_PG_TAXA_INSC,                                           
            PP.DTNASCIMENTO,                                           
            PE.ENDERECO AS RUA,                                           
            PP.ESTADONATAL,                                           
            PP.SEXO,                                           
            PCOR.NOME AS ETNIA,                                           
            PE.CEP,                                           
            B.EMAIL,                                           
            CASE                                             
                WHEN B.PROCESSO_SELETIVO LIKE '%MOOCA%' THEN 'CAMPUS MOOCA'                                           
                WHEN B.PROCESSO_SELETIVO LIKE '%PAULISTA%' THEN 'CAMPUS PAULISTA'                                           
                ELSE B.PROCESSO_SELETIVO                                           
            END AS CAMPUS,                                           
            CASE          
                WHEN ISNULL(B.CUPOM_PROMOCIONAL, L.IDCONSULTOR) LIKE '%campanha_modo_turbo%' THEN 'campanha_modo_turbo'          
                ELSE '-'          
            END AS CAMPANHA,                                           
            VIITF.INSTITUICAO,                                           
            B.TELEFONE,                                
            PPRC.CNPJ,                                           
            PPRC.RAZAOSOCIAL,                                           
            PCP.NOME AS NOME_CONSULTOR_PARCEIRO,                               
            PSIST.NOME AS IDENTIFICACAO,                                           
            L.UTMCAMPAIGN,                                           
            L.UTMMEDIUM,                                           
            PP.ENSINOMEDIOEJA,                             
            PP.SERIE,                          
            SC.DESCRICAO AS [CAMPUS/POLO],                      
            CASE WHEN PI.TREINEIRO = 1 THEN 'TREINEIRO' ELSE '-' END AS TREINEIRO         
        FROM #BASE B        
        LEFT JOIN DBPSFAM.dbo.PSINSCRICAO PI (NOLOCK)        
            ON PI.CODPSINSCRICAO = B.NUMERO_INSCRICAO        
            AND PI.IDPERLET = B.IDPERLET        
        LEFT JOIN #PSLEAD L        
            ON L.CODPSINSCRICAO = B.NUMERO_INSCRICAO        
            AND L.RECCREATEDON >= B.DATA_INSCRICAO_DATE        
            AND L.RECCREATEDON < DATEADD(DAY, 1, B.DATA_INSCRICAO_DATE)        
        LEFT JOIN dbo.TB_GI_FAM_LEADS_MIDIA M (NOLOCK)        
            ON M.CODPSINSCRICAO = B.NUMERO_INSCRICAO        
            AND M.IDPERLET_INSCRICAO = B.IDPERLET        
        LEFT JOIN DBPSFAM.dbo.PSPESSOA PP (NOLOCK)        
            ON PP.CODPSPESSOA = PI.CODPSPESSOA        
        LEFT JOIN DBPSFAM.dbo.PSENDERECO PE (NOLOCK)        
            ON PE.CODPSPESSOA = PP.CODPSPESSOA        
        LEFT JOIN DBPSFAM.dbo.PSCORRACA PCOR (NOLOCK)        
            ON PCOR.CODPSCORRACA = PP.CODPSCORRACA        
        LEFT JOIN DBPSFAM.dbo.PSINSTITUICAOENSINOMEDIO IEM (NOLOCK)        
            ON IEM.CODPSUSUARIO = PP.CODPSUSUARIO        
        LEFT JOIN DBPSFAM.dbo.PSBOLSADOCUMENTOVALIDACAO PBDV (NOLOCK)        
            ON PBDV.CODCOLIGADA = PI.CODCOLIGADA        
            AND PBDV.CODPSINSCRICAO = PI.CODPSINSCRICAO        
        LEFT JOIN DBPSFAM.dbo.PSEMPRESA EMP (NOLOCK)        
            ON EMP.CODCOLIGADA = PBDV.CODCOLIGADA        
            AND REPLACE(REPLACE(REPLACE(EMP.CNPJ,'.',''),'-',''),'/','') = PBDV.DOCUMENTO        
        LEFT JOIN DBPSFAM.dbo.PSAPROVACAO PA (NOLOCK)        
            ON PA.CODPSAPROVACAO = PI.CODPSAPROVACAO        
        LEFT JOIN DBPSFAM.dbo.PSCONTRATO PC (NOLOCK)        
            ON PC.CODPSINSCRICAO = B.NUMERO_INSCRICAO        
            AND PC.STATUS = 1        
        LEFT JOIN DBPSFAM.dbo.PSLAN PLAN_INSC (NOLOCK)        
            ON PLAN_INSC.CODPSINSCRICAO = B.NUMERO_INSCRICAO        
        LEFT JOIN DBPSFAM.dbo.PSLANBAIXA PBX (NOLOCK)        
            ON PBX.CODPSLAN = PLAN_INSC.CODPSLAN        
        LEFT JOIN dbo.TB_GI_INSCRICOES_IES_TRANSF_PORTADOR_INSC VIITF (NOLOCK)        
            ON VIITF.CODPSINSCRICAO = B.NUMERO_INSCRICAO        
            AND VIITF.IDPERLET = B.IDPERLET        
        LEFT JOIN DBPSFAM.dbo.PSCONSULTORPARCEIRO PCP (NOLOCK)        
            -- Prevenção Crítica: Forçado o COLLATE DATABASE_DEFAULT para evitar erros de Collation em operações de string dentro do Join
            ON LTRIM(RTRIM(SUBSTRING(PCP.IDCONSULTOR, CHARINDEX('_', PCP.IDCONSULTOR) + 1, 100))) COLLATE DATABASE_DEFAULT 
            = LTRIM(RTRIM(SUBSTRING(ISNULL(L.CONSULTORORIGEM, L.IDCONSULTOR), CHARINDEX('_', ISNULL(L.CONSULTORORIGEM, L.IDCONSULTOR)) + 1, 100))) COLLATE DATABASE_DEFAULT        
        LEFT JOIN DBPSFAM.dbo.PSPROGRAMAPARCEIRO PPRC (NOLOCK)        
            ON PPRC.CODPSPROGRAMAPARCEIRO = PCP.CODPSPROGRAMAPARCEIRO        
        LEFT JOIN DBPSFAM.dbo.PSSISTEMA PSIST (NOLOCK)        
            ON PSIST.CODPSSISTEMA = PI.CODPSSISTEMA        
        LEFT JOIN #SCAMPUS SC        
            ON SC.CODCAMPUS = PI.CODCAMPUS;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO