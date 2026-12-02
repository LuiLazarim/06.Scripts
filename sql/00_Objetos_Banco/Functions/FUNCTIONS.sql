USE DB_INFO_GERENCIAIS_FAM;
GO

CREATE OR ALTER FUNCTION dbo.FN_LIMPA_CPF (@CPF_SUJO VARCHAR(20))

RETURNS VARCHAR(11)
AS
BEGIN
    DECLARE @CPF_LIMPO VARCHAR(20);
    SET @CPF_LIMPO = REPLACE(REPLACE(REPLACE(@CPF_SUJO, '.', ''), '-', ''), '/', '');
    RETURN @CPF_LIMPO;
END;
GO

CREATE OR ALTER FUNCTION dbo.FN_LIMPA_TELEFONE (@telefone VARCHAR(50))
RETURNS VARCHAR(50)
AS
BEGIN
    DECLARE @telefoneLimpo VARCHAR(50);
    
    SET @telefone = ISNULL(@telefone, '');

    SET @telefoneLimpo = REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(@telefone, ' ', ''), '-', ''), '(', ''), ')', ''), '+', ''), '.', '');

    RETURN @telefoneLimpo;
END;
GO

CREATE OR ALTER FUNCTION dbo.FN_VALIDA_CELULAR (@telefone VARCHAR(50))
RETURNS BIT
AS
BEGIN
    DECLARE @apenasNumeros VARCHAR(50);
    DECLARE @valido BIT = 0;
	SET @apenasNumeros = dbo.FN_LIMPA_TELEFONE(@telefone);
	IF LEN(@apenasNumeros) = 11 AND SUBSTRING(@apenasNumeros, 3, 1) = '9'
    BEGIN
        SET @valido = 1;
    END
    RETURN @valido;
END;
GO

CREATE OR ALTER FUNCTION dbo.FN_LIMPA_EMAIL (@email VARCHAR(255))
RETURNS VARCHAR(255)
AS
BEGIN
    DECLARE @emailLimpo VARCHAR(255);
    
    SET @email = ISNULL(@email, '');

    -- Converte para min�sculo, remove espa�os em branco e eventuais quebras de linha (Enter)
    SET @emailLimpo = LOWER(
                        REPLACE(
                            REPLACE(
                                REPLACE(LTRIM(RTRIM(@email)), ' ', ''), 
                            CHAR(13), ''), 
                        CHAR(10), '')
                      );

    RETURN @emailLimpo;
END;
GO

CREATE OR ALTER FUNCTION dbo.FN_VALIDA_EMAIL (@email VARCHAR(255))
RETURNS BIT
AS
BEGIN
    DECLARE @valido BIT = 0;
    DECLARE @emailLimpo VARCHAR(255);
    
    -- J� chama a fun��o de limpeza pra n�o testar lixo
    SET @emailLimpo = dbo.FN_LIMPA_EMAIL(@email);

    -- Regras de valida��o estrutural
    IF @emailLimpo LIKE '%_@__%.__%' -- Tem que ter caracteres antes do @, entre o @ e o ., e depois do .
       AND LEN(@emailLimpo) - LEN(REPLACE(@emailLimpo, '@', '')) = 1 -- Exatamente UM arroba
       AND CHARINDEX('.', @emailLimpo, CHARINDEX('@', @emailLimpo)) - CHARINDEX('@', @emailLimpo) > 1 -- O ponto n�o pode vir logo depois do @
       AND @emailLimpo NOT LIKE '%..%' -- Nada de pontos consecutivos (ex: fulano@gmail..com)
       AND @emailLimpo NOT LIKE '.%'   -- N�o pode come�ar com ponto
       AND @emailLimpo NOT LIKE '%.'   -- N�o pode terminar com ponto
    BEGIN
        SET @valido = 1;
    END

    RETURN @valido;
END;
GO

CREATE OR ALTER FUNCTION dbo.FN_NOME_PROPRIO (@Texto VARCHAR(255))
RETURNS VARCHAR(255)
AS
BEGIN
    -- Se vier nulo, devolve nulo e segue o jogo
    IF @Texto IS NULL RETURN NULL;

    DECLARE @Resultado VARCHAR(255) = LOWER(LTRIM(RTRIM(@Texto)));
    DECLARE @Pos INT = 1;

    -- Maiúscula na primeiríssima letra
    SET @Resultado = STUFF(@Resultado, 1, 1, UPPER(LEFT(@Resultado, 1)));

    -- Varre os espaços para dar "Upper" na letra seguinte
    WHILE CHARINDEX(' ', @Resultado, @Pos) > 0
    BEGIN
        SET @Pos = CHARINDEX(' ', @Resultado, @Pos) + 1;
        SET @Resultado = STUFF(@Resultado, @Pos, 1, UPPER(SUBSTRING(@Resultado, @Pos, 1)));
    END

    RETURN @Resultado;
END
GO

CREATE OR ALTER FUNCTION dbo.FN_EXTRAIR_NUMEROS (@texto VARCHAR(MAX))
RETURNS VARCHAR(MAX)
AS
BEGIN
    -- Enquanto existir algo que NÃO seja um número (0-9)
    WHILE PATINDEX('%[^0-9]%', @texto) > 0
    BEGIN
        -- Substitui esse caractere intruso por nada ('')
        SET @texto = STUFF(@texto, PATINDEX('%[^0-9]%', @texto), 1, '')
    END
    
    RETURN @texto
END
GO

