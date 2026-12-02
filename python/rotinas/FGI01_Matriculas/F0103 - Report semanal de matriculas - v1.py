# %%
#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[1]:

import pandas as pd
import os
import psutil
import sys
import base64
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
import warnings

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

from _utils.outlook_connector import ConectorOutlook
oc = ConectorOutlook(
    client_id=os.getenv('CLIENT_ID_EMAIL_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_EMAIL_FAM'),
    tenant_id=os.getenv('TENANT_ID_EMAIL_FAM')
)

from _utils.sharepoint_connector import ConectorSharePoint
sp_fam = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    host=os.getenv('SHAREPOINT_HOST_FAM'),
    site_path=os.getenv('SITE_PATH_FAM')
)

# # Configurações globais

# In[2]:

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


# # Validador de diretório raiz e Pasta Temporária

# In[3]:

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

# Configuração da pasta temporária
pasta_temp = Path(f'{diretorio}/02-Restrito/Relatórios/Temp')
pasta_temp.mkdir(parents=True, exist_ok=True)

# # Download do Arquivo do SharePoint

# In[4]:

hoje = datetime.now().strftime('%Y-%m-%d')
nome_arquivo = f'Report_Matriculas_378_{hoje}.xlsm'
nome_pasta_sp = '/1 - Central de Atividades/1 - Periodico/13 - Informações Gerenciais/01 - Report matriculas'

# Define o caminho local onde o arquivo baixado será salvo temporariamente
caminho_arquivo_anexo = pasta_temp / nome_arquivo

# Baixa o arquivo do SharePoint para a pasta temporária
# Obs: Verifique se o método de download da sua classe ConectorSharePoint tem esse nome exato.
try:
    sp_fam.download_file(nome_pasta_sp, nome_arquivo, str(caminho_arquivo_anexo))
except Exception as e:
    print(f"Erro ao baixar o arquivo do SharePoint: {e}")


# # Dicionários e Variáveis de Ambiente

# In[5]:

periodo_letivo = '2026/2'
data_extracao_dt = datetime.now()
data_extracao = data_extracao_dt.strftime('%d/%m/%Y')
data_semana_anterior = (data_extracao_dt - timedelta(days=7)).strftime('%d/%m/%Y')

# KPIs fictícios baseados no modelo (Substituir pela sua lógica pandas real)
matriculas_totais = 22218
total_rematriculas = 19514
conv_rematriculas = 89.6
total_ingressos = 2704

ead_mat = 12769
ead_conv = 89.8
pres_mat = 8059
pres_conv = 90.0
med_mat = 481
med_conv = 94.6
semi_mat = 909
semi_conv = 78.2

calouros = 1888
meta_atingimento = 83.61


# # Geração e Salvamento de Imagens

# In[6]:

caminho_img_comparativa = pasta_temp / 'tabela_comparativa.png'
caminho_img_visao_geral = pasta_temp / 'grafico_visao_geral.png'
caminho_img_eixos = pasta_temp / 'grafico_eixos.png'
caminho_img_captacao = pasta_temp / 'grafico_captacao.png'


# # Configuração do E-mail Dinâmico

# In[7]:

# 1. Preparação das Imagens
def get_base64_image(caminho_arquivo):
    try:
        with open(caminho_arquivo, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except FileNotFoundError:
        return ""

caminho_assinatura = base_path / 'ass_inf_gerencialpng.png'

assinatura_b64 = get_base64_image(caminho_assinatura)
img_visao_comparativa_b64 = get_base64_image(caminho_img_comparativa)
img_visao_geral_b64 = get_base64_image(caminho_img_visao_geral)
img_eixos_b64 = get_base64_image(caminho_img_eixos)
img_captacao_b64 = get_base64_image(caminho_img_captacao)

# 2. Estilização CSS e Estruturação
estilo = """
<style>
    body { font-family: 'Segoe UI', Calibri, sans-serif; color: #333; font-size: 14px;}
    h3 { color: #e67e22; border-bottom: 2px solid #e67e22; display: inline-block; margin-bottom: 5px; }
    ul { margin-top: 5px; }
    .footer { margin-top: 30px; font-size: 11px; color: #777; border-top: 1px solid #eee; padding-top: 10px; }
</style>
"""

corpo_texto = f"""
<p>Bom dia a todos,</p>
<p>Segue o resumo semanal do Acompanhamento Diário de Matrículas, refletindo os dados mais recentes.</p>

<h3>Comparativo entre {data_semana_anterior} a {data_extracao} ⚠️</h3><br>
<img src="data:image/png;base64,{img_visao_comparativa_b64}" alt="Tabela Comparativa" style="width: 100%; max-width: 600px; height: auto;"><br>
<p style="font-size: 12px; color: #777;">*Para mais detalhes, consulte o relatório anexo “Relatório de Matriculas (378)”</p>

<h3>Visão Geral 📊</h3>
<ul>
    <li><strong>Matrículas Totais:</strong> {f"{matriculas_totais:,.0f}".replace(",", ".")}</li>
    <li><strong>Total Rematrículas:</strong> {f"{total_rematriculas:,.0f}".replace(",", ".")} (Conversão de {conv_rematriculas}%)</li>
    <li><strong>Total Ingressos:</strong> {f"{total_ingressos:,.0f}".replace(",", ".")}</li>
</ul>
<img src="data:image/png;base64,{img_visao_geral_b64}" alt="Gráfico Visão Geral" style="width: 100%; max-width: 600px; height: auto;"><br>

<h3>Visão por Modalidade 🏢💻</h3>
<ul>
    <li><strong>EAD:</strong> {f"{ead_mat:,.0f}".replace(",", ".")} matrículas totais (Conversão de {ead_conv}%)</li>
    <li><strong>Presencial:</strong> {f"{pres_mat:,.0f}".replace(",", ".")} matrículas totais (Conversão de {pres_conv}%)</li>
    <li><strong>Medicina:</strong> {med_mat} matrículas totais (Conversão de {med_conv}%)</li>
    <li><strong>Semipresencial:</strong> {semi_mat} matrículas totais (Conversão de {semi_conv}%)</li>
</ul>

<h3>Desempenho por Eixo e Tipo de Entrada 🎯</h3>
<ul>
    <li><strong>Liderança por Eixo:</strong> Negócios apresenta o maior volume com 7.347 matrículas, seguido por Saúde com 5.298.</li>
    <li><strong>Composição da Base:</strong> A maior concentração de matrículas está entre Veteranos (13.370) e Formandos (4.624).</li>
</ul>
<img src="data:image/png;base64,{img_eixos_b64}" alt="Gráfico Eixos" style="width: 100%; max-width: 300px; height: auto;"><br>

<h3>Captação de Calouros 🚀</h3>
<ul>
    <li><strong>Ingressos (Calouros):</strong> {f"{calouros:,.0f}".replace(",", ".")} matriculados.</li>
    <li><strong>Atingimento da Meta:</strong> {meta_atingimento}% no período atual.</li>
</ul>
<img src="data:image/png;base64,{img_captacao_b64}" alt="Gráfico Captação" style="width: 100%; max-width: 600px; height: auto;"><br>

<p>Para aplicar filtros específicos por curso ou turno e visualizar os microdados, acessem o painel completo através do link abaixo:<br><br>
🔗 <a href="https://app.powerbi.com/groups/me/apps/811a87b2-8243-49e0-8e8f-365e93cc1800/reports/c0d8cd53-442c-4b7a-acbd-7a75712e464d/7547ca5d5fe86e346dbd?ctid=a0d001bc-4420-4efd-b908-9ab2de0d9e16&experience=power-bi" style="background-color:#e67e22; color:white; padding:10px 20px; text-decoration:none; border-radius:5px; font-weight:bold; display:inline-block;">Acessar Painel Completo</a></p>

<p>Qualquer dúvida em relação aos números apresentados, encaminhar para informacoesgerenciais@vemprafam.com.br</p>

<p style='font-size: 11px; color: #999;'><strong>Fonte:</strong> Informações Gerenciais | Processamento em {data_extracao}</p>
"""

assinatura = f"""
<div class='footer'>
    <span>Atenciosamente,</span><br>
    <strong>Informações Gerenciais</strong><br>
    Centro Universitário das Américas - FAM<br>
    <img src="data:image/png;base64,{assinatura_b64}" alt="Assinatura" style="margin-top:10px;">
</div>
"""

corpo_html = estilo + corpo_texto + assinatura

# 3. Disparo do E-mail
assunto_email = f"[GI] Resumo Semanal - Acompanhamento de Matrículas - {data_extracao}"

# Lista com os anexos a serem enviados
lista_anexos = []
if caminho_arquivo_anexo.exists():
    lista_anexos.append(str(caminho_arquivo_anexo))

oc.enviar_email(
    remetente='informacoesgerenciais@vemprafam.com.br',
    destinatarios=[
        # 'nilson.cardia@vemprafam.com.br', 'cyllara.serrano@vemprafam.com.br', 'patricia.bernardo@vemprafam.com.br', 
        # 'coordenadores.eixo@vemprafam.com.br','coordenadores.presencial@vemprafam.com.br','coordenadores.ead@vemprafam.com.br',
        # 'vitor.rangel@agpanda.com.br', 'adriana.kanamori@agpanda.com.br', 'karla.macedo@agpanda.com.br','david.rodrigues@agpanda.com.br',
        # 'planejamento.academico@vemprafam.com.br', 'anapaula.fuentes@vemprafam.com.br',
        # 'rubens.joaquim@crefisa.com.br', 'noberth.menezes@crefisa.com.br','gregori.cruz@crefisa.com.br',
        'luis.lazarim@vemprafam.com.br'
    ],
    assunto=assunto_email,
    corpo_html=corpo_html,
    anexos=lista_anexos
)