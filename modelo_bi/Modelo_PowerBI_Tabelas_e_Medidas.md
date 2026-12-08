# Modelo de Dados — Dashboard Financeiro Diretoria (Menos é Mais)

## 1. Comparativo: Antes vs. Agora

| Aspecto | PBIX Anterior (`Informações_Matriculares.pbix`) | Novo Modelo (Diretoria) |
|---|---|---|
| **Total de Tabelas** | 17 tabelas (`dHora`, `dEixo`, `dEntrada`, `dTurno`, `dSemana`, `dSemanaAlinhada`, etc.) | **7 tabelas** (2 Fatos + 5 Dimensões simples) |
| **Granularidade da Meta** | `SKU` (Modalidade + Curso + Unidade + Turno) — 5.892 linhas na projeção | **`Modalidade + Curso + Tipo Aluno (Ingressos/Veteranos)`** |
| **Ordenação de Semanas** | Caractere invisível (`\u2009`) em `dSemanaAlinhada` | **`dSemana[SEMANA_NUM]`** (inteiro `1..N`, contado da menor `DTMATRICULA` do PL até a máxima) |
| **Relacionamentos** | Várias dimensões paralelas | **Star Schema 100% unidirecional (`1:*`)** |

---

## 2. Arquitetura das Tabelas (Star Schema)

```mermaid
erDiagram
    dPeriodo ||--o{ fFaturamento : "PERIODO_LETIVO"
    dPeriodo ||--o{ fMeta : "PERIODO_LETIVO"
    dCalendario ||--o{ fFaturamento : "DTMATRICULA"
    dCalendario ||--o{ fMeta : "DATA_REF_SEMANA"
    dSemana ||--o{ fFaturamento : "SEMANA_CAMPANHA"
    dSemana ||--o{ fMeta : "SEMANA_NUM"
    dCurso ||--o{ fFaturamento : "CODCURSO"
    dCurso ||--o{ fMeta : "CODCURSO"
    dTipoAluno ||--o{ fFaturamento : "TIPO_ALUNO"
    dTipoAluno ||--o{ fMeta : "TIPO_ALUNO"
```

### Relacionamentos (todos `1:*`, direção única)
1. `dPeriodo[PERIODO_LETIVO]` → `fFaturamento[PERIODO_LETIVO]` e `fMeta[PERIODO_LETIVO]`
2. `dCalendario[DATA]` → `fFaturamento[DTMATRICULA]` e `fMeta[DATA_REF_SEMANA]`
3. `dSemana[SEMANA_NUM]` → `fFaturamento[SEMANA_CAMPANHA]` e `fMeta[SEMANA_NUM]`
4. `dCurso[CODCURSO]` → `fFaturamento[CODCURSO]` e `fMeta[CODCURSO]`
5. `dTipoAluno[TIPO_ALUNO]` → `fFaturamento[TIPO_ALUNO]` e `fMeta[TIPO_ALUNO]`

> **Dica:** Os 5 cards da diretoria filtram diretamente por `dCurso[SEGMENTO_DIRETORIA]` (`Medicina`, `Presencial (s/ Med)`, `EaD + Semi-Digital`, `Semi-Presencial`), sem precisar criar tabela separada para segmento ou modalidade.

---

## 3. Power Query (M) — Criação das Tabelas

### 3.1. `fFaturamento` (caso prefira calcular a Semana no Power Query em vez do SQL)
Se você já usar o SQL adaptado ([C0210_fFaturamento_e_Curva.sql](file:///c:/Users/fam.052757/OneDrive%20-%20faculdadedasamericas.com/Trabalho/06.Scripts/modelo_bi/C0210_fFaturamento_e_Curva.sql)), basta importar direto. Se preferir deixar o SQL original intacto, adicione estas etapas no final da consulta `fFaturamento` no Power Query:

```powerquery
    // 1. Garante tipo Date em DTMATRICULA
    TipoData = Table.TransformColumnTypes(FonteC0210, {{"DTMATRICULA", type date}}),

    // 2. Menor DTMATRICULA por PERIODO_LETIVO
    MinPorPL = Table.Group(
        Table.SelectRows(TipoData, each [DTMATRICULA] <> null),
        {"PERIODO_LETIVO"},
        {{"DT_INICIO_CAMPANHA", each List.Min([DTMATRICULA]), type date}}
    ),
    ComInicio = Table.NestedJoin(TipoData, {"PERIODO_LETIVO"}, MinPorPL, {"PERIODO_LETIVO"}, "MinPL", JoinKind.LeftOuter),
    ExpInicio = Table.ExpandTableColumn(ComInicio, "MinPL", {"DT_INICIO_CAMPANHA"}),

    // 3. SEMANA_CAMPANHA (1 até o máximo do PL)
    ComSemana = Table.AddColumn(ExpInicio, "SEMANA_CAMPANHA", each
        if [DTMATRICULA] = null or [DT_INICIO_CAMPANHA] = null then null
        else Number.IntegerDivide(Duration.Days([DTMATRICULA] - [DT_INICIO_CAMPANHA]), 7) + 1,
        Int64.Type
    ),

    // 4. TIPO_ALUNO (Ingressos | Veteranos | DP/ADAP)
    ComTipoAluno = Table.AddColumn(ComSemana, "TIPO_ALUNO", each
        if [GRUPO_MATRICULA] = "DP/ADAP" then "DP/ADAP"
        else if [TIPO_MATRICULA] = "Matrícula" then "Ingressos"
        else if [TIPO_MATRICULA] = "Rematrícula" or [TIPO_MATRICULA] = "Retomada de Vínculo" then "Veteranos"
        else "Outros",
        type text
    ),

    // 5. SEGMENTO_DIRETORIA (5 Cards)
    ComSegmento = Table.AddColumn(ComTipoAluno, "SEGMENTO_DIRETORIA", each
        if [CODCURSO] = "018" then "Medicina"
        else if [MODALIDADE] = "Presencial" then "Presencial (s/ Med)"
        else if [MODALIDADE] = "EaD" or [MODALIDADE] = "Semidigital" then "EaD + Semi-Digital"
        else if [MODALIDADE] = "Semipresencial" then "Semi-Presencial"
        else "Outros",
        type text
    )
in
    ComSegmento
```

---

### 3.2. `fMeta` (Distribuição automática semanal a partir de `Base_Metas_Diretoria.xlsx`)
Esta consulta lê `01_Meta_Total` e `02_Curva_Semanal`, usa a curva do próprio curso quando existir (ou faz **fallback automático** para `CODCURSO = "PADRAO"` da modalidade) e ancora cada semana na data real de início daquele período letivo (`fFaturamento`) para funcionar também no gráfico mensal!

```powerquery
let
    CaminhoExcel = "C:\Users\fam.052757\OneDrive - faculdadedasamericas.com\Trabalho\06.Scripts\modelo_bi\Base_Metas_Diretoria.xlsx",
    Arquivo = Excel.Workbook(File.Contents(CaminhoExcel), null, true),

    // 1. Lê Meta Total preenchida
    MetaRaw = Table.PromoteHeaders(Arquivo{[Item="01_Meta_Total", Kind="Sheet"]}[Data], [PromoteAllScalars=true]),
    MetaTipada = Table.TransformColumnTypes(MetaRaw, {
        {"PERIODO_LETIVO", type text}, {"MODALIDADE", type text}, {"SEGMENTO_DIRETORIA", type text},
        {"CODCURSO", type text}, {"CURSO", type text}, {"TIPO_ALUNO", type text},
        {"META_ALUNOS", type number}, {"TICKET_MEDIO_META", type number}, {"META_FATURAMENTO", type number}
    }),
    MetaValida = Table.SelectRows(MetaTipada, each [META_ALUNOS] <> null or [META_FATURAMENTO] <> null),
    MetaComSem = Table.AddColumn(MetaValida, "SEMESTRE", each Number.From(Text.End([PERIODO_LETIVO], 1)), Int64.Type),

    // 2. Lê Curva Semanal Histórica
    CurvaRaw = Table.PromoteHeaders(Arquivo{[Item="02_Curva_Semanal", Kind="Sheet"]}[Data], [PromoteAllScalars=true]),
    CurvaTipada = Table.TransformColumnTypes(CurvaRaw, {
        {"SEMESTRE", Int64.Type}, {"MODALIDADE", type text}, {"CODCURSO", type text},
        {"TIPO_ALUNO", type text}, {"SEMANA_NUM", Int64.Type}, {"PCT_SEMANA", type number}
    }),

    // 3. Tenta cruzar pela curva específica do curso; se não houver, usa PADRAO da modalidade
    JoinCurso = Table.NestedJoin(
        MetaComSem, {"SEMESTRE", "CODCURSO", "TIPO_ALUNO"},
        CurvaTipada, {"SEMESTRE", "CODCURSO", "TIPO_ALUNO"},
        "CurvaCurso", JoinKind.LeftOuter
    ),
    CurvaPadrao = Table.SelectRows(CurvaTipada, each [CODCURSO] = "PADRAO"),
    JoinPadrao = Table.NestedJoin(
        JoinCurso, {"SEMESTRE", "MODALIDADE", "TIPO_ALUNO"},
        CurvaPadrao, {"SEMESTRE", "MODALIDADE", "TIPO_ALUNO"},
        "CurvaMod", JoinKind.LeftOuter
    ),
    CurvaFinal = Table.AddColumn(JoinPadrao, "Curva", each
        if Table.RowCount([CurvaCurso]) > 0 then [CurvaCurso] else [CurvaMod]
    ),
    LimpaAux = Table.RemoveColumns(CurvaFinal, {"CurvaCurso", "CurvaMod"}),
    ExpandeCurva = Table.ExpandTableColumn(LimpaAux, "Curva", {"SEMANA_NUM", "PCT_SEMANA"}),

    // 4. Calcula Meta Semanal (Alunos e Faturamento)
    MetaAlunosSem = Table.AddColumn(ExpandeCurva, "META_ALUNOS_SEM", each
        if [META_ALUNOS] = null or [PCT_SEMANA] = null then 0 else [META_ALUNOS] * [PCT_SEMANA], type number
    ),
    MetaFatSem = Table.AddColumn(MetaAlunosSem, "META_FATURAMENTO_SEM", each
        if [META_FATURAMENTO] = null or [PCT_SEMANA] = null then 0 else [META_FATURAMENTO] * [PCT_SEMANA], type number
    ),

    // 5. Ancora cada semana na menor DTMATRICULA do PL (vinda de fFaturamento) para visão Mensal
    InicioPL = Table.Group(
        Table.SelectRows(fFaturamento, each [DTMATRICULA] <> null),
        {"PERIODO_LETIVO"},
        {{"DT_INICIO_CAMPANHA", each List.Min([DTMATRICULA]), type date}}
    ),
    JoinInicio = Table.NestedJoin(MetaFatSem, {"PERIODO_LETIVO"}, InicioPL, {"PERIODO_LETIVO"}, "Ini", JoinKind.LeftOuter),
    ExpInicio = Table.ExpandTableColumn(JoinInicio, "Ini", {"DT_INICIO_CAMPANHA"}),
    ComDataRef = Table.AddColumn(ExpInicio, "DATA_REF_SEMANA", each
        if [DT_INICIO_CAMPANHA] = null or [SEMANA_NUM] = null then null
        else Date.AddDays([DT_INICIO_CAMPANHA], ([SEMANA_NUM] - 1) * 7),
        type date
    ),
    Final = Table.SelectColumns(ComDataRef, {
        "PERIODO_LETIVO", "CODCURSO", "TIPO_ALUNO", "SEMANA_NUM",
        "DATA_REF_SEMANA", "PCT_SEMANA", "META_ALUNOS_SEM", "META_FATURAMENTO_SEM"
    })
in
    Final
```

---

### 3.3. `dCurso` (Dimensão única de Curso + Modalidade + Segmento)
Gera automaticamente a lista única de `CODCURSO` unindo `fFaturamento` e `01_Meta_Total`:

```powerquery
let
    CursosFat = Table.SelectColumns(fFaturamento, {"CODCURSO", "CURSO", "MODALIDADE", "SEGMENTO_DIRETORIA"}),
    CaminhoExcel = "C:\Users\fam.052757\OneDrive - faculdadedasamericas.com\Trabalho\06.Scripts\modelo_bi\Base_Metas_Diretoria.xlsx",
    Arquivo = Excel.Workbook(File.Contents(CaminhoExcel), null, true),
    MetaRaw = Table.PromoteHeaders(Arquivo{[Item="01_Meta_Total", Kind="Sheet"]}[Data], [PromoteAllScalars=true]),
    CursosMeta = Table.SelectColumns(MetaRaw, {"CODCURSO", "CURSO", "MODALIDADE", "SEGMENTO_DIRETORIA"}),
    Uniao = Table.Combine({CursosFat, CursosMeta}),
    Tipado = Table.TransformColumnTypes(Uniao, {
        {"CODCURSO", type text}, {"CURSO", type text},
        {"MODALIDADE", type text}, {"SEGMENTO_DIRETORIA", type text}
    }),
    Unicos = Table.Distinct(Tipado, {"CODCURSO"})
in
    Unicos
```

> **`dPeriodo`** e **`dTipoAluno`**: basta importar diretamente das abas `03_dPeriodo` e `04_dTipoAluno` de `Base_Metas_Diretoria.xlsx`!

---

## 4. DAX — Tabelas Calculadas (`dCalendario` e `dSemana`)

### 4.1. `dCalendario` (Tabela Calculada DAX)
```dax
dCalendario =
VAR DataMin = MIN ( fFaturamento[DTMATRICULA] )
VAR DataMax = MAX ( MAX ( fFaturamento[DTMATRICULA] ), MAX ( fMeta[DATA_REF_SEMANA] ) )
RETURN
ADDCOLUMNS (
    CALENDAR ( DataMin, DataMax ),
    "Ano", YEAR ( [Date] ),
    "Mes_Num", MONTH ( [Date] ),
    "Mes_Nome", FORMAT ( [Date], "mmmm", "pt-BR" ),
    "Mes_Abrev", UPPER ( LEFT ( FORMAT ( [Date], "mmm", "pt-BR" ), 1 ) ) & MID ( FORMAT ( [Date], "mmm", "pt-BR" ), 2, 2 ),
    "Ano_Mes", FORMAT ( [Date], "mmm/yy", "pt-BR" ),
    "Ordem_Ano_Mes", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
)
```
*(Ordene `Ano_Mes` pela coluna `Ordem_Ano_Mes` e marque `dCalendario` como Tabela de Datas.)*

### 4.2. `dSemana` (Tabela Calculada DAX)
```dax
dSemana =
VAR MaxSem =
    MAX (
        MAX ( fFaturamento[SEMANA_CAMPANHA] ),
        MAX ( fMeta[SEMANA_NUM] )
    )
RETURN
ADDCOLUMNS (
    GENERATESERIES ( 1, COALESCE ( MaxSem, 35 ), 1 ),
    "SEMANA_LABEL", "S" & FORMAT ( [Value], "00" )
)
```
*(Renomeie `Value` para `SEMANA_NUM` ou use `SELECTCOLUMNS` e ordene `SEMANA_LABEL` por `SEMANA_NUM`.)*

---

## 5. DAX — Medidas Principais (5 Cards + Gráfico Mensal/Semanal)

```dax
// === FATURAMENTO E VOLUMETRIA ===
Valor Pago =
SUM ( fFaturamento[VALOR_BAIXADO_TOTAL] )

Valor Estimativa =
SUM ( fFaturamento[VALOR_ESTIMATIVA] )

Alunos Matriculados =
DISTINCTCOUNT ( fFaturamento[RA] )

Meses com Movimento =
CALCULATE (
    DISTINCTCOUNT ( dCalendario[Ordem_Ano_Mes] ),
    fFaturamento
)

Media Mensal Pago =
DIVIDE ( [Valor Pago], [Meses com Movimento] )

// === METAS ===
Meta Faturamento =
SUM ( fMeta[META_FATURAMENTO_SEM] )

Meta Alunos =
SUM ( fMeta[META_ALUNOS_SEM] )

Meta Mensal Faturamento =
DIVIDE ( [Meta Faturamento], [Meses com Movimento] )

% Atingimento Meta Fat =
DIVIDE ( [Valor Pago], [Meta Faturamento] )

% Atingimento Meta Alunos =
DIVIDE ( [Alunos Matriculados], [Meta Alunos] )

// === COMPARATIVO SEMESTRE PAR ANTERIOR (Ex.: 2027/1 x 2026/1) ===
Valor Pago Semestre Par Anterior =
VAR PeriodoAnterior = SELECTEDVALUE ( dPeriodo[PERIODO_PAR_ANTERIOR] )
RETURN
IF (
    NOT ISBLANK ( PeriodoAnterior ),
    CALCULATE (
        [Valor Pago],
        REMOVEFILTERS ( dPeriodo ),
        REMOVEFILTERS ( dCalendario ),
        dPeriodo[PERIODO_LETIVO] = PeriodoAnterior
    )
)

YoY Semestre Par % =
DIVIDE (
    [Valor Pago] - [Valor Pago Semestre Par Anterior],
    [Valor Pago Semestre Par Anterior]
)

// === ACUMULADOS PARA O GRÁFICO SEMANAL / MENSAL ===
Valor Pago Acumulado Semana =
VAR SemAtual = MAX ( dSemana[SEMANA_NUM] )
RETURN
CALCULATE (
    [Valor Pago],
    FILTER ( ALLSELECTED ( dSemana ), dSemana[SEMANA_NUM] <= SemAtual )
)

Meta Fat Acumulada Semana =
VAR SemAtual = MAX ( dSemana[SEMANA_NUM] )
RETURN
CALCULATE (
    [Meta Faturamento],
    FILTER ( ALLSELECTED ( dSemana ), dSemana[SEMANA_NUM] <= SemAtual )
)
```

> **Como montar os 5 Cards sem multiplicar medidas:**
> Você pode usar as **mesmas medidas acima** nos 5 cards, aplicando apenas o filtro visual de `dCurso[SEGMENTO_DIRETORIA]` em cada card:
> - **Card 1 (Geral):** sem filtro de segmento
> - **Card 2 (Medicina):** `SEGMENTO_DIRETORIA = "Medicina"`
> - **Card 3 (Presencial s/ Med):** `SEGMENTO_DIRETORIA = "Presencial (s/ Med)"`
> - **Card 4 (EaD + Semi-Digital):** `SEGMENTO_DIRETORIA = "EaD + Semi-Digital"`
> - **Card 5 (Semi-Presencial):** `SEGMENTO_DIRETORIA = "Semi-Presencial"`
