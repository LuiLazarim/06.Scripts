/*******************************************************************
 * SCRIPT DE HOMOLOGAÇÃO DE ACESSO
 * Banco:   DB_INFO_GERENCIAIS_FAM
 * Usuário: USR_INFO_GERENCIAIS_FAM
 *
 * Instrução: Pressione CTRL+T (Resultados para Texto) antes de executar.
 *******************************************************************/

PRINT '=======================================================';
PRINT 'INÍCIO DO RELATÓRIO DE HOMOLOGAÇÃO';
PRINT 'Banco de Teste: ' + DB_NAME();
PRINT 'Usuário Atual: ' + SUSER_NAME();
PRINT 'Data: ' + CONVERT(VARCHAR, GETDATE(), 120);
PRINT '=======================================================';
GO

-- Garante que estamos no banco correto
USE DB_INFO_GERENCIAIS_FAM;
GO

PRINT '';
PRINT '--- TESTE 1: Permissões DDL/DML (Gestão de Tabelas) ---';

-- Limpeza de segurança (caso o script tenha falhado antes)
BEGIN TRY
    IF OBJECT_ID('dbo.TesteHomologacaoFAM', 'U') IS NOT NULL
    BEGIN
        DROP TABLE dbo.TesteHomologacaoFAM;
        PRINT '[INFO] Limpeza da tabela de teste anterior... OK';
    END
END TRY
BEGIN CATCH
    PRINT '[AVISO] Falha ao tentar limpar tabela de teste antiga: ' + ERROR_MESSAGE();
END CATCH
GO

-- Bloco principal de teste DDL/DML
BEGIN TRY
    PRINT '[RUN] Testando CREATE TABLE...';
    CREATE TABLE dbo.TesteHomologacaoFAM (
        ID INT PRIMARY KEY,
        Descricao VARCHAR(100),
        DataTeste DATETIME DEFAULT GETDATE()
    );

    PRINT '[RUN] Testando INSERT...';
    INSERT INTO dbo.TesteHomologacaoFAM (ID, Descricao) VALUES (1, 'Validacao OK');
    PRINT '-> (1 linha inserida)';

    PRINT '[RUN] Testando SELECT (leitura própria)...';
    SELECT * FROM dbo.TesteHomologacaoFAM;

    PRINT '[RUN] Testando DELETE...';
    DELETE FROM dbo.TesteHomologacaoFAM WHERE ID = 1;
    PRINT '-> (1 linha deletada)';

    PRINT '[RUN] Testando DROP TABLE...';
    DROP TABLE dbo.TesteHomologacaoFAM;
    
    PRINT '>>> [PASS] TESTE 1: Permissões DDL/DML validadas com SUCESSO.';
END TRY
BEGIN CATCH
    PRINT '!!! [FAIL] TESTE 1: Falha nas permissões DDL/DML.';
    PRINT '!!! Erro: ' + ERROR_MESSAGE();
    
    -- Tenta limpar a tabela se a falha ocorreu *depois* da criação
    IF OBJECT_ID('dbo.TesteHomologacaoFAM', 'U') IS NOT NULL
        DROP TABLE dbo.TesteHomologacaoFAM;
END CATCH
GO

PRINT '';
PRINT '--- TESTE 2: Acesso Leitura (SELECT) - TOTVS RM ---';
BEGIN TRY
    PRINT '[RUN] Acessando Linked Server [DTOTVS01].[...].dbo.SMATRICULA...';
    SELECT TOP 5 IDTURMADISC, RA, CODSTATUS FROM [DTOTVS01].[CKGWZO_170332_RM_PD].dbo.SMATRICULA;
    PRINT '>>> [PASS] TESTE 2: Acesso ao TOTVS RM validado com SUCESSO.';
END TRY
BEGIN CATCH
    PRINT '!!! [FAIL] TESTE 2: Falha ao acessar o TOTVS RM.';
    PRINT '!!! Erro: ' + ERROR_MESSAGE();
END CATCH
GO

PRINT '';
PRINT '--- TESTE 3: Acesso Leitura (SELECT) - Catracas ---';
BEGIN TRY
    PRINT '[RUN] Acessando Banco [DBINTAcesso].dbo.AC002001...';
    SELECT TOP 5 CONTROLE, MATRC, TIPOCART FROM DBINTAcesso.dbo.AC002001;
    PRINT '>>> [PASS] TESTE 3: Acesso ao Banco Catracas validado com SUCESSO.';
END TRY
BEGIN CATCH
    PRINT '!!! [FAIL] TESTE 3: Falha ao acessar o Banco Catracas.';
    PRINT '!!! Erro: ' + ERROR_MESSAGE();
END CATCH
GO

PRINT '';
PRINT '--- TESTE 4: Acesso Leitura (SELECT) - Inscrições ---';
BEGIN TRY
    PRINT '[RUN] Acessando Banco [DBPSFAM].dbo.PSINSCRICAO...';
    SELECT TOP 5 CODPSINSCRICAO, CODCOLIGADA, CODPSPESSOA FROM DBPSFAM.dbo.PSINSCRICAO;
    PRINT '>>> [PASS] TESTE 4: Acesso ao Banco Inscrições validado com SUCESSO.';
END TRY
BEGIN CATCH
    PRINT '!!! [FAIL] TESTE 4: Falha ao acessar o Banco Inscrições.';
    PRINT '!!! Erro: ' + ERROR_MESSAGE();
END CATCH
GO

PRINT '';
PRINT '=======================================================';
PRINT 'FIM DO RELATÓRIO DE HOMOLOGAÇÃO';
PRINT '=======================================================';