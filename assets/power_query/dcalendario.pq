let
    // 1. Defina sua data de início fixa
    DataInicial = #date(2025, 1, 1),

    // 2. Capture a data de "hoje"
    DataFinal = DateTime.Date(DateTime.LocalNow()),

    // 3. Calcule quantos dias existem entre as duas datas
    ContagemDias = Duration.Days(DataFinal - DataInicial) + 1,

    // 4. Gere a lista de datas usando a contagem dinâmica
    Fonte = List.Dates(DataInicial, ContagemDias, #duration(1, 0, 0, 0)),

    // O RESTO DO SEU CÓDIGO PERMANECE IDÊNTICO DAQUI PARA BAIXO:
    #"Convertido para Tabela" = Table.FromList(Fonte, Splitter.SplitByNothing(), null, null, ExtraValues.Error),
    #"Colunas Renomeadas" = Table.RenameColumns(#"Convertido para Tabela",{{"Column1", "Data"}}),
    #"Tipo Alterado" = Table.TransformColumnTypes(#"Colunas Renomeadas",{{"Data", type date}}),
    #"Ano Inserido" = Table.AddColumn(#"Tipo Alterado", "Ano", each Date.Year([Data]), Int64.Type),
    #"Trimestre Inserido" = Table.AddColumn(#"Ano Inserido", "Trimestre", each Date.QuarterOfYear([Data]), Int64.Type),
    #"Mês Inserido" = Table.AddColumn(#"Trimestre Inserido", "Mês", each Date.Month([Data]), Int64.Type),
    #"Nome do Mês Inserido" = Table.AddColumn(#"Mês Inserido", "Nome do Mês", each Date.MonthName([Data]), type text),
    #"Semana do Ano Inserida" = Table.AddColumn(#"Nome do Mês Inserido", "Semana do Ano", each Date.WeekOfYear([Data]), Int64.Type),
    #"Dia Inserido" = Table.AddColumn(#"Semana do Ano Inserida", "Dia", each Date.Day([Data]), Int64.Type),
    #"Nome do Dia Inserido" = Table.AddColumn(#"Dia Inserido", "Nome do Dia", each Date.DayOfWeekName([Data]), type text),
    #"Texto Extraído Antes do Delimitador" = Table.TransformColumns(#"Nome do Dia Inserido", {{"Nome do Dia", each Text.BeforeDelimiter(_, "-"), type text}}),
    #"Dia da Semana Inserido" = Table.AddColumn(#"Texto Extraído Antes do Delimitador", "Dia da Semana", each Date.DayOfWeek([Data]), Int64.Type),
    #"Colunas Reordenadas" = Table.ReorderColumns(#"Dia da Semana Inserido",{"Data", "Ano", "Mês", "Nome do Mês", "Semana do Ano", "Dia", "Dia da Semana", "Nome do Dia"}),
    #"Coluna Condicional Adicionada" = Table.AddColumn(#"Colunas Reordenadas", "Semestre", each if [Mês] <= 6 then 1 else 2),
    #"Primeiros Caracteres Inseridos" = Table.AddColumn(#"Coluna Condicional Adicionada", "Primeiros Caracteres Inseridos", each Text.Start([Nome do Mês], 3), type text),
    #"Coluna Duplicada" = Table.DuplicateColumn(#"Primeiros Caracteres Inseridos", "Ano", "Ano - Copiar"),
    #"Colunas Mescladas" = Table.CombineColumns(Table.TransformColumnTypes(#"Coluna Duplicada", {{"Ano - Copiar", type text}}, "pt-BR"),{"Primeiros Caracteres Inseridos", "Ano - Copiar"},Combiner.CombineTextByDelimiter("/", QuoteStyle.None),"Mês e Ano"),
    #"Colocar Cada Palavra Em Maiúscula" = Table.TransformColumns(#"Colunas Mescladas",{{"Mês e Ano", Text.Proper, type text}}),
    #"Colunas Reordenadas1" = Table.ReorderColumns(#"Colocar Cada Palavra Em Maiúscula",{"Data", "Ano", "Semestre", "Trimestre", "Mês", "Nome do Mês", "Mês e Ano", "Semana do Ano", "Dia", "Dia da Semana", "Nome do Dia"})
in
    #"Colunas Reordenadas1"