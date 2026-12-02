import pandas as pd
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings
from datetime import datetime

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'C040701'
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

# # Pré-processamento dos dados

# ### Configuração de conexões

# In[]:

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_FAM')
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

try:
    if not username:
        print(f"Erro: arquivo não foi encontrato ou a variável DB_USER está vazia.")
    elif not all([server, database, username, password]):
        raise ValueError("Faltam variáveis de ambiente. Verifique o arquivo .env")
    else:
        try:
            conn = pyodbc.connect(
                f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}",
                timeout=60
            )
            conn.timeout = 1800
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")


    conn.execute(f"{database}..PRC_GI_NOVO_FAM_MATRICULAS")
    print("Atualização da procedure realizada !")

    conn.execute(f"{database}..SP_GI_MATRICULAS_FAM_GI")
    print("Atualização da procedure realizada !")

    conn.execute(f"{database}..SP_CARGA_TB_GI_MATRICULADOS_GI")
    print("Atualização da procedure realizada !")

    query_Matriculas = f"""

    SELECT 
        CUPOM AS CUPOM_FINAL,
        DATAMAT,
        COUNT(CASE WHEN PERFIL = 'EAD' THEN PERFIL END) EAD,
        COUNT(CASE WHEN PERFIL = 'PRESENCIAL' THEN PERFIL END) PRESENCIAL,
        COUNT(CASE WHEN PERFIL = 'PRE_EAD' THEN PERFIL END) PRE_EAD,
        COUNT(CASE WHEN PERFIL = 'PRE_PRESENCIAL' THEN PERFIL END) PRE_PRESENCIAL,
        COUNT(CASE WHEN PERFIL = 'SEMI' THEN PERFIL END) SEMI,
        COUNT(CASE WHEN PERFIL = 'PRE-SEMI' THEN PERFIL END) PRE_SEMI
        FROM ( 
            SELECT 
                CURSO,
                TIPO_CURSO,
                NOVO,
                RA,
                Inscricao,
                CPF,
                PERIODO,
                CODPERLET,
                STATUS,
                TIPOMATRICULA,
                DATAMAT,
                CONSULTORORIGEM,
                IDCONSULTOR,
                CASE
                    WHEN TIPO_CURSO = 'EAD' AND STATUS = 'Matriculado' THEN 'EAD'
                    WHEN TIPO_CURSO = 'PRESENCIAL' AND STATUS = 'Matriculado' THEN 'PRESENCIAL'
                    WHEN TIPO_CURSO = 'EAD' AND STATUS = 'Pré Matriculado (Menores)' THEN 'EAD-PRE'
                    WHEN TIPO_CURSO = 'PRESENCIAL' AND STATUS = 'Pré Matriculado (Menores)' THEN 'PRESENCIAL-PRE'
                    WHEN TIPO_CURSO = 'SEMIPRESENCIAL' AND STATUS = 'Matriculado' THEN 'SEMI'
                    WHEN TIPO_CURSO = 'SEMIPRESENCIAL' AND STATUS = 'Pré Matriculado (Menores)' THEN 'PRE_SEMI'
                    ELSE TIPO_CURSO 
                END AS PERFIL,
                CASE
                    WHEN CONSULTORORIGEM = '00355214_52226432809' THEN 'GLOBAL'
                    WHEN CONSULTORORIGEM LIKE '%280%' THEN SUBSTRING(CONSULTORORIGEM,CHARINDEX('280',CONSULTORORIGEM),7)
                    WHEN IDCONSULTOR LIKE '%280%' THEN SUBSTRING(IDCONSULTOR,CHARINDEX('280',IDCONSULTOR),7)
                    ELSE 'GLOBAL' 
                END AS CUPOM,
                CASE
                    WHEN CONSULTORORIGEM = '00355214_52226432809' THEN 'GLOBAL'
                    WHEN CONSULTORORIGEM LIKE '%280%' THEN 'TOSCANA'
                    WHEN IDCONSULTOR LIKE '%280%' THEN 'TOSCANA'
                    ELSE 'GLOBAL' 
                END AS CUPOM_FINAL
            FROM {database}..TB_GI_MATRICULADOS_GI
        WHERE 
            CODPERLET IN ('2026/2','S2026/2','E2026/2','SP2026/2')
            AND CURSO NOT IN ('Medicina')) a
        GROUP BY CUPOM, DATAMAT
        ORDER BY 2 ASC
    """

    Fam_Toscana_MAT = pd.read_sql(query_Matriculas, conn)

    sp_fam.salvar_dataframe(Fam_Toscana_MAT,'/1 - Central de Atividades/1 - Periodico/4 - Toscana/7 - Inscrições e Matrículas','FAM_MATRICULAS_TOSCANA_2026.2.xlsx')
    sp_crefisa.salvar_dataframe(Fam_Toscana_MAT,'/04 - Toscana/07 - Inscrições e Matrículas/01 - Matriculas','FAM_MATRICULAS_TOSCANA_2026.2.xlsx')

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