#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[1]:

import pandas as pd
import sys
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'F0101'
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


# # Validador de diretório raiz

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


# # Import de classes

# In[4]:


from _utils.processadores import ClassificadoresAcademicos, ProcessadoresAcademico
from _utils.sharepoint_connector import ConectorSharePoint

process = ProcessadoresAcademico()
classif = ClassificadoresAcademicos()
sp_fam = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    host=os.getenv('SHAREPOINT_HOST_FAM'),
    site_path=os.getenv('SITE_PATH_FAM')
)


# # Pré-processamento dos dados

# ### Configuração de conexões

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
            conn.timeout = 900
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")


    # ### Query para import

    # In[6]:


    query_matriculas = f"""
    SELECT * FROM OPENQUERY ([{database}],'
    SELECT 
        SALUNO.RA,
        PPESSOA.NOME,
        PPESSOA.CPF,
        PPESSOA.SEXO,
        PPESSOA.DTNASCIMENTO,
        REPLACE(REPLACE(REPLACE(
            CONVERT(VARCHAR(255), PPESSOA.EMAIL),
            CHAR(13), '' ''),
            CHAR(10), '' ''),
            '';'', '' '')
        AS EMAIL,
        PPESSOA.TELEFONE1,
        PPESSOA.TELEFONE2,
        CASE
            WHEN SPLETIVO.IDPERLET IN (452, 434, 376, 229, 225, 223) THEN ''2020/1''
            WHEN SPLETIVO.IDPERLET IN (436, 354, 280, 254, 253, 252) THEN ''2020/2''
            WHEN SPLETIVO.IDPERLET IN (438, 355, 351, 350, 349, 348, 347) THEN ''2021/1''
            WHEN SPLETIVO.IDPERLET IN (437, 418, 417, 416, 411, 370) THEN ''2021/2''
            WHEN SPLETIVO.IDPERLET IN (448, 446, 432, 431, 430, 429, 428) THEN ''2022/1''
            WHEN SPLETIVO.IDPERLET IN (449, 445, 444, 443, 442, 441, 440, 439) THEN ''2022/2''
            WHEN SPLETIVO.IDPERLET IN (459, 460, 461, 462, 463, 465) THEN ''2023/1''
            WHEN SPLETIVO.IDPERLET IN (464, 470, 471, 472, 473, 474) THEN ''2023/2''
            WHEN SPLETIVO.IDPERLET IN (475, 476, 477, 478, 479, 480, 481) THEN ''2024/1''
            WHEN SPLETIVO.IDPERLET IN (483, 484, 485, 486, 487, 488, 489) THEN ''2024/2''
            WHEN SPLETIVO.IDPERLET IN (490, 491, 492, 493, 494, 495, 496) THEN ''2025/1''
            WHEN SPLETIVO.IDPERLET IN (502, 503, 504, 505) THEN ''2025/2''
            WHEN SPLETIVO.IDPERLET IN (526, 525, 524, 523, 521, 517, 516, 515, 514) THEN ''2026/1''
            WHEN SPLETIVO.IDPERLET IN (527, 552, 553, 554, 555, 556) THEN ''2026/2''
            WHEN SPLETIVO.IDPERLET IN (557, 565, 573, 581, 589, 597) THEN ''2027/1''
            ELSE ''''
        END AS [W_PERIODO_LETIVO],
        SPLETIVO.IDPERLET,
        CASE
            WHEN SPLETIVO.IDPERLET IN (223,225,252,253,347,350,370,411,428,429,434,436,437,438,439,440,446,448,449,459,460,471,472,475,476,484,485,490,491,502,503,514,517,527,552,573,581) THEN ''Presencial''
            WHEN SPLETIVO.IDPERLET IN (229,254,280,348,349,354,355,376,416,417,430,431,441,442,452,461,462,464,470,477,478,483,487,492,493,504,505,515,516,556,557) THEN ''EaD''
            WHEN SPLETIVO.IDPERLET IN (521,523,553,554,555,565,589,597) THEN ''Semi-Presencial''
            WHEN SPLETIVO.IDPERLET IN (351,418,432,443,444,445,463,465,473,474,479,480,481,486,488,489,494,495,496,524,525,526) THEN ''Pós-Graduação''
            ELSE ''''
        END AS [W_MODALIDADE],
        SCURSO.CODCURSO,
        SCURSO.NOME AS [CURSO],
        SHABILITACAO.CODHABILITACAO	AS [COD_HABILITACAO],
        SHABILITACAO.NOME AS [DESCRICAO],
        SHABILITACAOFILIAL.CODGRADE,
        STURNO.NOME AS [TURNO],
        SSTATUS.DESCRICAO AS [STATUS],
        SMATRICPL.PERIODO AS [SEMESTRE],
        smatricpl.CODTIPOMAT AS [COD_MATRICULA],
        stm.DESCRICAO AS [TIPO_MATRICULA],
        SHABILITACAOALUNO.CODTIPOINGRESSO AS [TIPO_INGRESSO],
        CASE 
            WHEN EXISTS (
                SELECT 1 
                FROM SDOCALUNO DA (NOLOCK) 
                WHERE DA.CODCOLIGADA = SALUNO.CODCOLIGADA 
                    AND DA.RA = SALUNO.RA 
                    AND DA.DTENTREGA IS NULL
            ) THEN CAST(1 AS BIT)
            ELSE CAST(0 AS BIT) 
        END AS [DOC_PENDENTE],
        SMATRICPL.DTSOLICITACAOALTERACAO,  
        sti.DESCRICAO AS [FORMA_INGRESSO],
        SLOGPLETIVO.DTALTERACAO,
        SHABILITACAOFILIAL.CODCCUSTO AS [CENTRO_CUSTO],
        SMATRICPL.CODFILIAL,
        SMATRICPLCOMPL.CODCARTEIRINHA,
        SHABILITACAOALUNO.DTINGRESSO,
        SMATRICPL.DTMATRICULA,
        SCONTRATO.DTASSINATURA,
        SHABILITACAOALUNO.DTCONCLUSAOCURSO,
        SCONTRATO.CODCONTRATO,
        SHABILITACAOALUNO.CODCAMPUS,
        SCAMPUS.DESCRICAO AS [CAMPUS],
        SHABILITACAOALUNOCOMPL.TIPOTURMA
    FROM SALUNO (NOLOCK)
        INNER JOIN PPESSOA (NOLOCK) ON SALUNO.CODPESSOA = PPESSOA.CODIGO
        INNER JOIN SMATRICPL (NOLOCK) ON SALUNO.CODCOLIGADA = SMATRICPL.CODCOLIGADA AND SALUNO.RA = SMATRICPL.RA
        INNER JOIN SMATRICPLCOMPL (NOLOCK) ON SMATRICPLCOMPL.CODCOLIGADA = SMATRICPL.CODCOLIGADA AND SMATRICPLCOMPL.IDPERLET = SMATRICPL.IDPERLET AND SMATRICPLCOMPL.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL AND SMATRICPLCOMPL.RA = SMATRICPL.RA
        INNER JOIN SSTATUS (NOLOCK) ON SMATRICPL.CODCOLIGADA = SSTATUS.CODCOLIGADA AND SMATRICPL.CODSTATUS = SSTATUS.CODSTATUS
        INNER JOIN SPLETIVO (NOLOCK) ON SMATRICPL.CODCOLIGADA = SPLETIVO.CODCOLIGADA AND SMATRICPL.IDPERLET = SPLETIVO.IDPERLET
        INNER JOIN SHABILITACAOFILIAL (NOLOCK) ON SMATRICPL.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA AND SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
        INNER JOIN SCURSO (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA AND SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
        INNER JOIN STURNO (NOLOCK) ON SHABILITACAOFILIAL.CODCOLIGADA = STURNO.CODCOLIGADA AND SHABILITACAOFILIAL.CODTURNO = STURNO.CODTURNO
        INNER JOIN SHABILITACAOALUNO (NOLOCK) ON SMATRICPL.RA = SHABILITACAOALUNO.RA AND SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOALUNO.IDHABILITACAOFILIAL
        INNER JOIN SHABILITACAO (NOLOCK) ON SHABILITACAO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA AND SHABILITACAO.CODCURSO = SHABILITACAOFILIAL.CODCURSO AND SHABILITACAO.CODHABILITACAO = SHABILITACAOFILIAL.CODHABILITACAO
        LEFT JOIN (
            SELECT CODCOLIGADA, IDPERLET, IDHABILITACAOFILIAL, RA,
            Max(IDLOGPLETIVO) IDLOG
            FROM SLOGPLETIVO (NOLOCK)
            GROUP BY CODCOLIGADA, IDPERLET, IDHABILITACAOFILIAL, RA
        ) LOGP ON SMATRICPL.RA = LOGP.RA AND SMATRICPL.IDPERLET = LOGP.IDPERLET AND SMATRICPL.IDHABILITACAOFILIAL = LOGP.IDHABILITACAOFILIAL AND SMATRICPL.CODCOLIGADA = LOGP.CODCOLIGADA
        LEFT JOIN SLOGPLETIVO (NOLOCK) ON LOGP.RA = SLOGPLETIVO.RA AND LOGP.IDPERLET = SLOGPLETIVO.IDPERLET AND LOGP.IDHABILITACAOFILIAL = SLOGPLETIVO.IDHABILITACAOFILIAL AND LOGP.CODCOLIGADA = SLOGPLETIVO.CODCOLIGADA AND LOGP.IDLOG = SLOGPLETIVO.IDLOGPLETIVO
        INNER JOIN STIPOMATRICULA stm (NOLOCK) ON stm.CODTIPOMAT = SMATRICPL.CODTIPOMAT
        LEFT JOIN STIPOINGRESSO sti (NOLOCK) ON sti.CODTIPOINGRESSO = SHABILITACAOALUNO.CODTIPOINGRESSO
        LEFT JOIN SCAMPUS (NOLOCK) ON SHABILITACAOALUNO.CODCAMPUS = SCAMPUS.CODCAMPUS
        LEFT JOIN SHABILITACAOALUNOCOMPL ON SHABILITACAOALUNO.CODCOLIGADA = SHABILITACAOALUNOCOMPL.CODCOLIGADA AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SHABILITACAOALUNOCOMPL.IDHABILITACAOFILIAL AND SHABILITACAOALUNO.RA = SHABILITACAOALUNOCOMPL.RA
        LEFT JOIN SCONTRATO (NOLOCK) ON SCONTRATO.CODCOLIGADA = SMATRICPL.CODCOLIGADA AND SCONTRATO.RA = SMATRICPL.RA AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL AND SCONTRATO.IDPERLET = SMATRICPL.IDPERLET AND SCONTRATO.TIPOCONTRATO = ''P''
    WHERE 
        SPLETIVO.IDPERLET IN (
            452, 434, 376, 229, 225, 223, -- 2020/1
            436, 354, 280, 254, 253, 252, -- 2020/2
            438, 355, 351, 350, 349, 348, 347, -- 2021/1
            437, 418, 417, 416, 411, 370, -- 2021/2
            448, 446, 432, 431, 430, 429, 428, -- 2022/1
            449, 445, 444, 443, 442, 441, 440, 439, -- 2022/2
            459, 460, 461, 462, 463, 465, -- 2023/1
            464, 470, 471, 472, 473, 474, -- 2023/2
            475, 476, 477, 478, 479, 480, 481, -- 2024/1
            483, 484, 485, 486, 487, 488, 489, -- 2024/2
            490, 491, 492, 493, 494, 495, 496, -- 2025/1
            502, 503, 504, 505, -- 2025/2
            526, 525, 524, 523, 521, 517, 516, 515, 514, -- 2026/1
            527, 552, 553, 554, 555, 556, -- 2026/2''
            557, 565, 573, 581, 589, 597 -- 2027/1''
        ) 
    ')
    """


    # ### Importe de dados via SQL server

    # In[7]:


    df_matriculas = pd.read_sql(query_matriculas, conn)


    # In[8]:


    conn.close()


    # ### Importe de dados via Diretório no servidor de arquivos FAM

    # In[9]:


    # Import alternativo da base de dados de matricula em caso de acessar o arquivo local, caso não haja conexão direto com o banco de dados.
    exec_temp_matricula = """
    filepath = Path('//F-FAM2-ISPRD01/Root/Departamentos/Informações Gerenciais/02-Restrito/Prd/import/')
    # importa a base dos dados matriculares
    nome_arquivo = 'tb_matriculas.csv'
    df_matriculas = pd.read_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='UTF-8',
                            decimal=',', low_memory=False)
    """
    #exec(exec_temp_matricula)


    # In[10]:


    # importa a base de dados de refernecia sobre os cursos
    filepath = Path('//F-FAM2-ISPRD01/Root/Departamentos/Informações Gerenciais/02-Restrito/Prd/import/')
    nome_arquivo = 'tb_cursos.xlsx'
    df_cursos = pd.read_excel(f'{filepath}/{nome_arquivo}', sheet_name='cursos')
    df_cursos.drop(columns=['CURSO','W_MODALIDADE'], inplace=True)


    # In[11]:


    # importa a base de dados de refernecia sobre os polos
    nome_arquivo = 'analise_polo_matriculas_2025_2.xlsx'
    df_campus = pd.read_excel(f'{filepath}/{nome_arquivo}', sheet_name='BD_POLOS', dtype={'CODCAMPUS':'str'}, usecols=['CODCAMPUS','REGIAO_SP','TRANSFERENCIA'])


    # # Dicionários e Variáveis de Ambiente

    # In[12]:


    dicionario_unidade = {
        1:'Paulista',
        51:'Mooca'
    }

    dicionario_normaliza_tipoMatricula = {
        'Rematricula':'Rematrícula',
        'Matricula':'Matrícula',
        'Entrada 2':'Matrícula',
        'Retoma de Vínculo':'Retomada de Vínculo',
        'Em trancamento - 6 meses':'Trancamento'
    }

    dicionario_normaliza_descicao = {
        '.':'Bacharelado'
    }

    dicionario_normaliza_turno = {
        'VESPERTINO I':'VESPERTINO',
        'EAD_SEMI':'EAD'
    }


    # # Processamento dos dados

    # In[13]:


    df_matriculas_t = df_matriculas.copy()


    # In[14]:


    #df_matriculas_t.dropna(subset=['DTINGRESSO'], inplace=True)

    df_matriculas_t.fillna(value={
        'SEMESTRE':0,
        'TIPO_INGRESSO':0,
        'TIPOTURMA':'A'
    }, inplace=True)


    # In[15]:


    df_matriculas_t['TURNO'] = df_matriculas_t.TURNO.str.upper()
    df_matriculas_t['TURNO'] = df_matriculas_t.TURNO.replace(dicionario_normaliza_turno)
    df_matriculas_t['CODFILIAL'] = df_matriculas_t.CODFILIAL.replace(dicionario_unidade)
    df_matriculas_t['TIPO_MATRICULA'] = df_matriculas_t.TIPO_MATRICULA.replace(dicionario_normaliza_tipoMatricula)
    df_matriculas_t['DESCRICAO'] = df_matriculas_t.DESCRICAO.replace(dicionario_normaliza_descicao)


    # In[16]:


    df_matriculas_t = df_matriculas_t.merge(df_cursos, on='CODCURSO', how='left')

    df_matriculas_t = df_matriculas_t.merge(df_campus, on = 'CODCAMPUS', how='left').fillna({'TRANSFERENCIA':'N/A'})


    # In[17]:


    df_matriculas_t['ID_ALUNO'] = df_matriculas_t.RA + df_matriculas_t.CODCURSO


    # In[18]:


    df_matriculas_t['W_CATEGORIA_STATUS'] = classif.classificar_status_matricula(df_matriculas_t)


    # In[19]:


    df_matriculas_t['W_TIPO_ALUNO'] = classif.classificar_tipo_aluno(df_matriculas_t)


    # In[20]:


    df_matriculas_t['W_TIPO_ENTRADA'] = classif.classificar_tipo_ingresso(df_matriculas_t)


    # In[21]:


    lista_situacaoCurso = df_matriculas_t.query('W_TIPO_ENTRADA == "Calouro"')[['CODCURSO','W_PERIODO_LETIVO']]
    lista_situacaoCurso.drop_duplicates(inplace=True)
    lista_situacaoCurso['ID_SITUACAO'] = lista_situacaoCurso.CODCURSO + lista_situacaoCurso.W_PERIODO_LETIVO
    lista_situacaoCurso = lista_situacaoCurso.ID_SITUACAO.tolist()

    df_matriculas_t['W_SITUACAO_HISTORICA'] = df_matriculas_t.CODCURSO + df_matriculas_t.W_PERIODO_LETIVO


    # In[22]:


    df_matriculas_t['W_SITUACAO_HISTORICA'] = process.classificar_oferta(df_matriculas_t, lista_situacaoCurso)


    # In[23]:


    df_matriculas_t = df_matriculas_t.rename(columns={
        'CODFILIAL':'W_UNIDADE'
        })


    # In[24]:


    df_matriculas_t = df_matriculas_t.astype({
        'W_ULTIMO_SEMESTRE':'Int64',
        'TIPO_INGRESSO':'Int64',
        'SEMESTRE':'Int64',
        'DTINGRESSO':'datetime64[ns]',
        'DTMATRICULA':'datetime64[ns]',
        'DTASSINATURA':'datetime64[ns]',
        'TELEFONE1':'str',
        'TELEFONE2':'str'
    })


    # In[25]:


    df_matriculas_t = df_matriculas_t[[
        'ID_ALUNO','RA', 'NOME', 'CPF', 'SEXO', 'DTNASCIMENTO', 'EMAIL', 'TELEFONE1', 'TELEFONE2','W_PERIODO_LETIVO','W_UNIDADE','TURNO','FORMA_INGRESSO',
        'SEMESTRE','W_ULTIMO_SEMESTRE','TIPO_MATRICULA','W_CATEGORIA_STATUS','STATUS', 'DOC_PENDENTE',
        'W_TIPO_ALUNO','W_TIPO_ENTRADA','CODCURSO','W_EIXO','W_MODALIDADE',
        'DESCRICAO','CURSO', 'CENTRO_CUSTO','W_SITUAÇÃO','W_SITUACAO_HISTORICA','DTINGRESSO','DTMATRICULA','DTALTERACAO','DTASSINATURA','CODCONTRATO', 
        'CODCAMPUS','REGIAO_SP','TRANSFERENCIA'
    ]]


    # # Construção de Relatórios

    # ## Dahsboard de informações matriculares

    # In[26]:


    df_matriculas_dashboard = df_matriculas_t.loc[
        (~df_matriculas_t.W_CATEGORIA_STATUS.isin(['Movimentação','Serviço','Outros']))
        &(~df_matriculas_t.W_PERIODO_LETIVO.str.contains('2020|2021', regex = True))
    # Agrupa os dados com base em múltiplas colunas para contagem de alunos.
    ].groupby([
        'W_MODALIDADE','W_UNIDADE','W_EIXO','CODCURSO','CURSO','W_PERIODO_LETIVO','SEMESTRE','TURNO','DESCRICAO','W_SITUACAO_HISTORICA',
        'W_CATEGORIA_STATUS','W_TIPO_ALUNO','W_TIPO_ENTRADA','TIPO_MATRICULA','DTMATRICULA', 'DTALTERACAO','REGIAO_SP','TRANSFERENCIA'
    # Agrega os dados contando o número de alunos únicos ('ID_ALUNO').
    ], dropna=False).agg({
        'ID_ALUNO':'nunique'
    # Reseta o índice para transformar as colunas de agrupamento em colunas regulares.
    }).reset_index()


    df_matriculas_dashboard['CODCURSO'] = process.normalizar_codigos_curso(df_matriculas_dashboard)


    # ## Consulta externa

    # In[27]:


    df_registro_matriculas = df_matriculas_t.loc[
        (~df_matriculas_t.W_CATEGORIA_STATUS.isin(['Serviço','Outros']))
        &(~df_matriculas_t.W_PERIODO_LETIVO.isin(['2021/1','2021/2']))
    ]

    df_registro_matriculas['CODCURSO'] = process.normalizar_codigos_curso(df_registro_matriculas)
    df_registro_matriculas['SKU'] = process.gerar_sku(df_registro_matriculas)

    # ## Consulta externa

    df_datasEntrada_calouros_meta = df_matriculas_t.loc[
        (df_matriculas_t.W_CATEGORIA_STATUS.isin(['Concluido','Matriculado']))
        &(df_matriculas_t.W_TIPO_ALUNO == 'Ingresso')
        &(df_matriculas_t.W_TIPO_ENTRADA == 'Calouro')
        &(df_matriculas_t.W_PERIODO_LETIVO.isin(['2024/1','2024/2','2025/1','2025/2','2026/1','2026/2',]))
    ]
    df_datasEntrada_calouros_meta.DTMATRICULA = df_datasEntrada_calouros_meta.DTMATRICULA.dt.date 

    df_datasEntrada_calouros_meta = df_datasEntrada_calouros_meta[['W_PERIODO_LETIVO', 'DTMATRICULA']].drop_duplicates()


    # ## Calouros por periodo letivo

    # In[28]:


    df_registro_calouros = df_matriculas_t.loc[
        (df_matriculas_t.W_CATEGORIA_STATUS.isin(['Matriculado','Concluido']))
    ].groupby(['CURSO','W_EIXO','W_MODALIDADE','W_UNIDADE','TURNO']).apply(lambda x: pd.Series({
        'CALOUROS_24/2': x[
            (x.W_TIPO_ENTRADA.isin(['Calouro']))
            &(x.W_PERIODO_LETIVO == '2024/2')
        ]['ID_ALUNO'].nunique(),
        'CALOUROS_25/1': x[
            (x.W_TIPO_ENTRADA.isin(['Calouro']))
            &(x.W_PERIODO_LETIVO == '2025/1') 
        ]['ID_ALUNO'].nunique(),
        'CALOUROS_25/2': x[
            (x.W_TIPO_ENTRADA.isin(['Calouro']))
            &(x.W_PERIODO_LETIVO == '2025/2') 
        ]['ID_ALUNO'].nunique()
    }), include_groups=False).reset_index()


    # ## Calouros Evadidos

    # In[29]:


    df_registro_calouros_evadidos = df_registro_matriculas.loc[
        (df_matriculas_t.W_CATEGORIA_STATUS.isin(['Matriculado','Concluido','Evadido']))
        &(df_matriculas_t.W_PERIODO_LETIVO.isin(['2025/2']))
    ].groupby(['SKU','W_PERIODO_LETIVO','CURSO','W_EIXO','W_SITUAÇÃO','W_MODALIDADE','W_UNIDADE','TURNO']).apply(lambda x: pd.Series({
        'CALOUROS MATRICULADOS': x[
            (x.W_TIPO_ENTRADA.isin(['Calouro']))
        ]['ID_ALUNO'].nunique(),
        'CALOUROS EVADIDOS': x[
            (x.W_TIPO_ENTRADA.isin(['Evadido']))
            &(x.SEMESTRE == 1)
        ]['ID_ALUNO'].nunique()
    }), include_groups=False).reset_index().sort_values(['SKU','CURSO'])


    # ## Informações sobre polo e matriculas

    # In[30]:


    tb_report_matriculas_polos = df_matriculas_t.loc[
        (df_matriculas_t.W_CATEGORIA_STATUS.isin(['Matriculado']))&
        (df_matriculas_t.W_TIPO_ALUNO.isin(['Formando', 'Ingresso', 'Veterano','DP/ADAP']))&
        (df_matriculas_t.W_MODALIDADE == 'EaD')&
        (df_matriculas_t.W_PERIODO_LETIVO.isin(['2025/2']))
    ].groupby([
        'CODCAMPUS'
    ]).agg({
        'ID_ALUNO':'nunique'
    }).reset_index()


    # ## Reports Marketing - agpandas

    # In[31]:


    selecaoColunas = [
        'RA', 'NOME', 'EMAIL', 'SEMESTRE', 'TIPO_MATRICULA', 'STATUS', 'W_MODALIDADE', 'CURSO',
    ]

    tb_report_baseRematriculas_2026_1 = df_matriculas_t.loc[
        (df_matriculas_t.W_PERIODO_LETIVO.isin(['2026/1']))
        &(df_matriculas_t.W_TIPO_ENTRADA.isin(["Pendência de rematricula","Pendência de pagamento"]))
    ][selecaoColunas]


    # ## Temporario

    # In[32]:


    df_medicina_pendenciaFinanceira = df_matriculas_t.query('CODCURSO=="018" and W_PERIODO_LETIVO=="2025/2" and W_TIPO_ENTRADA=="Pendência de pagamento"')


    # In[33]:


    df_report_apoliceSeguro = df_matriculas_t.loc[
        (df_matriculas_t.W_CATEGORIA_STATUS.isin(['Matriculado','Concluido']))
        &(df_matriculas_t.W_TIPO_ALUNO.isin(['Formando', 'Ingresso', 'Veterano','DP/ADAP']))
        &(df_matriculas_t.W_PERIODO_LETIVO.isin(['2025/2']))
        &((df_matriculas_t.CODCURSO == 'ENF')&(df_matriculas_t.SEMESTRE >= 7)
        |(df_matriculas_t.CODCURSO == 'EST')&(df_matriculas_t.SEMESTRE == 5)
        |(df_matriculas_t.CODCURSO == 'FAR')&(df_matriculas_t.SEMESTRE >= 3)
        |(df_matriculas_t.CODCURSO == 'FISIO')&(df_matriculas_t.SEMESTRE >= 7)
        |(df_matriculas_t.CODCURSO == '018')&(df_matriculas_t.SEMESTRE >= 5)
        |(df_matriculas_t.CODCURSO == 'VET')&(df_matriculas_t.SEMESTRE >= 9)
        |(df_matriculas_t.CODCURSO == 'NUT')&(df_matriculas_t.SEMESTRE >= 7)
        |(df_matriculas_t.CODCURSO == 'PSI')&(df_matriculas_t.SEMESTRE >= 7)
        |(df_matriculas_t.CODCURSO == 'RAD')&(df_matriculas_t.SEMESTRE >= 5)
        )
    ].groupby([
        'RA','NOME','CPF','SEXO','DTNASCIMENTO','CODCURSO','CURSO','W_UNIDADE','TURNO','SEMESTRE','STATUS'
    ],as_index=False)[[]].first()


    # In[34]:


    df_projeçaoMatriculas = df_matriculas_t.copy()

    df_projeçaoMatriculas['SEMESTRE'] = df_projeçaoMatriculas.SEMESTRE + 1

    df_report_alunosContrapartida = df_projeçaoMatriculas.loc[
        (df_projeçaoMatriculas.W_CATEGORIA_STATUS.isin(['Matriculado','Concluido']))
        &(df_projeçaoMatriculas.W_TIPO_ALUNO.isin(['Formando', 'Ingresso', 'Veterano','DP/ADAP']))
        &(df_projeçaoMatriculas.W_PERIODO_LETIVO.isin(['2025/2']))
        &~(df_projeçaoMatriculas.SEMESTRE > df_projeçaoMatriculas.W_ULTIMO_SEMESTRE)
        &((df_projeçaoMatriculas.CODCURSO == 'ENF')&(df_projeçaoMatriculas.SEMESTRE >= 6)
        |(df_projeçaoMatriculas.CODCURSO == 'EST')&(df_projeçaoMatriculas.SEMESTRE == 4)
        |(df_projeçaoMatriculas.CODCURSO == 'FAR')&(df_projeçaoMatriculas.SEMESTRE >= 2)
        |(df_projeçaoMatriculas.CODCURSO == 'FISIO')&(df_projeçaoMatriculas.SEMESTRE >= 6)
        |(df_projeçaoMatriculas.CODCURSO == '018')&(df_projeçaoMatriculas.SEMESTRE >= 4)
        |(df_projeçaoMatriculas.CODCURSO == 'MEDV')&(df_projeçaoMatriculas.SEMESTRE >= 8)
        |(df_projeçaoMatriculas.CODCURSO == 'NUT')&(df_projeçaoMatriculas.SEMESTRE >= 6)
        |(df_projeçaoMatriculas.CODCURSO == 'PSI')&(df_projeçaoMatriculas.SEMESTRE >= 6)
        |(df_projeçaoMatriculas.CODCURSO == 'RAD')&(df_projeçaoMatriculas.SEMESTRE >= 4)
        )
    ]

    df_report_alunosContrapartida['CODCURSO'] = process.normalizar_codigos_curso(df_report_alunosContrapartida)
    df_report_alunosContrapartida['SKU'] = process.gerar_sku(df_report_alunosContrapartida)


    # ## Base compartilhada

    # <p> Base de comunicação para o marketing </p>

    # In[35]:


    df_report_comunicacao = df_matriculas_t.loc[
        (df_matriculas_t.W_CATEGORIA_STATUS == "Matriculado")
        &(df_matriculas_t.W_PERIODO_LETIVO == "2026/1")
        &(df_matriculas_t.W_TIPO_ENTRADA != "DP/ADAP")
    ][[
        'RA', 'NOME', 'EMAIL', 'CURSO', 'SEMESTRE',  'W_EIXO', 'W_MODALIDADE', 'W_UNIDADE', 'TURNO', 'W_TIPO_ALUNO', 'W_TIPO_ENTRADA', 'FORMA_INGRESSO', 'DTMATRICULA','DTNASCIMENTO'
    ]]

    df_report_comunicacao.drop_duplicates(subset=['RA','CURSO'], inplace=True)

    df_report_comunicacao['DTMATRICULA'] = pd.to_datetime(df_report_comunicacao['DTMATRICULA']).dt.normalize()

    cols = ['NOME', 'TURNO']
    df_report_comunicacao[cols] = df_report_comunicacao[cols].apply(lambda x: x.str.capitalize())

    df_report_comunicacao.rename(columns={
        'NOME':'Nome',
        'EMAIL':'E-mail',
        'CURSO':'Curso',
        'SEMESTRE':'Semestre',
        'W_EIXO':'Eixo',
        'W_MODALIDADE':'Modalidade',
        'W_UNIDADE':'Unidade',
        'TURNO':'Turno',
        'W_TIPO_ALUNO':'Tipo de Aluno',
        'W_TIPO_ENTRADA':'Tipo de Entrada',
        'FORMA_INGRESSO':'Forma de Ingresso',
        'DTMATRICULA':'Data de Matricula',
        'DTNASCIMENTO':'Data de Nascimento'
    }, inplace=True)


    # # Exportação de dados

    # ## Base completa

    # <p> Última atualização dos dados </p>

    # In[36]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares')
    nome_arquivo = 'df_matriculas_t.csv'
    df_matriculas_t.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                encoding='utf-8', index=False)

    sp_fam.salvar_dataframe(df_matriculas_t, '/1 - Central de Atividades/1 - Periodico/13 - Informações Gerenciais', 'df_matriculas_t.csv')

    nome_arquivo = 'df_report_apoliceSeguro.csv'
    df_report_apoliceSeguro.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                encoding='utf-8', index=False)

    nome_arquivo = 'df_datasEntrada_calouros_meta.csv'
    df_datasEntrada_calouros_meta.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                encoding='utf-8', index=False)

    # <p> Atualização diária da base de matricula </p>

    # In[37]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/registro_matriculas_diario')
    hoje = datetime.today().strftime('%d%m%Y')
    nome_arquivo = f'df_matriculas_{hoje}.csv'
    df_matriculas_t.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                encoding='utf-8', index=False)


    # declaração do mês de referencia do resgistro
    hoje = datetime.today()
    ontem = datetime.today() - timedelta(days=1)
    mes_registro = hoje.month if hoje.month == ontem.month else ontem.month
    ano_registro = hoje.year if hoje.year == ontem.year else ontem.year

    df_matriculas_mensal = df_matriculas_t.copy()

    df_matriculas_mensal['CODCURSO'] = process.normalizar_codigos_curso(df_matriculas_mensal)
    df_matriculas_mensal['SKU'] = process.gerar_sku(df_matriculas_mensal)

    filepath = Path('Z:/Informações Gerenciais/02-Restrito/Prd/export/matriculas_mensais')

    if mes_registro >= 10:
        nome_arquivo = f'df_matricula_{ano_registro}_{mes_registro}.csv'
    else:
        nome_arquivo = f'df_matricula_{ano_registro}_0{mes_registro}.csv'

    df_matriculas_mensal.to_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='utf-8', index=False)

    # ## Relatórios para dashboard

    # In[38]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares')
    nome_arquivo = 'tb_report_matriculas_v2.csv'
    df_matriculas_dashboard.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                encoding='utf-8', index=False)


    # ## Relatórios filtrados

    # ## Compartilhamento via SharePoint

    # In[40]:


    sp_fam.salvar_dataframe(tb_report_baseRematriculas_2026_1, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda', 'base_rematricula_2026_1.xlsx')


    # In[41]:


    sp_fam.salvar_dataframe(df_report_comunicacao, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda', 'base_comunicacao_2026_1.xlsx')


    # ## Relatórios personalizados

    # In[42]:


    filepath = Path(f'{diretorio}/02-Restrito/Dev/Export')
    nome_arquivo = 'tb_relatorio_calouros_evasao.xlsx'

    with pd.ExcelWriter(f'{filepath}/{nome_arquivo}', engine='xlsxwriter') as writer:
        df_registro_calouros_evadidos.to_excel(writer, sheet_name='calouros_x_evasao', index=False)
        df_registro_calouros.to_excel(writer, sheet_name='historico_calouros', index=False)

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