USE OCR;
GO

SELECT
    Protocolo,
    Canal_Atendimento,
    Campanha,
    CPF,
    Assunto_atendimento,
    Pergunta,
    Inicio_atendimento,
    Fim_atendimento,
    Cliente,
    Telefone_cli1,
    Telefone_cli2,
    Telefone_cli3
FROM Vw_Atendimentos_OpFAM
WHERE Fim_atendimento > '2025-01-01' 