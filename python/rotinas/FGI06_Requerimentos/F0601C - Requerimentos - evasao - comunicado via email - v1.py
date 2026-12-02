# %%
#!/usr/bin/env python
# coding: utf-8

"""
Script para Monitoramento de Requerimentos de Evasão.
Extrai dados do RM/TOTVS, compara com histórico no SharePoint e dispara alertas via Outlook.
"""

# # Importe de biblioteca

# In[1]:

import pandas as pd
import os
import sys
import base64
from pathlib import Path
import pyodbc
from dotenv import load_dotenv
import warnings

os.environ['CURL_CA_BUNDLE'] = ''

base_path = Path(__file__).resolve().parent.parent

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True) 

from _utils.sharepoint_connector import ConectorSharePoint
from _utils.outlook_connector import ConectorOutlook
# Instancia conectores personalizados para integração com Microsoft 365
sp_fam = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    host=os.getenv('SHAREPOINT_HOST_FAM'),
    site_path=os.getenv('SITE_PATH_FAM')
)

oc = ConectorOutlook(
    client_id=os.getenv('CLIENT_ID_EMAIL_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_EMAIL_FAM'),
    tenant_id=os.getenv('TENANT_ID_EMAIL_FAM')
)

# # Configurações globais

# In[2]:

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format

# # Validador de diretório raiz

# In[3]:

# Mapeamento de caminhos de rede (UNC) e unidades locais para garantir portabilidade
diretorioRaiz = '//f-fam2-fsprd01/Departamentos/Informações Gerenciais'
diretorioLocalPC = 'Z:/Informações Gerenciais'
diretorio = None

# Lógica de fallback: Prioriza o caminho de rede antes de tentar a unidade mapeada
if os.path.exists(diretorioRaiz):
    diretorio = diretorioRaiz
elif os.path.exists(diretorioLocalPC):
    diretorio = diretorioLocalPC
else:
    # Interrompe o script se os arquivos de base não estiverem acessíveis
    print("Nenhum dos diretórios pode ser acessado. Verifique a conexão de rede ou o mapeamento da unidade Z:")
    print(f" - {diretorioRaiz}")
    print(f" - {diretorioLocalPC}")
    sys.exit(1)

# # Dicionários e Variáveis de Ambiente

# In[37]:

# Constantes de filtro para o período acadêmico e curso alvo (Medicina)
periodo_letivo = '2026/1'
curso = '018'

# ==============================================================================
# MÁQUINA DO TEMPO (SIMULAÇÃO)
# ==============================================================================
# Variável para testes retroativos ou simulação de execução em datas específicas
data_simulacao = None 

# Atribui o timestamp atual ou o simulado para todas as operações cronológicas
hoje = pd.Timestamp(data_simulacao) if data_simulacao else pd.Timestamp.now()
# ==============================================================================

# # Pré-processamento dos dados

# ## Configuração de acesso ao BD

# In[3]:

# Carrega as credenciais de banco de dados a partir do arquivo .env

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE')
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

# Validação de integridade do ambiente antes de tentar a conexão
if not username:
    print(f"Erro: arquivo não foi encontrato ou a variável DB_USER está vazia.")
elif not all([server, database, username, password]):
    raise ValueError("Faltam variáveis de ambiente. Verifique o arquivo .env")
else:
    try:
        # Estabelece conexão via driver ODBC com o SQL Server
        conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}"
        )
    except Exception as e:
        print(f"Erro ao conectar no banco: {e}")

# ## Query para import

# In[4]:

# Define o range de datas: início fixo do ciclo até o momento atual
data_inicial = pd.Timestamp(year=2025, month=9, day=25).to_pydatetime().strftime('%Y-%m-%d')
data_final = hoje.strftime('%Y-%m-%d')

# In[5]:

# Consulta SQL utilizando OpenQuery para performance em Linked Server
# Filtra tipos específicos de atendimento (cancelamento/evasão) e converte códigos em descrições
query_requerimentoEvasao = f"""
SELECT * FROM OPENQUERY ([{database}],'

    DECLARE @DT_INICIAL DATE
    SET @DT_INICIAL = ''{data_inicial}''
    DECLARE @DT_FINAL DATE
    SET @DT_FINAL = ''{data_final}''

    SELECT 
        SALUNO.RA,
        CAST(PPESSOA.NOME AS VARCHAR(MAX)) AS [Nome do Aluno],
        SCURSO.NOME AS [Curso],
        CONVERT(DATE, HATENDIMENTOBASE.ABERTURA) AS [Data da solicitação],
        HTIPOATENDIMENTO.NOME AS [Assunto],
        
        -- Sanitização de strings para evitar quebra de CSV/Delimitadores
        REPLACE(REPLACE(REPLACE(
            CONVERT(VARCHAR(255), HSOLICITACAO.TEXTOSOLICITACAO), 
            CHAR(13), '' ''), 
            CHAR(10), '' ''), 
            '';'', '' '') 
        AS [Descrição do Assunto],
        
        SMATRICPL.PERIODO AS [Semestre],
        PP_ATEND.NOME AS [Atendente Responsável],
        
        -- Mapeamento de status do workflow de atendimento
        CASE
            WHEN HATENDIMENTOBASE.CODSTATUS = ''A'' THEN ''Em andamento''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''R'' THEN ''Concluído a responder''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''G'' THEN ''Agendado a responder''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''T'' THEN ''Aguardando terceiros''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''D'' THEN ''Despertado''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''O'' THEN ''Concluído respondido''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''F'' THEN ''Concluído confirmado''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''U'' THEN ''Concluído automático pelo sistema''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''C'' THEN ''Cancelado''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''E'' THEN ''Agendado respondido''
            WHEN HATENDIMENTOBASE.CODSTATUS = ''V'' THEN ''Avaliado''
            ELSE '''' 
        END AS [Status da Solicitação],
        
        -- Busca do motivo específico parametrizado no atendimento
        (SELECT TOP 1
            G.DESCRICAO
        FROM HPARAMATENDIMENTO HP (NOLOCK)
        INNER JOIN GCONSIST G (NOLOCK)
            ON HP.VALOR = G.CODCLIENTE
            AND G.CODTABELA IN (''ATEND43'', ''ATEND50'')
        WHERE HP.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
            AND HP.CODLOCAL = SATENDIMENTO.CODLOCAL
            AND HP.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
            AND HP.CODPARAMETRO IN (67, 68, 69, 70, 78, 79)
            AND HP.VALOR IS NOT NULL
        ) AS [Observações (Motivo)]

    FROM SALUNO (NOLOCK)
        INNER JOIN PPESSOA (NOLOCK)
            ON PPESSOA.CODIGO = SALUNO.CODPESSOA
        INNER JOIN SATENDIMENTO (NOLOCK)
            ON SATENDIMENTO.RA = SALUNO.RA
            AND SATENDIMENTO.CODCOLIGADA = SALUNO.CODCOLIGADA
        INNER JOIN SMATRICPL (NOLOCK)
            ON SMATRICPL.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
            AND SMATRICPL.RA = SATENDIMENTO.RA
            AND SMATRICPL.IDHABILITACAOFILIAL = SATENDIMENTO.IDHABILITACAOFILIAL
            AND SMATRICPL.IDPERLET = SATENDIMENTO.IDPERLET
        INNER JOIN SSTATUS (NOLOCK)
            ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA
            AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS
        INNER JOIN STIPOMATRICULA stm (NOLOCK)
            ON stm.CODTIPOMAT = SMATRICPL.CODTIPOMAT
        INNER JOIN SPLETIVO (NOLOCK)
            ON SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
            AND SPLETIVO.IDPERLET = SMATRICPL.IDPERLET
        INNER JOIN SHABILITACAOALUNO (NOLOCK)
            ON SHABILITACAOALUNO.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
            AND SHABILITACAOALUNO.RA = SATENDIMENTO.RA
            AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SATENDIMENTO.IDHABILITACAOFILIAL
        LEFT JOIN SCAMPUS (NOLOCK)
            ON SHABILITACAOALUNO.CODCAMPUS = SCAMPUS.CODCAMPUS
        INNER JOIN SHABILITACAOFILIAL (NOLOCK)
            ON SHABILITACAOALUNO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
            AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
        INNER JOIN STURNO (NOLOCK)
            ON STURNO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
            AND STURNO.CODTURNO = SHABILITACAOFILIAL.CODTURNO
        INNER JOIN SCURSO (NOLOCK)
            ON SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
            AND SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
        INNER JOIN HATENDIMENTOBASE (NOLOCK)
            ON HATENDIMENTOBASE.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
            AND HATENDIMENTOBASE.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
            AND HATENDIMENTOBASE.CODLOCAL = SATENDIMENTO.CODLOCAL
        INNER JOIN HTIPOATENDIMENTO (NOLOCK)
            ON HTIPOATENDIMENTO.CODCOLIGADA = HATENDIMENTOBASE.CODCOLIGADA
            AND HTIPOATENDIMENTO.CODTIPOATENDIMENTO = HATENDIMENTOBASE.CODTIPOATENDIMENTO
        LEFT JOIN HTAREFA HTANT(NOLOCK)
            ON HATENDIMENTOBASE.CODCOLIGADA = HTANT.CODCOLIGADA
            AND HATENDIMENTOBASE.CODTIPOATENDIMENTO = HTANT.CODTIPOATENDIMENTO
            AND HATENDIMENTOBASE.CODTAREFAANTERIOR = HTANT.CODTAREFA
        LEFT JOIN HSOLICITACAO (NOLOCK)
            ON HATENDIMENTOBASE.CODCOLIGADA = HSOLICITACAO.CODCOLIGADA
            AND HATENDIMENTOBASE.CODATENDIMENTO = HSOLICITACAO.CODATENDIMENTO
            AND HATENDIMENTOBASE.CODLOCAL = HSOLICITACAO.CODLOCAL
        LEFT JOIN HATENDENTE (NOLOCK)
            ON HATENDIMENTOBASE.CODCOLIGADA = HATENDENTE.CODATENDENTE
            AND HATENDIMENTOBASE.CODATENDENTERESP = HATENDENTE.CODATENDENTE
        LEFT JOIN PPESSOA PP_ATEND (NOLOCK)
            ON HATENDENTE.CODPESSOA = PP_ATEND.CODIGO
    
    WHERE 
        HATENDIMENTOBASE.ABERTURA >= @DT_INICIAL
        AND HATENDIMENTOBASE.ABERTURA <= @DT_FINAL
        AND SALUNO.CODCOLIGADA = 1
        AND HTIPOATENDIMENTO.CODTIPOATENDIMENTO IN (43,50,81,82,93,94,180,181)
        AND SCURSO.CODCURSO = ''{curso}''
        
    ORDER BY [Data da solicitação] DESC
')
"""

# ## Importe de dados via SQL server

# In[6]:

# Carrega os resultados da query para um DataFrame
df_requerimentoEvasao = pd.read_sql(query_requerimentoEvasao, conn)

# In[7]:

# Encerra a conexão com o banco de dados
conn.close()

# ### Importe de dados via Diretório no servidor de arquivos FAM

# Caminhos para base de dados auxiliar de matrículas
filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/')
nome_arquivo = 'df_matriculas_t.csv'

# Importação de CSV com tipagem rigorosa para evitar perda de zeros à esquerda em IDs e datas
df_matriculas_t = pd.read_csv(f'{filepath}/{nome_arquivo}',sep=';', decimal=',', encoding='utf-8', 
                              parse_dates=['DTNASCIMENTO','DTINGRESSO','DTMATRICULA','DTALTERACAO','DTASSINATURA'],
                              dtype={'CPF':'str', 'CODCONTRATO':'str', 'CODCAMPUS':'str'})

# # Processamento e Comparação
# In[9]:

# Cria cópia de trabalho para preservar os dados originais da extração
df_requerimentoEvasao_t = df_requerimentoEvasao.copy()

# Configuração de caminhos para persistência no SharePoint e recursos locais
pasta_oficial = '/1 - Central de Atividades/1 - Periodico/8 - Planejamento e Permanência/5 - Requerimentos de Evasão'
pasta_temp = f"{pasta_oficial}/temp"
nome_arq = 'solicitações de cancelamento 2026_1.xlsx'
caminho_assinatura = base_path / 'ass_inf_gerencialpng.png'

# Converte a assinatura visual para Base64 para garantir exibição correta no corpo do e-mail
with open(caminho_assinatura, "rb") as img_file:
    assinatura_b64 = base64.b64encode(img_file.read()).decode('utf-8')

# Lê a última versão salva para realizar a análise de Delta (novos registros ou alterações)
df_anterior = sp_fam.ler_dataframe(pasta_oficial, nome_arq, dtype={'RA':'str'})

# Variáveis de estado para decisão de disparo de e-mail
houve_alteracao = False
detalhes_mudanca = ""
primeira_carga = False
novos_agora = pd.DataFrame()
mudou_status = pd.DataFrame()

# Lógica de comparação entre a extração atual e a anterior
if df_anterior is not None:
    # Normaliza chaves de busca como string
    df_requerimentoEvasao_t['RA'] = df_requerimentoEvasao_t['RA'].astype(str)
    df_anterior['RA'] = df_anterior['RA'].astype(str)

    # Identifica registros novos (RAs presentes hoje mas ausentes ontem)
    novos_agora = df_requerimentoEvasao_t[~df_requerimentoEvasao_t['RA'].isin(df_anterior['RA'])]
    
    # Identifica mudanças de status em solicitações já conhecidas
    comparacao = df_requerimentoEvasao_t.merge(
        df_anterior[['RA', 'Status da Solicitação']], 
        on='RA', suffixes=('_novo', '_velho'), how='inner'
    )
    mudou_status = comparacao[(comparacao['Status da Solicitação_novo'] != comparacao['Status da Solicitação_velho'])]

    # Atualiza sinalizadores se houver qualquer novidade
    if not novos_agora.empty or not mudou_status.empty:
        houve_alteracao = True
        detalhes_mudanca = f"Novos: {len(novos_agora)} | Alterados: {len(mudou_status)}"
else:
    # Caso não exista arquivo anterior, processa como carga inicial total
    houve_alteracao = True
    primeira_carga = True
    detalhes_mudanca = "Primeira carga de dados - Sincronização de Histórico."
    novos_agora = pd.DataFrame()
    mudou_status = pd.DataFrame()

# ==============================================================================
# LÓGICA DA MEMÓRIA DIÁRIA
# ==============================================================================
hoje_str = hoje.strftime('%Y-%m-%d')
nome_arq_memoria = 'memoria_novos_dia.xlsx'
df_memoria = sp_fam.ler_dataframe(pasta_temp, nome_arq_memoria, dtype={'RA':'str'})

# Reset diário da memória
if df_memoria is not None and not df_memoria.empty:
    if 'DataCarga' not in df_memoria.columns or str(df_memoria['DataCarga'].max()) != hoje_str:
        df_memoria = pd.DataFrame()
else:
    df_memoria = pd.DataFrame()

# Se houve novos agora, adiciona na memória do dia
if not novos_agora.empty:
    temp_memoria = novos_agora.copy()
    temp_memoria['DataCarga'] = hoje_str
    temp_memoria['HoraCarga'] = hoje.strftime('%H:%M')
    
    df_memoria = pd.concat([df_memoria, temp_memoria], ignore_index=True).drop_duplicates(subset=['RA', 'Data da solicitação'], keep='last')
    sp_fam.salvar_dataframe(df_memoria, pasta_temp, nome_arq_memoria)

# Define o que é HISTÓRICO (o que está na memória mas NÃO é o que acabou de entrar)
historico_dia = pd.DataFrame()
if not df_memoria.empty:
    historico_dia = df_memoria[~df_memoria['RA'].isin(novos_agora['RA'])]

# Para o seu texto de "última carga":
ultima_hora_carga = df_memoria['HoraCarga'].max() if not df_memoria.empty else "00:00"
# ==============================================================================

# Filtra a base de alunos de medicina conforme regras de negócio para cálculo de indicadores
df_base_alunos = df_matriculas_t.loc[
    (df_matriculas_t.W_CATEGORIA_STATUS.isin(['Matriculado','Evadido']))
    &(df_matriculas_t.TIPO_MATRICULA != 'Trancamento')
    &(df_matriculas_t.W_PERIODO_LETIVO == periodo_letivo)
    &(df_matriculas_t.CODCURSO == curso)
    &(df_matriculas_t.W_TIPO_ALUNO != 'DP/ADAP')
]

# Denominador para cálculo do percentual de evasão
base_total_alunos = df_base_alunos.RA.nunique()

# Define limites temporais do mês corrente para o resumo executivo
inicio_mes = hoje.replace(day=1).normalize()
fim_mes = (inicio_mes + pd.offsets.MonthEnd(0)).normalize()
df_requerimentoEvasao_t['Data da solicitação'] = pd.to_datetime(df_requerimentoEvasao_t['Data da solicitação'])

# Filtra requerimentos dentro do mês atual
df_evasao_mensal = df_requerimentoEvasao_t[
    (df_requerimentoEvasao_t['Data da solicitação'] >= inicio_mes) & 
    (df_requerimentoEvasao_t['Data da solicitação'] <= fim_mes)
].copy()

# Agregação para montagem da tabela de evolução temporal
resumo_mensal = df_evasao_mensal.groupby(df_evasao_mensal['Data da solicitação'].dt.date).agg(
    qtd_alunos=('RA', 'nunique')
).reset_index()

# Cálculo de acumulados e impacto percentual na base
resumo_mensal['acumulado'] = resumo_mensal['qtd_alunos'].cumsum()
if base_total_alunos > 0:
    resumo_mensal['perc_acumulado'] = (resumo_mensal['acumulado'] / base_total_alunos) * 100
    resumo_mensal['perc_acumulado'] = resumo_mensal['perc_acumulado'].map('{:.2f}%'.format)
else:
    resumo_mensal['perc_acumulado'] = '0.00%'

# Renomeia colunas para o cabeçalho do e-mail
resumo_mensal = resumo_mensal.rename(columns={'qtd_alunos':'Qtda. de Alunos','acumulado':'Acumulado','perc_acumulado':'% Acumulado'})

# # Exportação Condicional

# In[10]:

html_final = ""

# Define o layout CSS para as tabelas HTML no e-mail
estilo = """
    <style>
        body { font-family: 'Segoe UI', Calibri, sans-serif; color: #333; line-height: 1.6; }
        table { border-collapse: collapse; width: 100%; max-width: 800px; margin: 20px 0; }
        th { background-color: #e67e22; color: white; text-align: left; padding: 10px; font-size: 13px; }
        td { border: 1px solid #dee2e6; padding: 8px; font-size: 12px; }
        tr:nth-child(even) { background-color: #f8f9fa; }
        .link-box { margin: 20px 0; padding: 15px; max-width: 800px; background: #fff3e0; border-left: 5px solid #e67e22; }
        .footer { margin-top: 20px; font-size: 11px; color: #777; border-top: 1px solid #eee; padding-top: 10px; }
    </style>    
"""

# Blocos de texto dinâmicos para o corpo do e-mail
saudacao = f"Prezados,<br><br>Resumo dos requerimentos de evasão, atualizado em {hoje.strftime('%d/%m/%Y %H:%M')}:<br>"

# Lógica para tratamento de períodos sem solicitações
if resumo_mensal.empty:
    resumo_evasao_mensal_html = (
        f"<div class='alerta'>Nenhuma solicitação foi encontrado para o período de {inicio_mes.strftime('%d/%m/%Y')} " + 
        f"até {fim_mes.strftime('%d/%m/%Y')}.</div>"
    )
else:
    resumo_evasao_mensal_html = (
        f"<div class='titulo-tabela'>Resumo de evasão mensal de {inicio_mes.strftime('%d/%m/%Y')} "
        f"até {fim_mes.strftime('%d/%m/%Y')} </div>" 
        + resumo_mensal.to_html(index=False, classes='table')
    )

# Textos de status e informativos
texto_identificacoes = f"Informamos que foram identificadas movimentações nos requerimentos de evasão:"
texto_sem_registro_mes = f"Prezados,<br><br>Não há novas solicitações neste mês 🎉 <br><br> Dados atualizados em {hoje.strftime('%d/%m/%Y %H:%M')}<br><br>"

ultima_hora_registrada = pd.to_datetime(df_memoria['DataCarga'].max()).strftime('%Hh') if not df_memoria.empty else "00h"

texto_sem_registro_agora = (
    f"Prezados,<br><br>"
    f"Não há novas solicitações desde as {ultima_hora_registrada} 🎉<br><br>"
    f"Dados atualizados em {hoje.strftime('%d/%m/%Y %H:%M')}<br><br>"
    f"Resumo dos requerimentos de evasão:<br><br>"
)

link_url = "https://faculdadedasamericas.sharepoint.com/:x:/r/sites/InformaesGerenciais/Documentos%20Compartilhados/1%20-%20Central%20de%20Atividades/1%20-%20Periodico/8%20-%20Planejamento%20e%20Perman%C3%AAncia/5%20-%20Requerimentos%20de%20Evas%C3%A3o/solicita%C3%A7%C3%B5es%20de%20cancelamento%202026_1.xlsx?d=wf5237ac73c8a408ba16de8dee1117d87&csf=1&web=1&e=UpvGth"

texto_compartilhamento = f"""
    <div class='link-box'>
        Para visualizar a base completa e realizar filtros personalizados, acesse o arquivo no SharePoint:<br>
        <a href='{link_url}' style='color: #e67e22; font-weight: bold;'>Acessar Base de Dados Completa</a>
    </div>
"""

notificacao = """
    <p style='font-size: 12px; color: #555;'>
        <i>Este é um e-mail automático. Para dúvidas ou mais detalhes, entre em contato com 
        <a href='mailto:informacoesgerenciais@vemprafam.com.br'>informacoesgerenciais@vemprafam.com.br</a>.</i>
    </p>
"""

assinatura = f"""
    <div class='footer'>
        <span>Atenciosamente,</span><br>
        <strong>Informações Gerenciais</strong><br>
        Contato: (11) 3469-7634<br>
        <img src="data:image/png;base64,{assinatura_b64}" alt="Assinatura" class="assinatura-img">
    </div>
"""

# Configuração de envio
destinatarios = os.getenv('EMAIL_RECEIVERS', 'luis.lazarim@vemprafam.com.br') 
assunto_email = f"Atualização: Requerimentos de Evasão - {hoje.strftime('%d/%m/%Y')}"

# Decisão final de envio baseada em alterações detectadas
if houve_alteracao:
    sp_fam.salvar_dataframe(df_requerimentoEvasao_t, pasta_oficial, nome_arq)
    
    colunas_exibir = ['RA', 'Nome do Aluno', 'Curso', 'Status da Solicitação', 'Observações (Motivo)']

    # 1. Se for primeira carga, muda a saudação e não mostra tabelas de novos
    if primeira_carga:
        saudacao = f"Prezados,<br><br>Base de dados sincronizada. Abaixo o resumo consolidado até {hoje.strftime('%d/%m/%Y %H:%M')}:<br>"
    else:
        # 2. Tabela de quem entrou EXATAMENTE AGORA
        if not novos_agora.empty:
            html_novos_agora = novos_agora[colunas_exibir].to_html(index=False, classes='table table-striped')
            html_final += f"<h3>⚡ Novos registros identificados anteriores a ({hoje.strftime('%d/%m/%Y')})</h3>{html_novos_agora}"

        # 3. Tabela do Histórico do Dia (quem entrou em execuções anteriores hoje)
        if not historico_dia.empty:
            html_hist = historico_dia[colunas_exibir].to_html(index=False, classes='table table-striped')
            html_final += f"<h3>📅 Outras solicitações identificadas hoje</h3>{html_hist}"

        # 4. Alterações de Status (se hivel)
        if not mudou_status.empty:
            alterados_clean = mudou_status.rename(columns={'Status da Solicitação_velho': 'Status Anterior', 'Status da Solicitação_novo': 'Status Atual'})
            html_alterados = alterados_clean[['RA', 'Nome do Aluno', 'Status Anterior', 'Status Atual', 'Observações (Motivo)']].to_html(index=False, classes='table table-striped')
            html_final += f"<h3>🔄 Alterações de status</h3>{html_alterados}"

    # Consolida o corpo do e-mail
    html_final = estilo + saudacao + html_final + resumo_evasao_mensal_html + texto_compartilhamento + notificacao + assinatura
    oc.enviar_email(remetente='informacoesgerenciais@vemprafam.com.br', destinatarios=[destinatarios], assunto=assunto_email, corpo_html=html_final)
        
else:
    # Envio de e-mail de "Nenhuma Novidade" ou apenas resumo acumulado do dia
    html_acumulado_dia = ""
    if 'df_memoria' in locals() and not df_memoria.empty:
        colunas_exibir = ['RA', 'Nome do Aluno', 'Curso', 'Status da Solicitação', 'Observações (Motivo)']
        html_novos_memoria = df_memoria[colunas_exibir].to_html(index=False, classes='table table-striped')
        html_acumulado_dia = f"<h3>📢 Solicitações de hoje</h3>{html_novos_memoria}"

    if not resumo_mensal.empty:
        html_final = estilo + texto_sem_registro_agora + resumo_evasao_mensal_html + html_acumulado_dia + texto_compartilhamento + notificacao + assinatura
    else:
        html_final = estilo + texto_sem_registro_mes + resumo_evasao_mensal_html + html_acumulado_dia + texto_compartilhamento + notificacao + assinatura
    
    oc.enviar_email(remetente='informacoesgerenciais@vemprafam.com.br', destinatarios=[destinatarios], assunto=assunto_email, corpo_html=html_final)
# %%