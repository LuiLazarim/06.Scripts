# # Importe de bibliotecas

# In[]:

import os
import sys
import warnings
from datetime import datetime
from pathlib import Path

import pandas as pd
import psutil
import pyodbc
from dotenv import load_dotenv

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'C0207'
status_execucao = 0


def definir_prioridade(nivel="NORMAL"):
    p = psutil.Process(os.getpid())
    if nivel == "ALTA":
        p.nice(psutil.HIGH_PRIORITY_CLASS)
    elif nivel == "BAIXA":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)


definir_prioridade("ALTA")

os.environ['CURL_CA_BUNDLE'] = ''

# base_path = .../06.Scripts/python/rotinas
base_path = Path(__file__).resolve().parent.parent
repo_root = base_path.parent.parent  # .../06.Scripts

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True)

from _utils.sharepoint_connector import ConectorSharePoint

sp_crefisa = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_CREFISA'),
    client_secret=os.getenv('CLIENT_SECRET_CREFISA'),
    tenant_id=os.getenv('TENANT_ID_CREFISA'),
    host=os.getenv('SHAREPOINT_HOST_CREFISA'),
    site_path=os.getenv('SITE_PATH_CREFISA')
)
sp_fam = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    host=os.getenv('SHAREPOINT_HOST_FAM'),
    site_path=os.getenv('SITE_PATH_FAM')
)

# # Configurações globais

# In[]:

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format

# Caminho do script SQL homologado (fonte única da consulta)
sql_path = repo_root / "sql" / "C02_Marketing" / "C0207_Inscricoes_Funil_Holistico.sql"

# Nome do arquivo de saída no SharePoint
# (Altere para 'FAM_Inscricoes.xlsx' quando desejar substituir definitivamente o relatório legado)
nome_arquivo_saida = 'FAM_Inscricoes_Funil_Holistico.xlsx'

# # Pré-processamento dos dados

# ### Configuração de conexões e execução da consulta

# In[]:

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_CREFISA')
username = os.getenv('DB_USER_GI_CREFISA')
password = os.getenv('DB_PASSWORD_GI_CREFISA')

conn = None

try:
    if not username:
        raise ValueError("Arquivo .env não encontrado ou a variável DB_USER_GI_CREFISA está vazia.")
    if not all([server, database, username, password]):
        raise ValueError("Faltam variáveis de ambiente. Verifique o arquivo .env")
    if not sql_path.exists():
        raise FileNotFoundError(f"Script SQL não localizado em: {sql_path}")

    query_sql = sql_path.read_text(encoding='utf-8')

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}",
        timeout=60
    )
    conn.timeout = 2700

    cursor = conn.cursor()
    cursor.execute(query_sql)

    # Avança eventuais result sets intermediários (temp tables / sp_executesql) até o SELECT final
    while cursor.description is None:
        if not cursor.nextset():
            break

    if cursor.description is None:
        raise RuntimeError("A consulta SQL foi executada, mas não retornou nenhum conjunto de dados.")

    colunas = [desc[0] for desc in cursor.description]
    registros = cursor.fetchall()
    inscricoes = pd.DataFrame.from_records(registros, columns=colunas)

    cursor.close()
    conn.close()
    conn = None

    print(f"Consulta concluída com sucesso: {len(inscricoes):,} linhas x {len(inscricoes.columns)} colunas.")

    # Exportação para o SharePoint (Crefisa e FAM)
    sp_crefisa.salvar_dataframe(
        inscricoes,
        '/02 - Marketing/07 - FAM Inscrições',
        nome_arquivo_saida
    )

    sp_fam.salvar_dataframe(
        inscricoes,
        '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/7 - FAM Inscrições',
        nome_arquivo_saida
    )

    status_execucao = 1

except Exception as e:
    print(f"Erro durante a execução principal: {e}")
    status_execucao = 0
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass

finally:
    dt_termino = datetime.now()

    try:
        if all([server, database, username, password]):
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
