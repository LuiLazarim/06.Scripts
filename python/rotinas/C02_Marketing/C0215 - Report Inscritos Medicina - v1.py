import pandas as pd
import sys
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
from io import BytesIO
import base64
import shutil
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

import _utils.utilidades as utils
us = utils.Utilidades()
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

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format

diretorioRaiz = '//f-fam2-fsprd01/Departamentos/Informações Gerenciais'
diretorioLocalPC = 'Z:/Informações Gerenciais'
diretorio = None

if os.path.exists(diretorioRaiz):
    diretorio = diretorioRaiz
elif os.path.exists(diretorioLocalPC):
    diretorio = diretorioLocalPC
else:
    print("Nenhum dos diretórios pode ser acessado. Verifique a conexão de rede ou o mapeamento da unidade Z:")
    print(f" - {diretorioRaiz}")
    print(f" - {diretorioLocalPC}")
    sys.exit(1)

arquivo_origem = f"{diretorio}/02-Restrito/Script/rotinas/C02 - Marketing/C0215 - Base inscritos - medicina - port. diplima e ENEM - 2026_2.xlsm"
macro = "AtualizarRelatorio"

us.atualizar_excel_com_macro(arquivo_origem, macro)

time.sleep(5)

hoje = datetime.now().strftime('%Y-%m-%d')
nome_arquivo = f'Base inscritos - medicina - port. diplima e ENEM - 2026_2.xlsm'
nome_pasta_sp = '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/15 - Inscrições medicina'
nome_pasta_temp = f'{diretorio}/02-Restrito/temp/'

with open(arquivo_origem, 'rb') as f:
    buffer = BytesIO(f.read())
    sp_fam.upload_buffer(buffer, nome_pasta_sp, nome_arquivo)

caminho_destino = os.path.join(nome_pasta_temp, nome_arquivo)

try:
    shutil.copy2(arquivo_origem, caminho_destino)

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
    
    atualizacao_hoje = datetime.now().strftime('%d/%m/%Y')
    bloco_html = f"""
    <p>Prezados,</p>
    <p>Segue em anexo o relatório de inscritos da medicina atualizado em <b>{atualizacao_hoje}</b>.</p>
    <br>
    """
    fonte = f"<p style='font-size: 11px; color: #999;'><strong>Fonte:</strong> Informações Gerenciais | Atualizado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</p>"
    mailing_auto =  """
        <p style="font-size: 11px; color: #666;">
            <i>⚠️ Este é um e-mail gerado e enviado automaticamente. Por favor, não responda a esta mensagem.</i>
        </p>
    """
    caminho_assinatura = base_path / 'ass_inf_gerencialpng.png'
    with open(caminho_assinatura, "rb") as img_file:
        assinatura_b64 = base64.b64encode(img_file.read()).decode('utf-8')
    assinatura = f"""
        <div class='footer'>
            <span>Atenciosamente,</span><br>
            <strong>Informações Gerenciais</strong><br>
            Centro Universitário das Américas - FAM<br>
            <img src="data:image/png;base64,{assinatura_b64}" alt="Assinatura" style="margin-top:10px;">
        </div>
    """

    corpo_html = estilo + bloco_html + fonte + mailing_auto + assinatura

    oc.enviar_email(
        remetente='informacoesgerenciais@vemprafam.com.br',
        destinatarios=[
            'clarissa.rodrigues@agpanda.com.br',
            'simone.coelho@teletoscana.com.br',
            'robson.guerra@teletoscana.com.br',
            'bruna.tsilva@vemprafam.com.br',
            'vitor.rangel@agpanda.com.br',
            'adriana.kanamori@agpanda.com.br'
        ],
        assunto=f'Relatório de Inscritos - Medicina - Atualizado - {hoje}',
        corpo_html=corpo_html,
        anexos=[caminho_destino]
    )

    oc.enviar_email(
        remetente='informacoesgerenciais@vemprafam.com.br',
        destinatarios=[
            'luis.lazarim@vemprafam.com.br'
        ],
        assunto=f'Relatório de Inscritos - Medicina - Atualizado - {hoje}',
        corpo_html=corpo_html,
        anexos=[caminho_destino]
    )
    
    os.remove(caminho_destino)

except FileNotFoundError:
    print("Pasta ou arquivo não localizado.")
except Exception as e:
    print(f"Erro: {e}")

