# %%
#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[1]:

import pandas as pd
import os
import psutil
import sys
import pyodbc
import base64
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import warnings

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'F0101C'
status_execucao = 0

def definir_prioridade(nivel="NORMAL"):
    p = psutil.Process(os.getpid())
    if nivel == "ALTA":
        p.nice(psutil.HIGH_PRIORITY_CLASS)
    elif nivel == "BAIXA":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        
definir_prioridade("ALTA")

os.environ['CURL_CA_BUNDLE'] = ''

base_path = Path(__file__).resolve().parent.parent

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True) 

# Importação de classes core para regras de negócio acadêmicas e utilitários
from _utils.processadores import ClassificadoresAcademicos, ProcessadoresAcademico, DiagnosticoDataframe
from _utils.sharepoint_connector import ConectorSharePoint
from _utils.utilidades import Utilidades
from _utils.outlook_connector import ConectorOutlook

# Instanciação das ferramentas de processamento e conectores
process = ProcessadoresAcademico()
classif = ClassificadoresAcademicos()
utils = Utilidades()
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

# Desativa o aviso de SettingWithCopyWarning para evitar alertas em atribuições diretas
pd.options.mode.chained_assignment = None
# Ignora avisos específicos do motor openpyxl e SQLAlchemy para uma saída mais limpa
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
# Configura o limite de exibição de linhas e colunas para visualização de dados
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
# Define a formatação padrão de floats para 8 casas decimais
pd.options.display.float_format = '{:.8f}'.format


# ### Configuração de conexões

# In[]:

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_FAM')
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

try:

    diretorioRaiz = '//f-fam2-fsprd01/Departamentos/Informações Gerenciais'
    diretorioLocalPC = 'Z:/Informações Gerenciais'
    diretorio = None

    if os.path.exists(diretorioRaiz):
        diretorio = diretorioRaiz
    elif os.path.exists(diretorioLocalPC):
        diretorio = diretorioLocalPC
    else:
        print("Nenhum dos diretórios pode ser acessado. Verifique a conexão de rede ou o mapeamento da unidade Z:")
        sys.exit(1)

    # # Import de classes

    # In[4]:

    filepath_classe = str(base_path)

    if filepath_classe not in sys.path:
        sys.path.append(filepath_classe)

    # # Pré-processamento dos dados

    # In[5]:

    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/')
    nome_arquivo = 'df_matriculas_t.csv'

    df_matriculas_t = pd.read_csv(f'{filepath}/{nome_arquivo}',sep=';', decimal=',', encoding='utf-8', 
                                parse_dates=['DTNASCIMENTO','DTINGRESSO','DTMATRICULA','DTALTERACAO','DTASSINATURA'],
                                dtype={'CPF':'str', 'CODCONTRATO':'str', 'CODCAMPUS':'str', 'TELEFONE1': 'str', 'TELEFONE2': 'str'})


    # =============================================================================
    # BLOCO DE CONFIGURAÇÃO DINÂMICA DE PERÍODOS, VAGAS E LAYOUT DO E-MAIL (LEGO)
    # =============================================================================

    config_periodos = {
        '2027/1': {
            'vagas_ingresso': {'Vestibular': 35, 'Enem': 80, 'Portador de Diploma': 46, 'Transferência Externa': 100},
            'total_vagas_geral': 700,
            # Defina a ordem que os blocos vão aparecer, ou remova os que não quer usar
            'layout_modulos': [
                'kpis',
                #'tabela_ocupacao',
                'tabela_ingresso', 
                #'tabela_conversao'
            ],
            # Defina quais KPIs individuais vão compor o bloco 'kpis' acima
            'layout_kpis': [
                'novos_alunos', 
                'cancelamentos', 
                #'total_alunos', 
                #'vagas_ociosas'
            ]
        }
        ,'2026/2': {
            'vagas_ingresso': {'Vestibular': 10, 'Enem': 0, 'Portador de Diploma': 0, 'Transferência Externa': 50},
            'total_vagas_geral': 780,
            # Defina a ordem que os blocos vão aparecer, ou remova os que não quer usar
            'layout_modulos': [
                'kpis',
                'tabela_conversao',
                #'tabela_ingresso', 
                'tabela_ocupacao'
            ],
            # Defina quais KPIs individuais vão compor o bloco 'kpis' acima
            'layout_kpis': [
                #'novos_alunos', 
                #'cancelamentos', 
                'total_alunos', 
                'vagas_ociosas'
            ]
        }
        # ,'2026/1': {
        #     'vagas_ingresso': {'Vestibular': 30, 'Enem': 20, 'Portador de Diploma': 30, 'Transferência Externa': 60},
        #     'total_vagas_geral': 780,
        #     # Defina a ordem que os blocos vão aparecer, ou remova os que não quer usar
        #     'layout_modulos': [
        #         'kpis',
        #         'tabela_conversao',
        #         #'tabela_ingresso', 
        #         'tabela_ocupacao'
        #     ],
        #     # Defina quais KPIs individuais vão compor o bloco 'kpis' acima
        #     'layout_kpis': [
        #         #'novos_alunos', 
        #         #'cancelamentos', 
        #         'total_alunos', 
        #         'vagas_ociosas'
        #     ]
        # }
    }

    periodos_alvo = [
        {'atual': '2027/1', 'anterior': '2026/2'},
        {'atual': '2026/2', 'anterior': '2026/1'}
    ]


    # # Função de Processamento por Período

    def processar_indicadores_periodo(df_base, periodo_letivo, periodo_anterior, vagas_map, total_vagas, layout_modulos, layout_kpis, curso='018'):
        """
        Filtra os dados e monta as peças HTML sob demanda, retornando 
        apenas o que foi configurado na ordem solicitada para o semestre.
        """
        # Filtragem: Somente Medicina
        df_alunos_medicina = df_base.loc[
            (df_base.W_CATEGORIA_STATUS.isin(['Matriculado','Evadido']))
            &(df_base.W_PERIODO_LETIVO == periodo_letivo)
            &(df_base.CODCURSO == curso)
            #&(df_base.W_TIPO_ALUNO != 'DP/ADAP')
        ]

        df_alunos_medicina['FORMA_INGRESSO'] = df_alunos_medicina['FORMA_INGRESSO'].str.strip()
        df_alunos_medicina['FORMA_INGRESSO'] = df_alunos_medicina['FORMA_INGRESSO'].replace(
            'Seleção Simplificada - Vagas Remanescentes', 'Transferência Externa'
        )

        # Cálculos Matemáticos e de Base
        base_potencial = df_base.loc[
            ((df_base.W_CATEGORIA_STATUS == 'Matriculado') | (df_base.W_CATEGORIA_STATUS == 'Concluido'))
            &(df_base.W_TIPO_ENTRADA != 'Formando')
            &(df_base.W_PERIODO_LETIVO == periodo_anterior)
            &(df_base.CODCURSO == curso)
            &(df_base.W_TIPO_ALUNO != 'DP/ADAP')
        ]['ID_ALUNO'].nunique()

        total_alunos = df_alunos_medicina.query('W_CATEGORIA_STATUS.isin(["Matriculado","Concluido"])')['ID_ALUNO'].nunique()
        alunos_ingressos = df_alunos_medicina.loc[((df_alunos_medicina.W_CATEGORIA_STATUS == 'Matriculado') | (df_alunos_medicina.W_CATEGORIA_STATUS == 'Concluido')) & (df_alunos_medicina.W_TIPO_ALUNO == 'Ingresso')]['ID_ALUNO'].nunique()
        
        base_convertida = df_alunos_medicina.loc[((df_alunos_medicina.W_CATEGORIA_STATUS == 'Matriculado') | (df_alunos_medicina.W_CATEGORIA_STATUS == 'Concluido')) & (df_alunos_medicina.W_TIPO_ALUNO != 'Ingresso')]['ID_ALUNO'].nunique()
        evasao_veteranos = df_alunos_medicina.loc[((df_alunos_medicina.W_CATEGORIA_STATUS == 'Evadido') & (df_alunos_medicina.SEMESTRE != 1) & (df_alunos_medicina.TIPO_MATRICULA == "Rematrícula"))]['ID_ALUNO'].nunique()
        evasao_ingressos = df_alunos_medicina.loc[(df_alunos_medicina.W_CATEGORIA_STATUS == 'Evadido') & (~df_alunos_medicina.TIPO_MATRICULA.isin(["Rematrícula", "Trancamento"]))]['ID_ALUNO'].nunique()
        
        evasao_total = evasao_veteranos + evasao_ingressos
        percentual_evasao = (evasao_veteranos / base_convertida) if base_convertida > 0 else 0
        vagas_ociosas = total_vagas - total_alunos
        percentual_ocupacao = (total_alunos / total_vagas) if total_vagas > 0 else 0

        # Construção dos Relatórios e DataFrames
        df_agrupado = df_alunos_medicina.groupby('FORMA_INGRESSO').apply(lambda x: pd.Series({
            'Matriculados Ativos': x[((x.W_CATEGORIA_STATUS == 'Matriculado') | (x.W_CATEGORIA_STATUS == 'Concluido')) & (x.W_TIPO_ALUNO == 'Ingresso')]['ID_ALUNO'].nunique(),
            'Matrículas Canceladas': x[(x.W_CATEGORIA_STATUS == 'Evadido') & (x.TIPO_MATRICULA.isin(["Matrícula"]))]['ID_ALUNO'].nunique()
        }), include_groups=False).reset_index()

        df_resumo = pd.DataFrame({'FORMA_INGRESSO': list(vagas_map.keys())})
        df_resumo = pd.merge(df_resumo, df_agrupado, on='FORMA_INGRESSO', how='left').fillna(0)
        
        df_resumo['Matriculados Ativos'] = df_resumo['Matriculados Ativos'].astype(int)
        df_resumo['Matrículas Canceladas'] = df_resumo['Matrículas Canceladas'].astype(int)
        df_resumo['Vagas no último edital'] = df_resumo['FORMA_INGRESSO'].map(vagas_map).fillna(0)

        calouros_list = ['Vestibular', 'Enem', 'Portador de Diploma']
        df_calouros = df_resumo[df_resumo['FORMA_INGRESSO'].isin(calouros_list)]
        df_transf = df_resumo[df_resumo['FORMA_INGRESSO'] == 'Transferência Externa']

        subtotal_calouros = pd.DataFrame({
            'FORMA_INGRESSO': ['Total Calouros 1º Semestre'],
            'Matriculados Ativos': [df_calouros['Matriculados Ativos'].sum()],
            'Matrículas Canceladas': [df_calouros['Matrículas Canceladas'].sum()],
            'Vagas no último edital': [df_calouros['Vagas no último edital'].sum()]
        })

        total_geral = pd.DataFrame({
            'FORMA_INGRESSO': ['Total'],
            'Matriculados Ativos': [df_resumo['Matriculados Ativos'].sum()],
            'Matrículas Canceladas': [df_resumo['Matrículas Canceladas'].sum()],
            'Vagas no último edital': [df_resumo['Vagas no último edital'].sum()]
        })

        df_report_final = pd.concat([df_calouros, subtotal_calouros, df_transf, total_geral], ignore_index=True)
        df_report_final.rename(columns={'FORMA_INGRESSO':'Forma de Ingresso'}, inplace=True)
        df_report_final = df_report_final.astype({'Vagas no último edital':'Int64'})

        df_report_final = df_report_final.loc[
            (df_report_final['Matriculados Ativos'] > 0) | 
            (df_report_final['Matrículas Canceladas'] > 0) | 
            (df_report_final['Vagas no último edital'] > 0)
        ]

        df_report_base = pd.DataFrame({
            "": ["Base potencial", "Matriculados Ativos", "Evadidos", "% Evadidos"],
            periodo_letivo: [int(base_potencial), int(base_convertida), int(evasao_veteranos), f"{percentual_evasao:.2%}"]
        })

        df_report_geral = pd.DataFrame({
            "": ["Alunos matriculados", "Total de vagas", "% Ocupação"],
            " ": [int(total_alunos), int(total_vagas), f"{percentual_ocupacao:.2%}"]
        })

        # =============================================================================
        # GERAÇÃO DAS PEÇAS HTML (O "ESTOQUE" DO LEGO)
        # =============================================================================
        
        # Dicionário de KPIs disponíveis
        pecas_kpis = {
            'novos_alunos': f"<div class='kpi-item'>Total de novos alunos: <span class='kpi-value'>{alunos_ingressos}</span></div>",
            'cancelamentos': f"<div class='kpi-item'>Total de cancelamentos: <span class='kpi-value'>{evasao_total}</span> <small>(ingressantes e veteranos)</small></div>",
            'vagas_ociosas': f"<div class='kpi-item'>Total de vagas ociosas: <span class='kpi-value'>{vagas_ociosas}</span></div>",
            'total_alunos': f"<div class='kpi-item'>Total geral de alunos: <span class='kpi-value'>{total_alunos}</span> <small>(ingressantes e veteranos)</small></div>"
        }

        # Monta a div do KPI apenas com o que foi solicitado na configuração
        kpis_selecionados = "".join([pecas_kpis[k] for k in layout_kpis if k in pecas_kpis])
        html_kpis = f"<div class='kpi-container'>{kpis_selecionados}</div>" if kpis_selecionados else ""

        # Dicionário de Tabelas disponíveis
        def destacar_totais(row):
            totais = ['Total Calouros 1º Semestre', 'Total']
            if row['Forma de Ingresso'] in totais:
                return ['background-color: #fce4d6; font-weight: bold; color: #d35400;'] * len(row)
            return [''] * len(row)

        styler1 = df_report_final.style.apply(destacar_totais, axis=1)
        try:
            html_tabela1_corpo = styler1.hide(axis='index').to_html()
        except:
            html_tabela1_corpo = styler1.hide_index().to_html()

        pecas_modulos = {
            'kpis': html_kpis,
            'tabela_ingresso': f"<div class='titulo-tabela'>Detalhamento por Forma de Ingresso</div>" + html_tabela1_corpo,
            'tabela_conversao': f"<div class='titulo-tabela'>Análise de Conversão e Evasão (Veteranos)</div>" + df_report_base.to_html(index=False, classes='table'),
            'tabela_ocupacao': f"<div class='titulo-tabela'>Resumo de Ocupação Geral</div>" + df_report_geral.to_html(index=False, header=False, classes='table')
        }

        # =============================================================================
        # MONTAGEM FINAL DO BLOCO DO SEMESTRE
        # =============================================================================
        # Pega apenas os módulos solicitados na ordem exata da lista
        html_final_semestre = "".join([pecas_modulos[mod] for mod in layout_modulos if mod in pecas_modulos])

        return html_final_semestre


    # # Geração Dinâmica do Corpo do E-mail

    blocos_html = ""
    titulos_assunto = []

    # Loop processando cada período listado na configuração
    for p in periodos_alvo:
        p_atual = p['atual']
        p_anterior = p['anterior']
        titulos_assunto.append(p_atual)
        
        # Busca a configuração do período (fallback com layout vazio para evitar quebras)
        cfg = config_periodos.get(p_atual, {
            'vagas_ingresso': {},
            'total_vagas_geral': 0,
            'layout_modulos': [],
            'layout_kpis': []
        })
        
        # Chama a função passando os parâmetros do dicionário
        html_gerado = processar_indicadores_periodo(
            df_base=df_matriculas_t, 
            periodo_letivo=p_atual, 
            periodo_anterior=p_anterior,
            vagas_map=cfg['vagas_ingresso'],
            total_vagas=cfg['total_vagas_geral'],
            layout_modulos=cfg.get('layout_modulos', []),
            layout_kpis=cfg.get('layout_kpis', [])
        )
        
        # Concatena o bloco gerado no layout global
        blocos_html += f"<div class='titulo-periodo'>Período {p_atual}</div>" + html_gerado


    # # Configuração do E-mail Dinâmico

    caminho_assinatura = base_path / 'ass_inf_gerencialpng.png'
    with open(caminho_assinatura, "rb") as img_file:
        assinatura_b64 = base64.b64encode(img_file.read()).decode('utf-8')

    estilo = """
    <style>
        body { font-family: 'Segoe UI', Calibri, sans-serif; color: #333; }
        .kpi-container { margin: 20px 0; }
        .kpi-item { font-size: 14px; margin-bottom: 5px; }
        .kpi-value { font-weight: bold; color: #e67e22; }
        table { border-collapse: collapse; width: 100%; max-width: 800px; margin-bottom: 30px; }
        th { background-color: #e67e22; color: white; text-align: left; padding: 10px; font-size: 13px; }
        td { border: 1px solid #dee2e6; padding: 8px; font-size: 12px; }
        tr:nth-child(even) { background-color: #f8f9fa; }
        .titulo-tabela { font-size: 16px; font-weight: bold; color: #e67e22; margin-bottom: 10px; border-bottom: 2px solid #e67e22; display: inline-block; }
        .titulo-periodo { font-size: 20px; font-weight: bold; color: #333; margin-top: 20px; margin-bottom: 10px; border-bottom: 1px solid #ccc; padding-bottom: 5px; }
        .footer { margin-top: 30px; font-size: 11px; color: #777; border-top: 1px solid #eee; padding-top: 10px; }
    </style>
    """

    saudacao = f"<p>Prezados,<br><br>Seguem os indicadores atualizados de matrículas do curso de <strong>Medicina</strong> para os períodos recentes:</p>"

    fonte = f"<p style='font-size: 11px; color: #999;'><strong>Fonte:</strong> Informações Gerenciais | Atualizado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>"

    assinatura = f"""
    <div class='footer'>
        <span>Atenciosamente,</span><br>
        <strong>Informações Gerenciais</strong><br>
        Centro Universitário das Américas - FAM<br>
        <img src="data:image/png;base64,{assinatura_b64}" alt="Assinatura" style="margin-top:10px;">
    </div>
    """

    # Montagem final do Corpo HTML
    corpo_html = estilo + saudacao + blocos_html + fonte + assinatura

    assunto_email = f"Report Matrículas Medicina - {' e '.join(titulos_assunto)} - {datetime.now().strftime('%d/%m/%Y')}"

    # Disparo Teste

    oc.enviar_email(
        remetente='informacoesgerenciais@vemprafam.com.br',
        destinatarios=['luis.lazarim@vemprafam.com.br'],
        assunto=assunto_email,
        corpo_html=corpo_html
    )

    # Disparo Oficial

    oc.enviar_email(
        remetente='informacoesgerenciais@vemprafam.com.br',
        destinatarios=[
            'karla.macedo@agpanda.com.br', 
            'vitor.rangel@agpanda.com.br',
            'adriana.kanamori@agpanda.com.br',
            'clarissa.rodrigues@agpanda.com.br',
            'luciana.queiroz@agpanda.com.br',
            'aecio.nunes@agpanda.com.br',
            'fabio.takeuti@agpanda.com.br',
            'cinthia.silva@agpanda.com.br',
            'david.rodrigues@agpanda.com.br',
            'juliana.sdias@agpanda.com.br',
            'nilson.cardia@vemprafam.com.br',
            'cyllara.serrano@vemprafam.com.br',
            'rubens.joaquim@crefisa.com.br',
            'noberth.menezes@crefisa.com.br',
            'gregori.cruz@crefisa.com.br',
        ],
        assunto=assunto_email,
        corpo_html=corpo_html
    )

    status_execucao = 1
    
except Exception as e:
    print(f"Erro durante a execução principal: {e}")
    status_execucao = 0

finally:
    dt_termino = datetime.now()
    
    try:
        if server and database and username and password:
            conn_log = pyodbc.connect(
                f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}",
                timeout=30
            )
            cursor_log = conn_log.cursor()
            
            cursor_log.execute("""
                INSERT INTO DB_INFO_GERENCIAIS_FAM..TB_GI_LOG_ROTINA (CODROTINA, STATUS, DTEXECUSAO, DTTERMINO)
                VALUES (?, ?, ?, ?)
            """, (codigo_rotina, str(status_execucao), dt_execucao, dt_termino))
            
            conn_log.commit()
            conn_log.close()
            
    except Exception as e_log:
        print(f"Alerta: Falha ao gravar o log de execução no banco - {e_log}")