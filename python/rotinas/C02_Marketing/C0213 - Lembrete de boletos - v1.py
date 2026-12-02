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
codigo_rotina = 'C0213'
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
                f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={username};PWD={password}",
                timeout=60
            )
            conn.timeout = 900
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")

    # Parametros de datas para o intervalo de consulta no SQL server, gera as variáveis utilizadas na query de consulta
    hoje = pd.Timestamp.today()
    data_inicial = hoje.replace(day=1).strftime('%Y-%m-%d')
    data_final = (hoje.replace(day=1) + pd.offsets.MonthEnd(1)).strftime('%Y-%m-%d')

    df_lembrete_boletos = pd.read_sql(f"""
    DECLARE @DT_INICIAL DATE
    SET @DT_INICIAL = '{data_inicial}';
    DECLARE @DT_FIM DATE
    SET @DT_FIM = '{data_final}';

    WITH CTE_RAs_Ignorados AS (
        -- RA's que não podem ser enviado lembrete ou cobranças financeiras
        SELECT RA FROM (VALUES
            ('00264498'),('00345936'),('163890'),('00342561'),('00340564'),
            ('216635'),('00229063'),('00344830'),('00349893'),('00310541'),
            ('00353414'),('E0418044'),('00345406'),('114380'),('E0533547'),
            ('00348748'),('00344595'),('00267858'),('00352147'),('195165'),
            ('E0437364'),('126772'),('017186'),('E0533724'),('00340172'),
            ('00344824'),('00269630'),('00346163'),('00344642'),('00340007'),
            ('00294549'),('00340071'),('126683'),('00351641'),('00344537'),
            ('E0533621'),('00351826'),('00351968'),('E0534961'),('E0511480'),
            ('127975'),('E0531010'),('E0417163'),('E0527936'),('128349'),
            ('E0431372'),('00346895'),('125452'),('E0534410'),('021728'),
            ('128351'),('125581'),('00352430'),('00287465'),('E0502935'),
            ('E0525517'),('00263343'),('00293732'),('219276'),('00346424'),
            ('00223617'),('E0523718'),('00346438'),('E0532937'),('00339685'),
            ('00296140'),('00311982'),('00310578'),('00346574'),('00346405'),
            ('00223707'),('00311584'),('00223555'),('00342961'),('164559'),
            ('00339728'),('00342446'),('00344559'),('E0508400'),('154555'),
            ('00310513'),('00236441'),('E322857'),('029606'),('115590'),
            ('00339975'),('00344252'),('00348332'),('E0461946'),('00349932'),
            ('00346161'),('00292165'),('00339473'),('00353092'),('022803'),
            ('E0460388'),('00340495'),('E0430939'),('E0506429'),('00292948'),
            ('00350705'),('126732'),('E0436257'),('217326'),('00342943'),
            ('E0510617'),('00345868'),('E0417427'),('154200'),('152128'),
            ('00340013'),('00346585'),('00295820'),('00344958'),('00344403'),
            ('E0533472'),('00343073'),('00340069'),('00293788'),('012617'),
            ('00344189'),('E0477029'),('00345189'),('00334098'),('E0530531'),
            ('00288090')
        ) AS T(RA)
    )
    SELECT DISTINCT 
        PPESSOA.NOME, 
        PPESSOA.CPF,
        dbo.FN_LIMPA_TELEFONE(ISNULL(PPESSOA.TELEFONE1, PPESSOA.TELEFONE2)) AS TELEFONE,
        dbo.FN_LIMPA_EMAIL(PPESSOA.EMAIL) AS EMAIL,
        CASE
            WHEN FLAN.STATUSLAN = 0 THEN 'EM ABERTO'
            WHEN FLAN.STATUSLAN = 4 THEN 'BAIXADO PARCIALMENTE'
        END AS STATUS_LCTO,
        FTDO.DESCRICAO AS DOCUMENTO,
        SPARCELA.DTVENCIMENTO,
        SALUNO.RA,
        SPLETIVO.CODPERLET,
        STIPOMATRICULA.DESCRICAO AS TIPO_MATRICULA,
        SCURSO.NOME AS CURSO,
        SHABILITACAOALUNOCOMPL.FOLHAPAG AS FOLHA
    FROM DTOTVS02.CKGWZO_170332_RM_PD.DBO.SALUNO SALUNO (NOLOCK)
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.PPESSOA PPESSOA (NOLOCK) 
        ON SALUNO.CODPESSOA = PPESSOA.CODIGO
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SCONTRATO SCONTRATO (NOLOCK) 
        ON SALUNO.RA = SCONTRATO.RA 
        AND SALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SPARCELA SPARCELA (NOLOCK) 
        ON SCONTRATO.RA = SPARCELA.RA 
        AND SCONTRATO.CODCONTRATO = SPARCELA.CODCONTRATO 
        AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET 
        AND SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SLAN SLAN (NOLOCK) 
        ON SPARCELA.IDPARCELA = SLAN.IDPARCELA 
        AND SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.FLAN FLAN (NOLOCK) 
        ON SLAN.IDLAN = FLAN.IDLAN 
        AND FLAN.CODCOLIGADA = SLAN.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.FCFO FCFO (NOLOCK) 
        ON FLAN.CODCFO = FCFO.CODCFO 
        AND FCFO.CODCOLIGADA = FLAN.CODCOLCFO
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SMATRICPL SMATRICPL (NOLOCK) 
        ON SCONTRATO.IDPERLET = SMATRICPL.IDPERLET 
        AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL 
        AND SCONTRATO.RA = SMATRICPL.RA 
        AND SMATRICPL.CODCOLIGADA = SCONTRATO.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SSTATUS SSTATUS (NOLOCK) 
        ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA 
        AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SHABILITACAOFILIAL SHABILITACAOFILIAL (NOLOCK) 
        ON SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL 
        AND SHABILITACAOFILIAL.CODCOLIGADA = SMATRICPL.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SCURSO SCURSO (NOLOCK) 
        ON SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO 
        AND SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.FTDO FTDO (NOLOCK) 
        ON FLAN.CODTDO = FTDO.CODTDO 
        AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SPLETIVO SPLETIVO (NOLOCK) 
        ON SMATRICPL.IDPERLET = SPLETIVO.IDPERLET 
        AND SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
    INNER JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.SHABILITACAOALUNOCOMPL SHABILITACAOALUNOCOMPL (NOLOCK) 
        ON SHABILITACAOALUNOCOMPL.RA = SALUNO.RA 
        AND SHABILITACAOALUNOCOMPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
    LEFT JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.STIPOMATRICULA STIPOMATRICULA (NOLOCK) 
        ON STIPOMATRICULA.CODTIPOMAT = SMATRICPL.CODTIPOMAT
    LEFT JOIN DTOTVS02.CKGWZO_170332_RM_PD.DBO.FLANBAIXA FLANBAIXA (NOLOCK) 
        ON FLANBAIXA.IDLAN = FLAN.IDLAN 
        AND FLANBAIXA.CODCOLIGADA = FLAN.CODCOLIGADA
    WHERE 
        SPARCELA.TIPOPARCELA IN ('P', 'E')
        AND SPARCELA.DTVENCIMENTO >= @DT_INICIAL
        AND SPARCELA.DTVENCIMENTO <= @DT_FIM
        AND SPLETIVO.CODPERLET LIKE '%2026%'
        AND FLAN.CODTDO IN ('0007','0010','0019','0020','0031','0041','0044','0050','0051','0507','0511','0512','0531','0541','0544','0607','0631','0641','0644','1000','1001','1002')
        AND FLAN.CODCFO NOT IN ('F00002', 'A39283')
        AND FLAN.STATUSLAN IN (0, 4) -- Lógica puxada para raiz (0 = Em Aberto, 4 = Baixado Parcialmente)
        AND FTDO.DESCRICAO LIKE '%mensalidade%'
        AND (SHABILITACAOALUNOCOMPL.FOLHAPAG = 'F' OR SHABILITACAOALUNOCOMPL.FOLHAPAG IS NULL) -- Consolidação do bloco lógico final
        AND (FLANBAIXA.DATACANCELBAIXA IS NULL OR FLANBAIXA.IDLAN IS NULL)
        AND NOT EXISTS (
            SELECT 1 
            FROM CTE_RAs_Ignorados EX 
            WHERE EX.RA = SALUNO.RA COLLATE DATABASE_DEFAULT -- Tratamento preemptivo contra conflitos de collation Server-to-Server
        )
    ORDER BY 1, 4;
    """,conn)

    conn.close()

    atualizacao = hoje.strftime('%Y-%m')

    df_lemb_medicina = df_lembrete_boletos.loc[
    df_lembrete_boletos.CURSO == "Medicina" 
    ][['NOME','EMAIL']].drop_duplicates(subset=['EMAIL'])

    sp_crefisa.salvar_dataframe(df_lemb_medicina, '/02 - Marketing/13 - Lembrete de Boletos', f'Lembrete de boletos - Medicina - Att {atualizacao}.xlsx')
    sp_fam.salvar_dataframe(df_lemb_medicina, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/13 - Lembrete de Boletos', f'Lembrete de boletos - Medicina - Att {atualizacao}.xlsx')

    prefixos = ("E", "S", "SP", "P")
    df_lemb_ead_semi = df_lembrete_boletos.loc[
        df_lembrete_boletos['CODPERLET'].str.startswith(prefixos, na=False)
    ][['NOME','EMAIL']].drop_duplicates(subset=['EMAIL'])

    sp_crefisa.salvar_dataframe(df_lemb_ead_semi, '/02 - Marketing/13 - Lembrete de Boletos', f'Lembrete de boletos - EaD e Semiprencial - Att {atualizacao}.xlsx')
    sp_fam.salvar_dataframe(df_lemb_ead_semi, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/13 - Lembrete de Boletos', f'Lembrete de boletos - EaD e Semiprencial - Att {atualizacao}.xlsx')

    df_lemb_presencial = df_lembrete_boletos.loc[
        (df_lembrete_boletos['CURSO'] != "Medicina") & 
        ~(df_lembrete_boletos['CODPERLET'].str.startswith(prefixos, na=False))
    ][['NOME','EMAIL']].drop_duplicates(subset=['EMAIL'])

    sp_crefisa.salvar_dataframe(df_lemb_presencial, '/02 - Marketing/13 - Lembrete de Boletos', f'Lembrete de boletos - Presencial - Att {atualizacao}.xlsx')
    sp_fam.salvar_dataframe(df_lemb_presencial, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/13 - Lembrete de Boletos', f'Lembrete de boletos - Presencial - Att {atualizacao}.xlsx')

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