#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[1]:


import pandas as pd
import sys

from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings
from datetime import datetime, timedelta

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'F0701'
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


# # Configurações globais

# In[2]:


pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


# ## Validador de diretório

# In[3]:


diretorioRaiz = '//f-fam2-fsprd01/Departamentos/Informações Gerenciais'
diretorioLocalPC = 'Z:/Informações Gerenciais'
diretorio = None

# Valida se tem acesso ao diretório e define qual será utilizado
if os.path.exists(diretorioRaiz):
    diretorio = diretorioRaiz
elif os.path.exists(diretorioLocalPC):
    diretorio = diretorioLocalPC
# Caso nenhum dos caminhos anteriores for encontrado.
else:
    print("Nenhum dos diretórios pode ser acessado. Verifique a conexão de rede ou o mapeamento da unidade Z:")
    print(f" - {diretorioRaiz}")
    print(f" - {diretorioLocalPC}")
    sys.exit(1)


# ## Import de Classes

# In[4]:

from _utils.processadores import ClassificadoresAcademicos, ProcessadoresAcademico, DiagnosticoDataframe
from _utils.sharepoint_connector import ConectorSharePoint
from _utils.utilidades import Utilidades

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
sp_crefisa = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_CREFISA'),
    client_secret=os.getenv('CLIENT_SECRET_CREFISA'),
    tenant_id=os.getenv('TENANT_ID_CREFISA'),
    host=os.getenv('SHAREPOINT_HOST_CREFISA'),
    site_path=os.getenv('SITE_PATH_CREFISA')
)


# # Pré-processamento dos dados

# ## Configuração de conexões

# In[5]:

server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE')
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
            conn.timeout = 600
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")


    # ## Query para import

    query_enturmacao = f"""
    SELECT * FROM OPENQUERY ([{database}],'
    SELECT 
        M.RA,
        PP.NOME [ALUNO],
        CASE 
            WHEN P.IDPERLET IN (475, 476, 477, 478, 479, 480, 481) THEN ''2024/1''
            WHEN P.IDPERLET IN (483, 484, 485, 486, 487, 488, 489) THEN ''2024/2''
            WHEN P.IDPERLET IN (490, 491, 492, 493, 494, 495, 496) THEN ''2025/1''
            WHEN P.IDPERLET IN (502, 503, 504, 505) THEN ''2025/2''
            WHEN P.IDPERLET IN (526, 525, 524, 523, 521, 517, 516, 515, 514) THEN ''2026/1''
            WHEN P.IDPERLET IN (527, 552, 553, 554, 555, 556) THEN ''2026/2''
            ELSE '''' END AS W_PERIODO_LETIVO,
        CASE 
            WHEN P.IDPERLET IN (223,225,252,253,347,350,370,411,428,429,434,436,437,438,439,440,446,448,449,459,460,471,472,475,476,484,485,490,491,502,503,514,517,527,552,573,581) THEN ''Presencial''
            WHEN P.IDPERLET IN (229,254,280,348,349,354,355,376,416,417,430,431,441,442,452,461,462,464,470,477,478,483,487,492,493,504,505,515,516,556,557) THEN ''EaD''
            WHEN P.IDPERLET IN (521,523,553,554,555,565,589,597) THEN ''Semi-Presencial''
            WHEN P.IDPERLET IN (351,418,432,443,444,445,463,465,473,474,479,480,481,486,488,489,494,495,496,524,525,526) THEN ''Pós-Graduação''
            ELSE NULL 
        END AS W_MODALIDADE,
        G.CODGRADE, G.DESCRICAO AS MATRIZ, C.CODCURSO, C.NOME AS CURSO, H.NOME AS DESCRICAO,
        HF.CODCCUSTO,
        CC.NOME CENTRO_CUSTO,
        M.PERIODO AS SEMESTRE, UPPER(T.NOME) AS TURNO,
        CASE WHEN M.CODFILIAL=1 THEN ''PAULISTA'' WHEN M.CODFILIAL=51 THEN ''MOOCA'' ELSE '''' END AS W_UNIDADE,
        sti.DESCRICAO AS FORMA_INGRESSO,
        G.DESCRICAO MATRIZ_CURRICULAR,
        TD.CODTURMA, PR.NOME AS NOME_PROFESSOR, PR.CHAPA AS CHAPA_PROFESSOR, PR.TIPOPROF, PR.INSTRUCAO, S.DESCRICAO AS STATUS,
        stm.DESCRICAO AS TIPO_MATRICULA, D.CODDISC, D.NOME AS DISCIPLINA,
        CASE WHEN ISNULL(ST2.NOME, STT.NOME) = ''EAD'' THEN ''EaD'' ELSE ''Presencial'' END AS W_MODALIDADE_DISCIPLINA,
        CONVERT(VARCHAR, TD.IDTURMADISC) AS CODTURMADISC,
        ISNULL(CONVERT(VARCHAR, TG.IDTURMADISC), CONVERT(VARCHAR, TD.IDTURMADISC)) AS CODTURMAJUNCAO,
        CASE WHEN SH.DIA IS NULL AND ISNULL(TG.IDTURMADISC, TD.IDTURMADISC) IS NOT NULL AND ISNULL(ST2.NOME, STT.NOME) = ''EAD'' THEN ''EAD'' ELSE SH.DIA END AS DIA_SEMANA,
        SH.CODPREDIO AS PREDIO, SH.CODBLOCO AS BLOCO_ANDAR, SH.CODSALA AS SALA
    FROM SMATRICPL M (NOLOCK)
    JOIN SPLETIVO P (NOLOCK) ON M.CODCOLIGADA=P.CODCOLIGADA AND M.IDPERLET=P.IDPERLET
    JOIN SHABILITACAOALUNO HA ON M.CODCOLIGADA=HA.CODCOLIGADA AND M.IDHABILITACAOFILIAL=HA.IDHABILITACAOFILIAL AND M.RA=HA.RA
    JOIN SALUNO A (NOLOCK) ON A.CODCOLIGADA=M.CODCOLIGADA AND A.RA=M.RA
    JOIN PPESSOA PP (NOLOCK) ON A.CODPESSOA=PP.CODIGO
    JOIN SHABILITACAOFILIAL HF ON HA.CODCOLIGADA=HF.CODCOLIGADA AND HA.IDHABILITACAOFILIAL=HF.IDHABILITACAOFILIAL
    JOIN SSTATUS S (NOLOCK) ON M.CODCOLIGADA=S.CODCOLIGADA AND M.CODSTATUS=S.CODSTATUS
    JOIN STIPOMATRICULA stm (NOLOCK) ON stm.CODTIPOMAT=M.CODTIPOMAT
    LEFT JOIN STIPOINGRESSO sti (NOLOCK) ON sti.CODTIPOINGRESSO = HA.CODTIPOINGRESSO
    LEFT JOIN SMATRICULA SM (NOLOCK) ON SM.CODCOLIGADA=M.CODCOLIGADA AND SM.RA=M.RA AND SM.IDPERLET=M.IDPERLET AND SM.IDHABILITACAOFILIAL=M.IDHABILITACAOFILIAL
    LEFT JOIN STURMADISC TD (NOLOCK) ON TD.CODCOLIGADA=SM.CODCOLIGADA AND TD.IDTURMADISC=SM.IDTURMADISC
    LEFT JOIN STURMADISCGERENCIADA TG (NOLOCK) ON TG.IDTURMADISCGERENCIADA=TD.IDTURMADISC
    JOIN SCURSO C (NOLOCK) ON HF.CODCOLIGADA=C.CODCOLIGADA AND HF.CODCURSO=C.CODCURSO
    JOIN SHABILITACAO H (NOLOCK) ON C.CODCOLIGADA=H.CODCOLIGADA AND C.CODCURSO=H.CODCURSO AND HF.CODHABILITACAO=H.CODHABILITACAO
    INNER JOIN GCCUSTO CC (NOLOCK) ON CC.CODCOLIGADA = HF.CODCOLIGADA AND CC.CODCCUSTO = HF.CODCCUSTO
    JOIN SGRADE G (NOLOCK) ON G.CODCOLIGADA=HF.CODCOLIGADA AND G.CODCURSO=HF.CODCURSO AND G.CODHABILITACAO=HF.CODHABILITACAO AND G.CODGRADE=HF.CODGRADE
    LEFT JOIN STURNO T (NOLOCK) ON HF.CODCOLIGADA=T.CODCOLIGADA AND HF.CODTURNO=T.CODTURNO
    LEFT JOIN STURNO STT (NOLOCK) ON TD.CODCOLIGADA=STT.CODCOLIGADA AND TD.CODTURNO=STT.CODTURNO
    LEFT JOIN SDISCIPLINA D (NOLOCK) ON TD.CODCOLIGADA=D.CODCOLIGADA AND TD.CODDISC=D.CODDISC
    LEFT JOIN STURMADISC TD2 (NOLOCK) ON TG.IDTURMADISC=TD2.IDTURMADISC
    LEFT JOIN STURNO ST2 (NOLOCK) ON ST2.CODCOLIGADA=TD2.CODCOLIGADA AND ST2.CODTURNO=TD2.CODTURNO
    LEFT JOIN (
        SELECT ST.CODCOLIGADA, ST.IDPROFESSORTURMA, ST.IDTURMADISC, P.NOME, SP.CHAPA, INST.DESCRICAO INSTRUCAO, ST.TIPOPROF,
            ROW_NUMBER() OVER (
                PARTITION BY ST.IDTURMADISC 
                ORDER BY 
                    CASE ST.TIPOPROF 
                        WHEN ''T'' THEN 1 
                        WHEN ''C'' THEN 2
                        WHEN ''U'' THEN 3
                        WHEN ''D'' THEN 4
                        ELSE 5
                    END ASC, 
                    ST.IDPROFESSORTURMA DESC
            ) AS RN
        FROM SPROFESSORTURMA ST (NOLOCK)
        LEFT JOIN SPROFESSOR SP (NOLOCK) ON ST.CODCOLIGADA=SP.CODCOLIGADA AND ST.CODPROF=SP.CODPROF
        LEFT JOIN PPESSOA P (NOLOCK) ON SP.CODPESSOA=P.CODIGO 
        LEFT JOIN PCODINSTRUCAO INST (NOLOCK) ON P.GRAUINSTRUCAO = INST.CODCLIENTE
        WHERE ST.TIPOPROF IN (
            ''T''
            --,''C'',''U'',''D''
        )
    ) AS PR ON TD.CODCOLIGADA=PR.CODCOLIGADA AND PR.IDTURMADISC=ISNULL(TG.IDTURMADISC, TD.IDTURMADISC) AND PR.RN = 1
    LEFT JOIN (
        SELECT HT.CODCOLIGADA, HT.IDTURMADISC, HT.CODPREDIO, HT.CODBLOCO, HT.CODSALA,
        CASE WHEN H.DIASEMANA=2 THEN ''SEGUNDA'' WHEN H.DIASEMANA=3 THEN ''TERÇA'' WHEN H.DIASEMANA=4 THEN ''QUARTA'' WHEN H.DIASEMANA=5 THEN ''QUINTA'' WHEN H.DIASEMANA=6 THEN ''SEXTA'' WHEN H.DIASEMANA=7 THEN ''SABADO'' WHEN H.DIASEMANA=1 THEN ''DOMINGO'' ELSE ''EAD'' END AS DIA,
        ROW_NUMBER() OVER (PARTITION BY HT.IDTURMADISC ORDER BY H.DIASEMANA) AS RN
        FROM SHORARIOTURMA HT (NOLOCK) LEFT JOIN SHORARIO H (NOLOCK) ON H.CODCOLIGADA=HT.CODCOLIGADA AND H.CODHOR=HT.CODHOR
    ) AS SH ON SH.CODCOLIGADA=TD.CODCOLIGADA AND SH.IDTURMADISC=ISNULL(TG.IDTURMADISC, TD.IDTURMADISC) AND SH.RN=1
    WHERE P.IDPERLET IN (
        527, 552, 553, 554, 555, 556 -- 2026/2''
        ) AND M.CODCOLIGADA=1 AND TD.IDTURMADISC IS NOT NULL
    ORDER BY 2, 1, 19
    ')
    """


    # In[8]:


    query_salas = f"""
    SELECT * FROM OPENQUERY ([{database}],'
    SELECT DISTINCT
        SSALA.CODFILIAL,
        SSALA.CODPREDIO,
        CASE
            WHEN CAST(ISNULL(SSALA.CODBLOCO, ''0'') AS VARCHAR(10)) = ''0'' THEN ''T''
            ELSE CAST(ISNULL(SSALA.CODBLOCO, ''0'') AS VARCHAR(10))
        END AS [ANDAR],
        SSALA.CODSALA AS [COD_SALA],
        STIPOSALA.NOME AS [NOME_SALA],
        CASE
            WHEN SSALA.CODFILIAL = 1 THEN ''PAULISTA''
            WHEN SSALA.CODFILIAL = 51 THEN ''MOOCA''
            ELSE ''''
        END AS [UNIDADE],
        CASE
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''1'' THEN ''PAULISTA 1508''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''2'' THEN ''PAULISTA 973''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''3'' THEN ''PAULISTA 1029''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) IN (''4'',''5'') THEN ''PAULISTA BELA CINTRA''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) IN (''A'',''6'') THEN ''MOOCA BLOCO A''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''B'' THEN ''MOOCA BLOCO B''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''C'' THEN ''MOOCA BLOCO C''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''D'' THEN ''MOOCA BLOCO D''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''E'' THEN ''MOOCA BLOCO E''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''F'' THEN ''MOOCA BLOCO F''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''G'' THEN ''MOOCA BLOCO G''
            WHEN CAST(SSALA.CODPREDIO AS VARCHAR(10)) = ''H'' THEN ''MOOCA BLOCO H''
            ELSE ''''
        END AS [NOME_PREDIO],
        ISNULL(SSALA.CAPACIDADEMAXIMA, 0) AS [CAPACIDADE]

    FROM SSALA (NOLOCK)
        INNER JOIN SBLOCO (NOLOCK)
            ON SBLOCO.CODCOLIGADA = SSALA.CODCOLIGADA
            AND SBLOCO.CODFILIAL = SSALA.CODFILIAL
            AND SBLOCO.CODPREDIO = SSALA.CODPREDIO
            AND SBLOCO.CODBLOCO = SSALA.CODBLOCO
        INNER JOIN GFILIAL (NOLOCK)
            ON GFILIAL.CODCOLIGADA = SSALA.CODCOLIGADA
            AND GFILIAL.CODFILIAL = SSALA.CODFILIAL
        INNER JOIN STIPOSALA (NOLOCK)
            ON STIPOSALA.CODCOLIGADA = SSALA.CODCOLIGADA
            AND STIPOSALA.CODTIPOSALA = SSALA.CODTIPOSALA
        INNER JOIN SPREDIO (NOLOCK)
            ON SPREDIO.CODCOLIGADA = SSALA.CODCOLIGADA
            AND SPREDIO.CODFILIAL = SSALA.CODFILIAL
            AND SPREDIO.CODPREDIO = SSALA.CODPREDIO

    WHERE
        SSALA.DESCRICAO IS NOT NULL 
        AND SBLOCO.DESCRICAO IS NOT NULL

    ORDER BY SSALA.CODFILIAL
    ')
    """


    # In[9]:


    query_turmas = f"""
    SELECT * FROM OPENQUERY ([{database}],'
    WITH BaseDados AS (
        SELECT 
            P.IDPERLET,
            P.CODPERLET,
            C.CODCURSO,
            C.NOME AS CURSO,
            T.NOME AS TURNO,
            CASE 
                WHEN P.IDPERLET IN (223,225,252,253,347,350,370,411,428,429,434,436,437,438,439,440,446,448,449,459,460,471,472,475,476,484,485,490,491,502,503,514,517,527,552) THEN ''Presencial''
                WHEN P.IDPERLET IN (229,254,280,348,349,354,355,376,416,417,430,431,441,442,452,461,462,464,470,477,483,492,505,515,556) THEN ''EaD''
                WHEN P.IDPERLET IN (478,487,493,504,516) THEN ''Semi-Digital''
                WHEN P.IDPERLET IN (521,523,553,554,555) THEN ''Semi-Presencial''
                WHEN P.IDPERLET IN (351,418,432,443,444,445,463,465,473,474,479,480,481,486,488,489,494,495,496,524,525,526) THEN ''Pós-Graduação''
                ELSE '''' 
            END AS W_MODALIDADE,
            CASE 
                WHEN M.CODFILIAL=1 THEN ''Paulista'' 
                WHEN M.CODFILIAL=51 THEN ''Mooca'' 
                ELSE '''' 
            END AS W_UNIDADE,
            TD.CODTURMA,
            D.CODDISC,
            D.NOME AS DISCIPLINA
        FROM SMATRICPL M (NOLOCK)
        JOIN SPLETIVO P (NOLOCK) ON M.CODCOLIGADA = P.CODCOLIGADA AND M.IDPERLET = P.IDPERLET
        JOIN SHABILITACAOALUNO HA ON M.CODCOLIGADA = HA.CODCOLIGADA AND M.IDHABILITACAOFILIAL = HA.IDHABILITACAOFILIAL AND M.RA = HA.RA
        JOIN SHABILITACAOFILIAL HF ON HA.CODCOLIGADA = HF.CODCOLIGADA AND HA.IDHABILITACAOFILIAL = HF.IDHABILITACAOFILIAL
        LEFT JOIN SMATRICULA SM (NOLOCK) ON SM.CODCOLIGADA = M.CODCOLIGADA AND SM.RA = M.RA AND SM.IDPERLET = M.IDPERLET AND SM.IDHABILITACAOFILIAL = M.IDHABILITACAOFILIAL
        LEFT JOIN STURMADISC TD (NOLOCK) ON TD.CODCOLIGADA = SM.CODCOLIGADA AND TD.IDTURMADISC = SM.IDTURMADISC
        JOIN SCURSO C (NOLOCK) ON HF.CODCOLIGADA = C.CODCOLIGADA AND HF.CODCURSO = C.CODCURSO
        LEFT JOIN STURNO T (NOLOCK) ON HF.CODCOLIGADA = T.CODCOLIGADA AND HF.CODTURNO = T.CODTURNO
        LEFT JOIN SDISCIPLINA D (NOLOCK) ON TD.CODCOLIGADA = D.CODCOLIGADA AND TD.CODDISC = D.CODDISC
        WHERE P.IDPERLET IN (
            --475, 476, 477, 478, 479, 480, 481, -- 2024/1
            --483, 484, 485, 486, 487, 488, 489, -- 2024/2
            --490, 491, 492, 493, 494, 495, 496, -- 2025/1
            --502, 503, 504, 505, -- 2025/2
            --526, 525, 524, 523, 521, 517, 516, 515, 514, -- 2026/1
            527, 552, 553, 554, 555, 556 -- 2026/2''
        ) 
        AND M.CODCOLIGADA = 1 
        AND TD.IDTURMADISC IS NOT NULL
    )
    SELECT 
        IDPERLET,
        W_UNIDADE,
        TURNO,
        W_MODALIDADE,
        CODPERLET,
        CODTURMA,
        CODDISC,
        DISCIPLINA
    FROM BaseDados
    GROUP BY 
        IDPERLET,
        W_UNIDADE,
        TURNO,
        W_MODALIDADE,
        CODPERLET,
        CODTURMA,
        CODDISC,
        DISCIPLINA
    ORDER BY 
        IDPERLET, CODTURMA
    ')
    """


    # ## Importe de dados via SQL server

    # In[10]:


    # Execute a consulta e armazene o resultado em um DataFrame
    df_enturmacao = pd.read_sql(query_enturmacao, conn)


    # In[11]:


    df_salas = pd.read_sql(query_salas, conn)


    # In[12]:


    df_turmas = pd.read_sql(query_turmas, conn)


    # In[13]:


    # Feche a conexão
    conn.close()


    # ## Importe de dados via Diretório

    # In[14]:


    # Import alternativo da base de dados de enturmacao
    exec_temp_matricula = """
    filepath = Path(f'{diretorio}/02-Restrito/Prd/import/')
    nome_arquivo = 'df_enturmacao.csv'
    df_enturmacao = pd.read_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='UTF-8',
                            decimal=',', low_memory=False)
    """
    #exec(exec_temp_matricula)


    # In[15]:


    # importa a base de dados de refernecia sobre os cursos
    filepath = Path(f'{diretorio}/02-Restrito/Prd/import/')
    nome_arquivo = 'tb_cursos.xlsx'
    df_cursos = pd.read_excel(f'{filepath}/{nome_arquivo}', sheet_name='cursos')
    df_cursos.drop(columns=['CURSO','W_MODALIDADE'], inplace=True)


    # # Dicionários e declaração de variáveis

    # In[16]:


    # Normalização de nomenclatura dos turnos
    dict_norm_turno = {
        'VESPERTINO I':'VESPERTINO',
        'EAD_SEMI':'EAD'
    }

    # Normalização de nomemclaturas do tipo de matricula
    dict_norm_tipoMatricula = {
        'Rematricula':'Rematrícula',
        'Matricula':'Matrícula',
        'Entrada 2':'Matrícula',
        'Retoma de Vínculo':'Retomada de Vínculo',
        'Em trancamento - 6 meses':'Trancamento'
    }

    # Variavel usada para localizar se algum STATUS da função não foi classficado conforme determinado na função
    verificador_error = 'Não encontrado'


    # # Funções globais

    # In[17]:


    def classificar_disciplina(row: dict) -> str:
        """
        Classifica uma disciplina com base no seu nome, categorizando-a como "PI" (Projeto Interdisciplinar),
        "Estágio", "TCC", "DP/ADAP", "Core Curriculum", "Cursos Livres" ou "Regular".

        Args:
            row (dict): Um dicionário (representando uma linha de dados) que deve conter 
                        a chave 'DISCIPLINA' com o nome da disciplina.

        Returns:
            str: A string contendo a classificação da disciplina.
        """
        # Obtém o valor da chave 'DISCIPLINA'. Se a chave não existir, retorna uma string vazia para evitar erros.
        disciplina = row.get('DISCIPLINA', '')

        # --- Início da Estrutura Condicional para Classificação ---

        # Verifica se o nome da disciplina indica ser um Projeto Interdisciplinar.
        if 'Projeto Interdisciplinar' in disciplina:
            return 'PI'  # Retorna a classificação 'PI'.

        # Verifica se o nome indica ser uma disciplina de Estágio ou Práticas Jurídicas.
        elif 'Estágio' in disciplina or 'Práticas Jurídicas' in disciplina:
            return 'Estágio'  # Retorna a classificação 'Estágio'.

        # Verifica se o nome indica ser um Trabalho de Conclusão de Curso ou Projeto Final.
        elif 'Trabalho de Conclusão' in disciplina or 'Projeto Final' in disciplina:
            return 'TCC'  # Retorna a classificação 'TCC'.

        # Verifica se o nome indica ser uma Dependência ou Adaptação.
        elif 'DP/ADAP' in disciplina:
            return 'DP/ADAP'  # Retorna a classificação 'DP/ADAP'.

        # Verifica se o nome indica ser uma disciplina do Core Curriculum.
        elif 'Core Curriculum' in disciplina or 'Libras' in disciplina:
            return 'Core Curriculum'  # Retorna a classificação 'Core Curriculum'.

        # Verifica se é um curso de capacitação ou curso livre.
        elif 'Capacita FAM' in disciplina or 'Curso Livre' in disciplina or 'Start FAM' in disciplina:
            return 'Cursos Livres' # Retorna a classificação 'Cursos Livres'.

        # Se nenhuma das condições anteriores for atendida, a disciplina é classificada como 'Regular'.
        else:
            return 'Regular'  # Retorna a classificação padrão 'Regular'.


    # In[18]:


    depara_cursos_EadSemi = {
        'ADM': {'SP1', 'E02'},
        'BIOM': {'SP2'},
        'CDADOS': {'SP3'},
        'CCONT': {'SP4', 'E06'},
        'DES': {'SP5'},
        'EDF': {'SP6', 'E47'},
        'ENGCIV': {'SP7','SM09'},
        'ENGBIO': {'SM08'},
        'ENGPRO': {'SP8'},
        'ENGSOF': {'SP9'},
        'ENGQUI': {'SP10'},
        'FISIO': {'SP11'},
        'GAST': {'SP12', 'E43'},
        'IAM': {'SP13'},
        'NUT': {'SP14'},
        'PED': {'SP15', 'E01'},
        'PAV': {'SP16'},
        'RINT': {'SP17'},
        'TEO': {'SP18'},
        'GRH': {'E03'},
        'GFIN': {'E04'},
        'LOG': {'E05'},
        'CECON': {'E07'},
        'CCOMP': {'E08'},
        'CINST': {'E24'},
        'MAT': {'E16'},
        'RP': {'E17'},
        'SIS': {'E18'},
        'ADS': {'E20'},
        'BD': {'E22'},
        'COMEX': {'E23'},
        'GAMB': {'E26'},
        'GCOM': {'E27'},
        'GQUAL': {'E28'},
        'GTI': {'E30'},
        'GHOS': {'E33'},
        'JDIG': {'E35'},
        'MKT': {'E36'},
        'PGER': {'E37'},
        'SINT': {'E38'},
        'LTS': {'E39'},
        'HIST': {'E40'},
        'EMPR': {'E41', 'E60'},
        'NIMOB': {'E42', 'E61'},
        'SEC': {'E45'},
        'SEGINF': {'E44'},
        'COMP': {'E46'},
        'PEDLIC': {'E48'},
        'EDF_BACH': {'E49_B'},
        'EDF_LIC': {'E49_L'},
        'EDF_B': {'E49_B'},
        'EDF_L': {'E49_L'},
        'DPROD': {'E50'},
        'DGRADIG': {'E51'},
        'MKTDIGDS': {'E52'},
        'SEGPUB': {'E53'},
        'SERVPEN': {'E54'},
        'PP': {'SM12'},
        'JOR': {'SM13'}
    }

    lista_cursos_EadSemi = list(depara_cursos_EadSemi.keys())

    depara_cursos_excessao = {
        'EDFBACH': {'EDF_B'},
        'EDFLIC': {'EDF_L'},
        'QUIBACH': {'QUI_B'},
        'QUILIC': {'QUI_L'},
        'CBIOBACH': {'CBIO_B'},
        'CBIOLIC': {'CBIO_L'}
    }

    lista_cursos_excessao = list(depara_cursos_excessao.keys())

    def ajustar_turma(row):
        div_codturma = str(row['CODTURMA']).split('.')
        codcurso_turma = div_codturma[0] 
        codcurso_atual = str(row['CODCURSO']) 

        modalidade = str(row['W_MODALIDADE']).strip().upper()
        letra_mod = modalidade[0] if modalidade else ''

        if letra_mod in ['E','S']:
            codigos_set = depara_cursos_EadSemi.get(codcurso_turma, set())

            if codigos_set:
                if len(codigos_set) > 1:
                    codigo_escolhido = next((cod for cod in codigos_set if cod.startswith(letra_mod)), None)

                    if not codigo_escolhido:
                        codigo_escolhido = list(codigos_set)[0]

                    codigos_validos = codigo_escolhido
                else:
                    codigos_validos = list(codigos_set)[0]

                div_codturma[0] = codigos_validos
                return ".".join(div_codturma)

        elif codcurso_turma in lista_cursos_excessao:
            codigos_set = depara_cursos_excessao.get(codcurso_turma, set())
            if codigos_set:
                codigos_validos = list(codigos_set)[0]
                div_codturma[0] = codigos_validos
                return ".".join(div_codturma)

        return row['CODTURMA']

    def alinhar_turma(row):
        div_codturma = str(row['CODTURMA']).split('.')
        curso_turma = div_codturma[0]

        codcurso_atual = str(row['CODCURSO']) 
        semestre_atual = str(row['SEMESTRE'])
        turno_atual = str(row['TURNO'])
        campus_atual = str(row['W_UNIDADE'][:1])
        modalidade = str(row['W_MODALIDADE']).strip().upper()
        letra_mod = modalidade[0] if modalidade else ''

        if len(div_codturma) == 4:
            semestre_turma = str(div_codturma[1])
            campus_turma = div_codturma[2][:1]
            turno_turma = div_codturma[3]

            if curso_turma == codcurso_atual and semestre_turma == semestre_atual and campus_turma == campus_atual and turno_turma == turno_atual:
                return row['CODTURMA']
            else:
                if campus_atual == 'M':
                    campus_abreviado = 'MCA'
                else:
                    campus_abreviado = 'PTA'
                if turno_atual[:1] in ['M','N']:
                    turno_abreviado = turno_atual[:1]
                else:
                    turno_abreviado = 'INT'
                    codcurso_atual = 'MED'
                    lista_varCodturma = [codcurso_atual, semestre_atual, turno_abreviado]
                    codturma_reconstruido = '.'.join(lista_varCodturma)
                    return codturma_reconstruido

                lista_varCodturma = [codcurso_atual, semestre_atual, campus_abreviado, turno_abreviado]
                codturma_reconstruido = '.'.join(lista_varCodturma)
                return codturma_reconstruido


    # In[19]:


    def tratar_turma(turma):
        for t in targets:
            if turma.startswith(t):
                return ".".join(turma.split('.')[:3])
        return turma


    # In[20]:


    def definir_codcurso(row):
        try:
            cod_base = str(row['CODTURMA']).split('.')[0]

            modalidade = str(row['W_MODALIDADE']).strip().upper()
            letra_mod = modalidade[0] if modalidade else ''

            if letra_mod in ('E', 'S'):
                codigos_validos = depara_cursos_EadSemi.get(cod_base)

                if codigos_validos:
                    if len(codigos_validos) == 1:
                        return list(codigos_validos)[0]

                    for cod in codigos_validos:
                        if cod.startswith(letra_mod):
                            return cod

            return cod_base

        except Exception:
            return None


    # # Processamento dos dados

    # Dados de enturmação

    # In[21]:


    ## TRATAMENTO INICIAL
    # filtro dos dados para tratamento
    df_enturmacao_t = df_enturmacao.copy()


    # In[22]:


    ## TRANSFORMAÇÃO DE DADOS
    # substituição de valores nulos por 0
    df_enturmacao_t.fillna({'SEMESTRE':0}, inplace=True)
    # padroniza os dados da coluna TURNO
    df_enturmacao_t['TURNO'] = df_enturmacao_t.TURNO.str.upper()
    # normalização do turno
    df_enturmacao_t['TURNO'] = df_enturmacao_t.TURNO.replace(dict_norm_turno)
    # normalização do tipo de matricula
    df_enturmacao_t['TIPO_MATRICULA'] = df_enturmacao_t.TIPO_MATRICULA.replace(dict_norm_tipoMatricula)


    # In[23]:


    # Cria uma chave única 'IDSALA' no DataFrame de enturmação concatenando informações de localização.
    df_enturmacao_t['IDSALA'] = df_enturmacao_t.PREDIO + df_enturmacao_t.BLOCO_ANDAR + df_enturmacao_t.SALA
    # Cria uma cópia do DataFrame de salas para evitar alterações no original.
    df_salas_t = df_salas.copy()
    # Cria uma chave única 'IDSALA' correspondente no DataFrame de salas para o merge.
    df_salas_t['IDSALA'] = df_salas_t.CODPREDIO + df_salas_t.ANDAR + df_salas_t.COD_SALA
    # Seleciona apenas as colunas necessárias do DataFrame de salas, incluindo a nova chave.
    df_salas_t = df_salas_t[['IDSALA', 'COD_SALA', 'NOME_SALA', 'NOME_PREDIO', 'ANDAR']]
    # Realiza um left merge para enriquecer o DataFrame de enturmação com os detalhes das salas.
    df_enturmacao_t = df_enturmacao_t.merge(df_salas_t, on='IDSALA', how='left')


    # In[24]:


    ## JUNÇÕES DE DATAFRAMES
    # mescla com a df_centro_custo com base no CURSO para categorizar por EIXO
    df_enturmacao_t = df_enturmacao_t.merge(df_cursos, on='CODCURSO', how='left')


    # In[25]:


    ## INCLUSÃO DE COLUNAS E EXECUSÃO DE FUNÇÕES
    # cria a coluna ID DO ALUNO
    df_enturmacao_t['ID_ALUNO'] = df_enturmacao_t.RA+df_enturmacao_t.CODCURSO
    # cria a coluna CATEGORIA DE STATUS e aplica a categoria de acordo com a função categoria_matriculas
    df_enturmacao_t['W_CATEGORIA_STATUS'] = classif.classificar_status_matricula(df_enturmacao_t)
    # cria a coluna TIPO DE ALUNO e aplica a categoria de acordo com a função tipo_aluno
    df_enturmacao_t['W_TIPO_ALUNO'] = classif.classificar_tipo_aluno(df_enturmacao_t)
    # cria a coluna TIPO DE ENTRADA e aplica a categoria de acordo com a função tipo_entrada
    df_enturmacao_t['W_TIPO_ENTRADA'] = classif.classificar_tipo_ingresso(df_enturmacao_t)


    # In[26]:


    # Aplica uma função 'classificar_disciplina' para categorizar o tipo da disciplina.
    df_enturmacao_t['W_TIPO_DISCIPLINA'] = df_enturmacao_t.apply(classificar_disciplina, axis=1)


    # In[27]:


    # Normaliza a coluna 'CODCURSO' aplicando a função 'normalizar_codcurso' em cada linha (axis=1) do DataFrame.
    df_enturmacao_t['CODCURSO'] = process.normalizar_codigos_curso(df_enturmacao_t)


    # In[28]:


    # Cria a coluna 'SKU' aplicando a função 'gerar_sku' em cada linha (axis=1) do DataFrame.
    df_enturmacao_t['SKU'] = process.gerar_sku(df_enturmacao_t)


    # In[29]:


    # ajuste da ordem das colunas
    df_enturmacao_t = df_enturmacao_t[[
        'ID_ALUNO', 'RA', 'ALUNO', 'W_PERIODO_LETIVO', 'W_UNIDADE', 'TURNO',
        'CODCURSO', 'CURSO', 'CODCCUSTO', 'CENTRO_CUSTO', 'W_MODALIDADE', 'W_EIXO', 'SEMESTRE', 'W_ULTIMO_SEMESTRE',
        'STATUS', 'TIPO_MATRICULA', 'FORMA_INGRESSO', 'W_CATEGORIA_STATUS', 'W_TIPO_ALUNO', 'W_TIPO_ENTRADA',
        'MATRIZ_CURRICULAR', 'CODDISC', 'DISCIPLINA', 'W_TIPO_DISCIPLINA', 'W_MODALIDADE_DISCIPLINA','CHAPA_PROFESSOR','INSTRUCAO',
        'CODTURMA','CODTURMADISC', 'CODTURMAJUNCAO', 
        'DIA_SEMANA', 'PREDIO', 'BLOCO_ANDAR', 'SALA', 'COD_SALA','NOME_SALA','NOME_PREDIO','ANDAR',
        'SKU', 'IDSALA'
    ]]


    # Dados de turmas

    # In[30]:


    df_turmas_t = df_turmas.copy()

    df_turmas_t['W_TIPO_DISCIPLINA'] = df_turmas_t.apply(classificar_disciplina, axis=1)


    # # Reports

    # <p>Relatório de enturmação simplificado</p>

    # In[31]:


    df_enturmacao_simplificada = df_enturmacao_t.copy()


    # In[32]:


    targets = ['MED.9', 'MED.10', 'MED.11', 'MED.12']

    df_enturmacao_simplificada = df_enturmacao_simplificada.loc[
        (df_enturmacao_simplificada.TIPO_MATRICULA != 'DP/ADAP')
    ]
    df_enturmacao_simplificada['CODTURMA'] = df_enturmacao_simplificada['CODTURMA'].apply(tratar_turma)

    df_enturmacao_simplificada['CODTURMA'] = df_enturmacao_simplificada.apply(ajustar_turma, axis=1)
    df_enturmacao_simplificada['CODTURMA'] = df_enturmacao_simplificada.apply(alinhar_turma, axis=1)

    df_enturmacao_simplificada = df_enturmacao_simplificada.dropna(subset=['CODTURMA'])

    df_enturmacao_simplificada = df_enturmacao_simplificada.loc[
        (~df_enturmacao_simplificada.CODTURMA.str.contains(r'MED\.\d\.INT\.G\d|DP\.ADAP|DP/ADAP|DPADAP|INGRESSO_FAM', na=False, regex=True))
    ]


    # <p>Relatório de turmas simplificado</p>

    # In[33]:


    df_turmas_simplificada = df_turmas_t.copy()


    # In[34]:


    df_turmas_simplificada = df_turmas_simplificada.loc[
        (df_turmas_simplificada.W_TIPO_DISCIPLINA.isin(['Regular', 'PI', 'TCC', 'Estágio']))
    ]


    # In[35]:


    df_turmas_simplificada['CODCURSO'] = df_turmas_simplificada.apply(definir_codcurso, axis=1)


    # In[36]:


    targets = ['MED.9', 'MED.10', 'MED.11', 'MED.12']

    df_turmas_simplificada['CODTURMA'] = df_turmas_simplificada['CODTURMA'].apply(tratar_turma)


    # In[37]:


    df_turmas_simplificada['CODTURMA'] = df_turmas_simplificada.apply(ajustar_turma, axis=1)


    # In[38]:


    df_turmas_simplificada['CODPERLET'] = df_turmas_simplificada.CODPERLET.str.strip('.IC.CPESM ')


    # In[39]:


    df_turmas_simplificada = df_turmas_simplificada.loc[
        (~df_turmas_simplificada.CODTURMA.str.contains(r'MED\.\d\.INT\.G\d|DP\.ADAP|DP/ADAP|DPADAP|INGRESSO_FAM', na=False, regex=True))
    ]


    # In[40]:


    df_turmas_simplificada = df_turmas_simplificada.dropna(subset=['CODTURMA'])


    # <p>Relatório de sinergia</p>

    # In[41]:


    def analisar_disciplinas_gerenciadas(df: pd.DataFrame) -> pd.DataFrame:
        """
        Analisa disciplinas com código 'GERENCIADA' para determinar se são específicas
        de um curso ou sinérgicas (compartilhadas por múltiplos cursos).

        Args:
            df (pd.DataFrame): DataFrame de entrada com as colunas 'SKU', 'COD_GERENCIAL',
                            'CODCURSO' e outras (originalmente 'ID', 'CURSO', 'DISCIPLINA' e 'GERENCIADA' na descrição,
                            mas usando 'SKU', 'CODCURSO', 'COD_GERENCIAL' conforme o corpo da função).

        Returns:
            pd.DataFrame: Um DataFrame com o código do curso ('SKU') e a contagem de
                        disciplinas específicas e sinérgicas.
        """
        # Define as colunas obrigatórias para a lógica da função.
        colunas_necessarias = ['SKU', 'CODTURMAJUNCAO', 'CODCURSO']
        # Verifica se todas as colunas necessárias existem no DataFrame.
        if not all(col in df.columns for col in colunas_necessarias):
            # Lança um erro se colunas essenciais estiverem faltando.
            raise ValueError(
                f"O DataFrame deve conter as colunas: {', '.join(colunas_necessarias)}"
            )

        # Cria uma cópia do DataFrame para trabalhar, evitando alterações no original.
        df_gerenciadas = df.copy()

        # Agrupa por código da disciplina gerenciada e conta quantos cursos diferentes ('CODCURSO') a possuem.
        contagem_disciplinas = df_gerenciadas.groupby('CODTURMAJUNCAO')['CODCURSO'].nunique()
        # Identifica as disciplinas sinérgicas: aquelas compartilhadas por mais de um curso (> 1).
        disciplinas_sinergicas_nomes = contagem_disciplinas[contagem_disciplinas > 1].index

        # Cria uma nova coluna para classificar cada ocorrência de disciplina gerenciada.
        # A classificação é 'SINERGICA' se o código estiver na lista de sinérgicas, 'ESPECIFICA' caso contrário.
        df_gerenciadas['TIPO_DISCIPLINA'] = df_gerenciadas['CODTURMAJUNCAO'].apply(
            lambda x: 'SINERGICA' if x in disciplinas_sinergicas_nomes else 'ESPECIFICA'
        )

        # Agrupa o DataFrame pelos códigos do curso ('SKU') e pelo tipo de disciplina ('TIPO_DISCIPLINA').
        # Conta o número de disciplinas únicas ('COD_GERENCIAL') em cada grupo.
        # `unstack(fill_value=0)`: Pivota a coluna 'TIPO_DISCIPLINA' para ter 'ESPECIFICA' e 'SINERGICA' como colunas,
        #                         preenchendo NaNs com 0 para cursos que não têm um dos tipos.
        contagem_por_curso_tipo = df_gerenciadas.groupby(['SKU','W_EIXO','CURSO','W_MODALIDADE','W_UNIDADE','TURNO', 'TIPO_DISCIPLINA'])['CODTURMAJUNCAO'].nunique().unstack(fill_value=0)

        # Prepara o DataFrame final com a lista única de cursos ('SKU').
        resultados = df_gerenciadas[['SKU','W_EIXO','CURSO','W_MODALIDADE','W_UNIDADE','TURNO']].drop_duplicates().reset_index(drop=True)
        # Inicializa as colunas de contagem de turmas (disciplinas) com zero.
        resultados['TURMAS_ESPECIFICAS'] = 0
        resultados['TURMAS_SINERGICAS'] = 0

        # Bloco para adicionar e atualizar a contagem de disciplinas ESPECIFICAS.
        if 'ESPECIFICA' in contagem_por_curso_tipo.columns:
            # Mescla os resultados com a contagem de disciplinas específicas.
            resultados = resultados.merge(
                contagem_por_curso_tipo[['ESPECIFICA']], on='SKU', how='left'
            ).rename(columns={'ESPECIFICA': 'DISCIPLINAS_ESPECIFICAS_TEMP'}) # Renomeia temporariamente a coluna mesclada.
            # Atualiza a coluna de resultados, preenchendo NaNs (cursos sem disciplinas específicas) com 0 e convertendo para inteiro.
            resultados['TURMAS_ESPECIFICAS'] = resultados['DISCIPLINAS_ESPECIFICAS_TEMP'].fillna(0).astype(int)
            # Remove a coluna temporária usada para a mesclagem.
            resultados.drop(columns=['DISCIPLINAS_ESPECIFICAS_TEMP'], inplace=True)

        # Bloco para adicionar e atualizar a contagem de disciplinas SINERGICAS.
        if 'SINERGICA' in contagem_por_curso_tipo.columns:
            # Mescla os resultados com a contagem de disciplinas sinérgicas.
            resultados = resultados.merge(
                contagem_por_curso_tipo[['SINERGICA']], on='SKU', how='left'
            ).rename(columns={'SINERGICA': 'DISCIPLINAS_SINERGICAS_TEMP'}) # Renomeia temporariamente a coluna mesclada.
            # Atualiza a coluna de resultados, preenchendo NaNs (cursos sem disciplinas sinérgicas) com 0 e convertendo para inteiro.
            resultados['TURMAS_SINERGICAS'] = resultados['DISCIPLINAS_SINERGICAS_TEMP'].fillna(0).astype(int)
            # Remove a coluna temporária usada para a mesclagem.
            resultados.drop(columns=['DISCIPLINAS_SINERGICAS_TEMP'], inplace=True)

        # Calcula o total de disciplinas (turmas) para cada curso.
        resultados['TOTAL_TURMAS'] = resultados['TURMAS_ESPECIFICAS'] + resultados['TURMAS_SINERGICAS']

        # Retorna o DataFrame final com as contagens.
        return resultados


    # In[42]:


    import pandas as pd

    def mapear_sinergia_entre_cursos(df: pd.DataFrame) -> pd.DataFrame:
        """
        Analisa a base de disciplinas para cruzar o SKU de referência com os 
        cursos que compartilham as mesmas turmas, quantificando a sinergia 
        absoluta e o peso dessa sinergia no total de turmas do SKU.

        Args:
            df (pd.DataFrame): DataFrame de entrada com as colunas 'SKU', 
                            'CODTURMAJUNCAO', 'CURSO'.

        Returns:
            pd.DataFrame: Um DataFrame detalhando cada SKU de referência, o SKU/Curso 
                        com o qual ele tem sinergia, a quantidade de turmas compartilhadas,
                        o total de turmas do SKU de referência e o percentual de sinergia.
        """
        colunas_necessarias = ['SKU', 'CODTURMAJUNCAO', 'CURSO']

        if not all(col in df.columns for col in colunas_necessarias):
            raise ValueError(
                f"O DataFrame deve conter as colunas: {', '.join(colunas_necessarias)}"
            )

        df_base = df.copy()

        # PASSO NOVO: Calcula o total geral de turmas (específicas + sinérgicas) para cada SKU.
        # Fazemos isso no início da função, com a base intacta.
        total_turmas = df_base.groupby('SKU')['CODTURMAJUNCAO'].nunique().reset_index()
        total_turmas.rename(columns={'CODTURMAJUNCAO': 'TOTAL_TURMAS_SKU_REF'}, inplace=True)

        # Agrupa por código da turma para contar quantos SKUs diferentes a possuem.
        contagem_disciplinas = df_base.groupby('CODTURMAJUNCAO')['SKU'].nunique()

        # Filtra apenas as turmas que são sinérgicas (compartilhadas por > 1 SKU)
        turmas_sinergicas = contagem_disciplinas[contagem_disciplinas > 1].index
        df_sinergico = df_base[df_base['CODTURMAJUNCAO'].isin(turmas_sinergicas)]

        df_reduzido = df_sinergico[['SKU', 'CURSO', 'CODTURMAJUNCAO']]

        # Self-Merge: cruza a base com ela mesma para gerar os pares de cursos.
        df_pares = df_reduzido.merge(
            df_reduzido, 
            on='CODTURMAJUNCAO', 
            suffixes=('_REF', '_SINERGIA')
        )

        # Remove os "matches" do SKU com ele mesmo.
        df_pares = df_pares[df_pares['SKU_REF'] != df_pares['SKU_SINERGIA']]

        # Agrupa pelos pares e conta as turmas compartilhadas.
        resultados = df_pares.groupby(
            ['SKU_REF', 'CURSO_REF', 'SKU_SINERGIA', 'CURSO_SINERGIA']
        )['CODTURMAJUNCAO'].nunique().reset_index()

        resultados.rename(
            columns={'CODTURMAJUNCAO': 'QTD_TURMAS_COMPARTILHADAS'}, 
            inplace=True
        )

        # PASSO NOVO: Traz a contagem total de turmas do SKU de referência para a tabela de resultados.
        resultados = resultados.merge(
            total_turmas,
            left_on='SKU_REF',
            right_on='SKU',
            how='left'
        )

        # Remove a coluna 'SKU' extra que veio do merge para manter a tabela limpa.
        resultados.drop(columns=['SKU'], inplace=True)

        # BÔNUS: Calcula o percentual que essa sinergia representa no total do SKU de referência.
        # Ex: Se o SKU tem 10 matérias no total e compartilha 4 com Administração, a sinergia é 40% (0.4).
        resultados['PERC_SINERGIA'] = (resultados['QTD_TURMAS_COMPARTILHADAS'] / resultados['TOTAL_TURMAS_SKU_REF']).round(4)

        # Ordena para o SKU de referência mostrar primeiro os cursos com maior volume de compartilhamento.
        resultados = resultados.sort_values(
            by=['SKU_REF', 'QTD_TURMAS_COMPARTILHADAS'], 
            ascending=[True, False]
        ).reset_index(drop=True)

        return resultados


    # In[43]:


    # Cria um novo DataFrame (df_report_enturmacao) aplicando uma série de filtros lógicos no DataFrame de origem (df_enturmacao_t).
    df_report_enturmacao = df_enturmacao_t.loc[
        # FILTRO 1: A modalidade geral da turma deve ser "Presencial".
        #(df_enturmacao_t.W_MODALIDADE == "Presencial")
        # Operador lógico "E" para combinar os filtros.
        #&(df_enturmacao_t.W_MODALIDADE_DISCIPLINA == "Presencial")
        # FILTRO 2: A modalidade da disciplina também deve ser "Presencial".
        (df_enturmacao_t.W_TIPO_ALUNO != "DP/ADAP")
        # FILTRO 3: O tipo de aluno não deve ser de Dependência/Adaptação ("DP/ADAP").
        &(df_enturmacao_t.W_TIPO_DISCIPLINA == "Regular")
        # FILTRO 4: O tipo de disciplina deve ser "Regular".
        &(~df_enturmacao_t.CHAPA_PROFESSOR.isna())
        # FILTRO 5: O campo "CHAPA_PROFESSOR" (identificador do professor) não deve ser nulo (~isna()).
    ]


    # In[44]:


    # Chama a função 'analisar_disciplinas_gerenciadas' para processar o DataFrame de entrada
    # 'df_report_enturmacao' e armazena o resultado no novo DataFrame 'df_analise_disciplinaSinergica'.
    df_analise_disciplinaSinergica = analisar_disciplinas_gerenciadas(df_report_enturmacao)

    # Cria uma nova coluna 'SKU' no DataFrame de análise.
    # O valor é obtido da coluna 'SKU' existente, removendo os últimos 7 caracteres (e.g., eliminando um sufixo fixo)
    # para padronizar/simplificar a chave de identificação do SKU para análise posterior.
    df_analise_disciplinaSinergica['SKU'] = df_analise_disciplinaSinergica.SKU.str[:-7]


    # In[45]:


    df_mapeamento_disciplinaSinergica = mapear_sinergia_entre_cursos(df_report_enturmacao)
    df_mapeamento_disciplinaSinergica['SKU_REF'] = df_mapeamento_disciplinaSinergica.SKU_REF.str[:-7]
    df_mapeamento_disciplinaSinergica['SKU_SINERGIA'] = df_mapeamento_disciplinaSinergica.SKU_SINERGIA.str[:-7]


    # <p>base de rateio</p>

    # In[46]:


    ano = 2026
    lista_perLetivo = [f'{ano}/1',f'{ano}/2']


    # In[47]:


    df_base_rateio_filtrada = df_enturmacao_t.loc[
        (df_enturmacao_t.W_PERIODO_LETIVO.isin(lista_perLetivo))
        &(df_enturmacao_t.W_TIPO_DISCIPLINA.isin(['Regular','Estágio']))
        &(df_enturmacao_t.W_CATEGORIA_STATUS.isin(['Matriculado','Concluido']))
        &(df_enturmacao_t.W_TIPO_ALUNO != 'DP/ADAP')
    ]

    df_base_rateio_previa = df_base_rateio_filtrada.groupby(
        ['SKU','W_PERIODO_LETIVO','CODTURMA','CODCURSO','CURSO','CENTRO_CUSTO','W_EIXO', 'W_MODALIDADE','W_UNIDADE','TURNO']
    )[['ID_ALUNO']].nunique().reset_index()

    targets = ['MED.9', 'MED.10', 'MED.11', 'MED.12']

    df_base_rateio_previa['CODTURMA'] = df_base_rateio_previa['CODTURMA'].apply(tratar_turma)

    colunas_id = [col for col in df_base_rateio_previa.columns if col != 'ID_ALUNO']
    df_base_rateio_previa = df_base_rateio_previa.groupby(colunas_id, as_index=False)['ID_ALUNO'].sum()

    # 5. Garantimos a ordem das colunas original
    ordem_cols = ['SKU', 'W_PERIODO_LETIVO', 'CODTURMA', 'CODCURSO', 'CURSO', 'CENTRO_CUSTO', 'W_EIXO', 'W_UNIDADE', 'W_MODALIDADE', 'TURNO', 'ID_ALUNO']
    df_base_rateio_previa = df_base_rateio_previa[ordem_cols]

    df_base_rateio_previa = df_base_rateio_previa.loc[
        (~df_base_rateio_previa.CODTURMA.str.contains(r'MED\.\d\.INT\.G\d|DP\.ADAP|DP/ADAP|DPADAP|INGRESSO_FAM', na=False, regex=True))
    ]

    df_base_rateio_previa_t = df_base_rateio_previa.copy()
    df_base_rateio_previa_t['CODTURMA'] = df_base_rateio_previa_t.apply(ajustar_turma, axis=1)
    df_base_rateio_previa_t = df_base_rateio_previa_t.dropna(subset=['CODTURMA'])

    df_base_alunos_sku = df_base_rateio_filtrada.groupby(
        ['SKU']
    )[['ID_ALUNO']].nunique().reset_index()

    df_base_rateio_compilada = df_base_rateio_previa_t.merge(df_base_alunos_sku, on='SKU', how='left')

    df_base_rateio_compilada.rename(columns={'ID_ALUNO_x':'ALUNOS_TURMA','ID_ALUNO_y':'ALUNOS_SKU'}, inplace=True)


    # ## Relatórios personalizados

    # In[48]:


    hoje = datetime.today()
    ontem = datetime.today() - timedelta(days=1)
    mes_registro = hoje.month if hoje.month == ontem.month else ontem.month
    ano_registro = hoje.year if hoje.year == ontem.year else ontem.year


    # <p>Relatório ao financeiro - Crefisa</p>

    # In[49]:


    ult_periodo_letivo_registrado = df_enturmacao_t.W_PERIODO_LETIVO.sort_values(ascending=False).unique()[0]
    tb_relatorio_financeiro = df_enturmacao_t.query(f'W_PERIODO_LETIVO == "{ult_periodo_letivo_registrado}"')[['RA','ALUNO','CODCURSO','CURSO','CODCCUSTO','CENTRO_CUSTO','W_MODALIDADE','STATUS','CODDISC','DISCIPLINA']]
    tb_relatorio_financeiro.rename(columns={'ALUNO':'Aluno','CURSO':'Curso','CENTRO_CUSTO':'Centro de Custo','W_MODALIDADE':'Modalidade','STATUS':'Status','DISCIPLINA':'Disciplina'}, inplace=True)


    # <p>Relatório para o departamento regulatório</p>

    # In[50]:


    df_consolidado_regulaorio = df_enturmacao_simplificada.loc[
        (df_enturmacao_simplificada.W_PERIODO_LETIVO.isin(['2026/2']))
    ].groupby(
        ['CODCURSO','CURSO','W_UNIDADE']
    ).apply(lambda x: pd.Series({
        'CALOUROS': x[
            (x.W_TIPO_ALUNO.isin(['Ingresso']))
        ]['ID_ALUNO'].nunique(),
        'VETERANOS': x[
            (x.W_TIPO_ALUNO.isin(['Veterano','DP/ADAP']))
            &(x.SEMESTRE - x.W_ULTIMO_SEMESTRE != 0)
        ]['ID_ALUNO'].nunique(),
        'FORMANDOS': x[
            (x.W_TIPO_ALUNO.isin(['Formando','DP/ADAP']))
            &(x.SEMESTRE - x.W_ULTIMO_SEMESTRE == 0)
        ]['ID_ALUNO'].nunique(),
        'ESPECIALISTA': x[
            (x.INSTRUCAO.isin(['Educação superior completo','Pós Grad. completo']))
        ]['CHAPA_PROFESSOR'].nunique(),
        'MESTRE': x[
            (x.INSTRUCAO.isin(['Mestrado completo']))
        ]['CHAPA_PROFESSOR'].nunique(),
        'DOUTOR': x[
            (x.INSTRUCAO.isin(['Doutorado completo', 'Pós Dout.completo']))
        ]['CHAPA_PROFESSOR'].nunique(),
    }), include_groups=False).reset_index().sort_values(['CURSO'])


    # <p>Relatório de sinergia</p>

    # In[51]:


    # Define o caminho do diretório onde o arquivo será salvo.
    filepath = Path(f'{diretorio}/02-Restrito/Dev/Export')
    # Garante que o diretório existe (cria se não existir)
    filepath.mkdir(parents=True, exist_ok=True)

    # Define o nome do arquivo Excel.
    nome_arquivo = 'df_analise_disciplinaSinergica.xlsx'
    caminho_completo = filepath / nome_arquivo

    # Usa o ExcelWriter para gerenciar múltiplas abas no mesmo arquivo
    with pd.ExcelWriter(caminho_completo, engine='xlsxwriter') as writer:
        df_analise_disciplinaSinergica.to_excel(writer, index=False, sheet_name='SINERGIA_GERAL')
        df_mapeamento_disciplinaSinergica.to_excel(writer, index=False, sheet_name='SINERGIA_COMPARTILHADA')


    # <p>Base de rateio</p>

    # In[52]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações financeiras/razao')
    nome_arquivo = f'tb_base_rateio_{ano}.xlsx'
    df_base_rateio_compilada.to_excel(f'{filepath}/{nome_arquivo}', index=False, sheet_name='BD_BASE_RATEIO')


    # In[53]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/registro_enturmacao_mensal')

    if mes_registro >= 10:
        nome_arquivo = f'df_enturmacao_rateio_{ano}_{mes_registro}.csv'
    else:
        nome_arquivo = f'df_enturmacao_rateio_{ano}_0{mes_registro}.csv'

    df_base_rateio_compilada.to_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='utf-8', index=False)


    # # Exportação de dados

    # ## Relatórios padrão

    # <p>Relatório Base geral</p>

    # In[54]:


    # Define o caminho do diretório onde o arquivo será salvo.
    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares')
    # Define o nome do arquivo Excel.
    nome_arquivo = 'df_enturmacao.csv'
    df_enturmacao_t.to_csv(f'{filepath}/{nome_arquivo}', sep = ';', decimal = ',', encoding='utf-8', index=False)
    nome_arquivo = 'df_consolidado_regulaorio.csv'
    df_consolidado_regulaorio.to_csv(f'{filepath}/{nome_arquivo}', sep = ';', decimal = ',', encoding='utf-8', index=False)


    # In[55]:


    # Define o caminho do diretório onde o arquivo será salvo.
    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares')
    # Define o nome do arquivo Excel.
    nome_arquivo = 'df_enturmacao_simplificada.csv'
    df_enturmacao_simplificada.to_csv(f'{filepath}/{nome_arquivo}', sep = ';', decimal = ',', encoding='utf-8', index=False)
    nome_arquivo = 'df_turmas_simplificada.csv'
    df_turmas_simplificada.to_csv(f'{filepath}/{nome_arquivo}', sep = ';', decimal = ',', encoding='utf-8', index=False)


    # In[56]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/registro_enturmacao_diario')
    hoje = datetime.today().strftime('%d%m%Y')
    nome_arquivo = f'df_enturmacao_{hoje}.csv'
    df_enturmacao_t.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                encoding='utf-8', index=False)


    # <p>Registro de enturmação mensal</p>

    # In[57]:


    df_enturmacao_mensal = df_enturmacao_t.copy()

    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/registro_enturmacao_mensal')

    if mes_registro >= 10:
        nome_arquivo = f'df_enturmacao_{ano_registro}_{mes_registro}.csv'
    else:
        nome_arquivo = f'df_enturmacao_{ano_registro}_0{mes_registro}.csv'

    df_enturmacao_mensal.to_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='utf-8', index=False)


    # <p>Relatório ao financeiro</p>

    # In[58]:


    vPeriodoLetivo = df_enturmacao_t.W_PERIODO_LETIVO.str.replace('/', '_', regex=False).unique()[0]



    sp_fam.salvar_dataframe(tb_relatorio_financeiro, '/1 - Central de Atividades/1 - Periodico/1 - Financeiro/14 - Enturmação', f'relatório enturmação {vPeriodoLetivo}.xlsx')
    sp_crefisa.salvar_dataframe(tb_relatorio_financeiro, '/01 - Financeiro/14 - Enturmação', f'relatório enturmação {vPeriodoLetivo}.xlsx')

    sp_fam.salvar_dataframe(df_enturmacao_t, '/1 - Central de Atividades/1 - Periodico/15 - Enturmacao', f'df_enturmacao_t.csv')
    sp_fam.salvar_dataframe(df_mapeamento_disciplinaSinergica, '/1 - Central de Atividades/1 - Periodico/15 - Enturmacao', f'df_sinergia.csv')
    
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