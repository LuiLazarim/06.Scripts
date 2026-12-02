#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[1]:


import pandas as pd
import numpy as np
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import calendar
import datetime
import os
import warnings

os.environ['CURL_CA_BUNDLE'] = ''

base_path = Path(__file__).resolve().parent.parent

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True) 


# # Configurações globais

# In[2]:


# Ocutação de oritentações do notebook
pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


# # Pré-processamento dos dados

# ## Importe de dados via Diretório

# ### Validador de endereço

# In[3]:


# Define os possíveis caminhos de rede para o diretório de "Informações Gerenciais".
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

# ### Informações de registro de utilização da plataforma Canvas e a relação de informações matriculares por RA

# In[4]:


ano = 2025


# In[5]:


colunas_padrao = [
    'RA','W_CATEGORIA_STATUS','W_TIPO_ALUNO','W_TIPO_ENTRADA','STATUS','W_PERIODO_LETIVO','W_MODALIDADE','CODCURSO','CURSO','SEMESTRE','W_UNIDADE','TURNO','DTMATRICULA'
]
colunas_opcionais = ['DTALTERACAO']


# In[6]:


def carregar_csv_dinamico(filepath, colunas_base, colunas_opcionais, args_leitura):
    colunas_tentativa = colunas_base + colunas_opcionais
    try:
        return pd.read_csv(filepath, **args_leitura, usecols=colunas_tentativa)
    except ValueError:
        try:
            return pd.read_csv(filepath, **args_leitura, usecols=colunas_base)
        except FileNotFoundError:
            return pd.DataFrame()
    except FileNotFoundError:
        return pd.DataFrame()

args_comuns_leitura = {
    'sep': ';', 
    'encoding': 'UTF-8', 
    'decimal': '.', 
    'low_memory': False
}

lista_dfs_concatenar = []

filepath_recente = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares')
nome_arquivo_recente = 'df_matriculas_t.csv'
filepath_completo_recente = f'{filepath_recente}/{nome_arquivo_recente}'

df_matriculas_recente = carregar_csv_dinamico(
    filepath_completo_recente, 
    colunas_padrao, 
    colunas_opcionais, 
    args_comuns_leitura
)

mes = datetime.date.today().month

if not df_matriculas_recente.empty:
    df_matriculas_historica = df_matriculas_recente.copy()
    df_matriculas_recente['IDLOG'] = pd.Timestamp(f'{ano}-{mes}-01').strftime("%Y-%m-%d")
    df_matriculas_recente = df_matriculas_recente[df_matriculas_recente.W_PERIODO_LETIVO.isin([f'{ano}/1', f'{ano}/2'])]
    lista_dfs_concatenar.append(df_matriculas_recente)

filepath_historico = Path(f'{diretorio}/02-Restrito/Prd/export/matriculas_mensais')
data_inicio_intervalo = pd.Timestamp(f'{ano}-01-01')
data_fim_intervalo = pd.Timestamp(f'{ano}-12-31')
lista_ano_mes = pd.date_range(start=data_inicio_intervalo, end=data_fim_intervalo, freq='MS').tolist()

for registro in lista_ano_mes:
    registro_ano_mes = registro.strftime("%Y-%m")
    nome_arquivo = f'df_matricula_{registro_ano_mes}.csv'
    filepath_completo = f'{filepath_historico}/{nome_arquivo}'
    
    df_matriculas_registro = carregar_csv_dinamico(
        filepath_completo, 
        colunas_padrao, 
        colunas_opcionais, 
        args_comuns_leitura
    )
    df_matriculas_registro = pd.concat([df_matriculas_registro,df_matriculas_historica],ignore_index=True)
    
    if df_matriculas_registro.empty:
        continue
        
    df_matriculas_registro['IDLOG'] = registro.strftime("%Y-%m-%d")
    
    df_matriculas_historica = df_matriculas_registro.loc[
        (df_matriculas_registro['W_CATEGORIA_STATUS'].isin(['Concluido', 'Matriculado', 'Evadido']))
    ]
    lista_dfs_concatenar.append(df_matriculas_historica)

if lista_dfs_concatenar:
    df_matriculas = pd.concat(lista_dfs_concatenar, ignore_index=True)
else:
    colunas_finais = colunas_padrao + colunas_opcionais + ['IDLOG']
    df_matriculas = pd.DataFrame(columns=colunas_finais)


# In[7]:


filepath = Path(f'{diretorio}/01-Publico/Canvas')
cols_to_use = ['user_id','created_at','updated_at','workflow_state','last_request_at','sis_user_id']
padrao_glob = f'pseudonyms_{ano}-??-??.csv'
arquivos_csv = sorted(filepath.glob(padrao_glob))

lista_de_dataframes = []

for arquivo_path in arquivos_csv:
    try:
        df_temp = pd.read_csv(arquivo_path, sep=',', encoding='UTF-8',
                              decimal='.', low_memory=False, usecols=cols_to_use)        
        idlog = pd.Timestamp(arquivo_path.stem.split('_')[1]).strftime("%Y-%m-01")
        df_temp['idLog'] = idlog
        
        lista_de_dataframes.append(df_temp)
        
    except FileNotFoundError:
        print(f"Arquivo não encontrado: {arquivo_path}")
        continue
    except Exception as e:
        print(f"Erro ao processar {arquivo_path}: {e}")
        continue

if lista_de_dataframes:
    df_canvas = pd.concat(lista_de_dataframes, ignore_index=True)
else:
    df_canvas = pd.DataFrame(columns = ['idLog'] + cols_to_use)


# # Dicionários e declaração de variáveis

# In[8]:


# Variavel global utilizada para indicar que alguma classificador não foi localizado, devendo ser investigado para incluir uma classificação.
verificador_erro = 'Não localizado'


# # Declaração de funções

# In[9]:


def ajustar_ra(row: dict, lista_ra_matriculas: list) -> str:
    """
    Ajusta o Registro Acadêmico (RA) de um aluno.

    Verifica se o RA possui 6 dígitos e se está presente na lista de matrículas válidas.
    Se o RA tiver 6 dígitos e não estiver na lista, adiciona o prefixo '00'.
    Caso contrário, retorna o RA original.

    Args:
        row (dict): Um dicionário contendo os dados do aluno, incluindo 'sis_user_id'.
        lista_ra_matriculas (list): Uma lista de RAs válidos da base de dados de matrículas.

    Returns:
        str: O RA ajustado ou o RA original.
    """
    # Obtém o RA do dicionário 'row'
    ra = row.get('sis_user_id')
    # Verifica se o RA existe e se é uma string (evita erro em caso de RA nulo)
    if ra and isinstance(ra, str):
        # Verifica se o comprimento da string do RA é igual a 6
        if len(ra) == 6:
            # Verifica se o RA está presente na lista de matrículas válidas
            if ra in lista_ra_matriculas:
                # Se o RA de 6 dígitos está na lista, retorna-o inalterado
                return ra
            else:
                # Se o RA de 6 dígitos NÃO está na lista, adiciona o prefixo '00'
                return f'00{ra}'
        else:
            # Se o RA não tem 6 dígitos, retorna-o inalterado
            return ra
    else:
        # Se o RA for nulo ou não for uma string, retorna-o inalterado
        return ra


# In[10]:


def normalizarCodcurso(row: dict) -> str:
    """
    Normaliza os códigos de curso, adicionando sufixos '_L' para Licenciatura e '_B' para Bacharelado,
    baseando-se na descrição da habilitação e no código do curso.

    Args:
        row (dict): Um dicionário contendo os dados do curso, esperado com chaves 'CODCURSO' e 'DESCRICAO'.

    Returns:
        str: O código do curso normalizado.
    """
    # Obtém o código do curso e a descrição da habilitação do dicionário, com valor padrão vazio se ausente.
    codcurso = row.get('CODCURSO','')
    habilitacao = row.get('DESCRICAO','')

    # Verifica se a habilitação é 'Licenciatura' para aplicar as regras de normalização específicas.
    if habilitacao == 'Licenciatura':
        # Adiciona '_L' a códigos de curso específicos para distinguir a licenciatura.
        if codcurso in ['EDF','E49']:
            return f'{codcurso}_L'
        # Corrige códigos de licenciatura já existentes para um formato padronizado.
        elif codcurso == 'E49_LIC':
            return 'E49_L'
        elif codcurso == 'EDF_LIC':
            return 'EDF_L'
        # Adiciona '_L' a outros códigos de curso específicos para licenciatura.
        elif codcurso == 'CBIO':
            return f'{codcurso}_L'
        elif codcurso == 'QUI':
            return f'{codcurso}_L'
        # Retorna o código do curso original se nenhuma regra de licenciatura se aplicar.
        else:
            return codcurso
    # Verifica se a habilitação é 'Bacharelado' para aplicar as regras de normalização específicas.
    elif habilitacao == 'Bacharelado':
        # Adiciona '_B' a códigos de curso específicos para distinguir o bacharelado.
        if codcurso in ['EDF','E49']:
            return f'{codcurso}_B'
        # Corrige códigos de bacharelado já existentes para um formato padronizado.
        elif codcurso == 'EDF_BACH':
            return 'EDF_B'
        # Adiciona '_B' a outros códigos de curso específicos para bacharelado.
        elif codcurso == 'CBIO':
            return f'{codcurso}_B'
        elif codcurso == 'QUI':
            return f'{codcurso}_B'
        # Retorna o código do curso original se nenhuma regra de bacharelado se aplicar.
        else:
            return codcurso
    # Retorna o código do curso original se a habilitação não for nem 'Licenciatura' nem 'Bacharelado'.
    else:
        return codcurso


# In[11]:


def gerar_sku(row: dict) -> str:
    """
    Gera um SKU (Stock Keeping Unit) único para um item com base em suas características.

    O SKU é construído combinando diferentes atributos da linha de dados,
    como unidade, turno, modalidade, código do curso e período letivo.
    A estrutura do SKU varia conforme a modalidade e a unidade.

    Args:
        row (dict): Um dicionário ou linha de DataFrame contendo os dados do item.
                    Espera-se que contenha as chaves 'W_UNIDADE', 'TURNO',
                    'W_MODALIDADE', 'CODCURSO' e 'W_PERIODO_LETIVO'.

    Returns:
        str: O SKU gerado para o item, ou None se as condições para geração
             de um SKU presencial específico não forem atendidas.
    """
    # Extrai os valores das chaves específicas da linha, com valor padrão e formatação.
    unidade = row.get('W_UNIDADE', '').upper()        # Unidade da instituição (ex: PAULISTA, MOOCA), convertida para maiúsculas.
    turno = row.get('TURNO', '')                      # Turno do curso (ex: MATUTINO, NOTURNO).
    modalidade = row.get('W_MODALIDADE', '')          # Modalidade do curso (ex: Presencial, EAD).
    codcurso = row.get('CODCURSO', '')                # Código identificador do curso.
    periodo = row.get('W_PERIODO_LETIVO', '')          # Período letivo (ex: 2025.1).

    # Verifica se a modalidade é 'Presencial'.
    if modalidade == 'Presencial':
        # Se a modalidade for 'Presencial', verifica a unidade.
        if unidade in ['PAULISTA', 'MOOCA']:
            # Para unidades 'PAULISTA' ou 'MOOCA' na modalidade presencial,
            # o SKU é formatado como 'CODCURSO-UNIDADE-TURNO-PERIODO'.
            return f'{codcurso}-{unidade}-{turno}'
    else:
        # Se a modalidade não for 'Presencial' (ou seja, presumivelmente 'EAD' ou outra),
        # o SKU é formatado de forma simplificada como 'CODCURSO-EaD-PERIODO'.
        return f'{codcurso}-EaD'
    # Retorna None se a modalidade for 'Presencial' mas a unidade não for 'PAULISTA' ou 'MOOCA'.
    return None


# # Processamento dos dados

# In[12]:


df_matriculas_t = df_matriculas.copy()
df_matriculas_t['SKU'] = df_matriculas_t.apply(gerar_sku, axis=1)
df_matriculas_t['CODCURSO'] = df_matriculas_t.apply(normalizarCodcurso, axis=1)
df_log_matricula = df_matriculas_t.query("W_CATEGORIA_STATUS.isin(['Concluido', 'Matriculado', 'Evadido', 'Ingressante', 'Outros'])").sort_values(['W_PERIODO_LETIVO','IDLOG'], ascending = False)[['IDLOG'] + colunas_padrao + colunas_opcionais + ['SKU']]


# In[13]:


condicao_status = [
    df_log_matricula.W_CATEGORIA_STATUS == 'Matriculado',
    df_log_matricula.W_CATEGORIA_STATUS != 'Matriculado',
]
data_status = [
    df_log_matricula.DTMATRICULA,
    df_log_matricula.DTALTERACAO
]

df_log_matricula['DTSTATUS'] = np.select(condicao_status, data_status, default = df_log_matricula.DTMATRICULA)
df_log_matricula.drop(columns=['DTMATRICULA','DTALTERACAO'], inplace=True)

df_log_matricula.rename(columns={
    'IDLOG':'idLog',
    'RA':'sis_user_id',
    'W_CATEGORIA_STATUS':'status', 
    'W_PERIODO_LETIVO':'ultPeriodoLetivo', 
    'W_TIPO_ALUNO':'tipoAluno',
    'W_TIPO_ENTRADA':'tipoEntrada',
    'STATUS':'statusRM',
    'DTSTATUS':'dtStatus',
    'SKU':'sku', 
    'W_MODALIDADE':'modalidade',
    'CODCURSO':'codcurso', 
    'CURSO':'curso', 
    'SEMESTRE':'semestre', 
    'W_UNIDADE':'campus', 
    'TURNO':'turno'
}, inplace=True)

df_log_matricula = df_log_matricula.astype({
    'semestre':'Int64',
    'idLog':'datetime64[ns]',
    'dtStatus':'datetime64[ns]'
})


# In[14]:


df_log_matricula = df_log_matricula.sort_values(['idLog','ultPeriodoLetivo','dtStatus'], ascending=False)


# In[15]:


df_log_matricula = df_log_matricula.drop_duplicates(subset={'idLog','sis_user_id'})


# In[16]:


def _transformar_idnum(s: pd.Series) -> pd.Series:
    s_str = s.astype(str)
    condicao = (s_str.str.startswith('0') | s_str.str.startswith('2')) & (~s_str.str.contains('_', na=False))
    idNum = pd.to_numeric(s.where(condicao), errors='coerce')
    return idNum

def classificar_sis_user_id(df: pd.DataFrame, base_matriculas: pd.DataFrame, ano: int) -> pd.Series:
    
    periodos_recentes = base_matriculas.ultPeriodoLetivo.sort_values(ascending=False).unique()[:3].tolist()
    
    base_matriculas_historico = base_matriculas[
        ~base_matriculas['ultPeriodoLetivo'].isin(periodos_recentes)
    ]
    base_matriculas_recente = base_matriculas[
        base_matriculas['ultPeriodoLetivo'].isin(periodos_recentes)
    ]

    data_inicio_intervalo = pd.Timestamp(f'{ano}-01-01')
    data_fim_intervalo = pd.Timestamp(f'{ano}-12-31')
    
    lista_idlog = pd.date_range(
        start=data_inicio_intervalo, end=data_fim_intervalo, freq='MS'
    ).strftime("%Y-%m-01").tolist()

    classificacao = [
        "Aluno regular",
        "Aluno evadido",
        "Ex-Aluno",
        "Usuário Instructure",
        "Usuário interno",
        "Colaborador",
        "Outros"
    ]

    resultados_mensais = []
    
    for log in lista_idlog:
        base_matriculas_historico['idLog'] == log
        
        base_matriculas_mes = pd.concat([
            base_matriculas_historico, 
            base_matriculas_recente[base_matriculas_recente['idLog'] == log]
        ])

        sis_user_id_series = df[df['idLog'] == log]['sis_user_id']
        
        if sis_user_id_series.empty:
            continue
            
        idNum_temp = _transformar_idnum(sis_user_id_series)
        
        status_col = base_matriculas_mes['status']
        entrada_col = base_matriculas_mes['tipoEntrada']
        statusRM_col = base_matriculas_mes['statusRM']
        periodoLetivo_col = base_matriculas_mes['ultPeriodoLetivo']
        ra_col = base_matriculas_mes['sis_user_id']
        
        alunos_matriculados = set(ra_col[status_col == "Matriculado"]) | ((set(ra_col[entrada_col == "DP/ADAP"])|set(ra_col[status_col.str.contains("Concluido|Evadido", regex=True)])) & set(ra_col[periodoLetivo_col.isin([f'{ano}/1',f'{ano}/2'])])) | set(ra_col[statusRM_col.isin(['Apto para Colação de Grau','Inapto para Colação de Grau','Concluinte DP/ADAP'])])
        alunos_concluidos = set(ra_col[status_col == "Concluido"]) & set(ra_col[~periodoLetivo_col.isin([f'{ano}/1',f'{ano}/2'])])
        alunos_evadidos = set(ra_col[status_col == "Evadido"]) & set(ra_col[~periodoLetivo_col.isin([f'{ano}/1',f'{ano}/2'])])

        padrao = r'^[a-zA-Zà-úÀ-ÚçÇ]+\.[a-zA-Zà-úÀ-ÚçÇ]+(?:@.*)?$'
    
        condicoes = [
            sis_user_id_series.isin(alunos_matriculados),
            sis_user_id_series.isin(alunos_evadidos),
            sis_user_id_series.isin(alunos_concluidos),
            sis_user_id_series.str.contains("instructure.com|instructurecom", regex=True, na=False) | sis_user_id_series.isin(['3','5']),
            sis_user_id_series.str.contains("mec.|suporte|token.", regex=True, na=False),
            idNum_temp.between(50000, 59999, inclusive='both')|sis_user_id_series.str.contains(padrao, regex=True, na=False),
            sis_user_id_series.notna()
        ]
    
        resultado_array_mes = np.select(condicoes, classificacao, default="Desconhecido")
        
        resultados_mensais.append(
            pd.Series(resultado_array_mes, index=sis_user_id_series.index)
        )
        
    if not resultados_mensais:
        return pd.Series(index=df.index, name="tipoUsuario", dtype=object)

    resultado_series = pd.concat(resultados_mensais, names="tipoUsuario")
    resultado_series = resultado_series.reindex(df.index)

    return resultado_series


# In[17]:


# Copia o dataframe importado
df_canvas_t = df_canvas.copy()

# Sobrepõe o valor da coluna data por uma data válida pela manipulação de string
df_canvas_t.created_at = pd.to_datetime(df_canvas_t.created_at.str.slice(0,10))
df_canvas_t.updated_at = pd.to_datetime(df_canvas_t.updated_at.str.slice(0,10))
df_canvas_t.last_request_at = pd.to_datetime(df_canvas_t.last_request_at.str.slice(0,10))

df_canvas_t = df_canvas_t.astype({
    'idLog':'datetime64[ns]',
    'user_id':'str'
})

df_canvas_t = df_canvas_t.sort_values(['idLog', 'last_request_at'])

df_canvas_t = df_canvas_t.drop_duplicates(subset={'idLog','user_id','last_request_at'})

df_mapa = df_canvas_t[['user_id', 'sis_user_id']].dropna().drop_duplicates(subset='user_id')
mapper = df_mapa.set_index('user_id')['sis_user_id']
df_canvas_t['sis_user_id'] = df_canvas_t['sis_user_id'].fillna(df_canvas_t['user_id'].map(mapper))

df_canvas_t['tipoUsuario'] = classificar_sis_user_id(df_canvas_t, df_log_matricula, ano)

vDiffMeses = (ano - df_canvas_t['last_request_at'].dt.year) * 12 + (df_canvas_t['idLog'].dt.month - df_canvas_t['last_request_at'].dt.month)
vDiffDias = (df_canvas_t['idLog'] - df_canvas_t['last_request_at'].fillna(df_canvas_t['idLog'])).dt.days
mesLog = df_canvas_t['idLog'].dt.month 
hoje = datetime.date.today()
ultDia = int(hoje.strftime('%d'))
ultMes = int(hoje.strftime('%m'))
ultimo_dia_int = calendar.monthrange(hoje.year, hoje.month)[1]
saldo_dias = ultimo_dia_int - ultDia
condicoes = [
    (vDiffMeses == 0) | ((mesLog == ultMes) & (vDiffMeses == 1) & (vDiffDias > 0) & (vDiffDias <= saldo_dias)),
    (vDiffMeses == 1),
    (vDiffMeses == 2),
    (vDiffMeses == 3),
    (vDiffMeses > 3),
    df_canvas_t['last_request_at'].isna()
]
intervalo = [
    "01.< 30 dias",
    "02.30-60 dias",
    "03.60-90 dias",
    "04.90-120 dias",
    "05.> 120 dias",
    "06.Sem acesso"
]
df_canvas_t['intervaloAcesso'] = np.select(condicoes, intervalo, default="07.Outros")

df_canvas_t = df_canvas_t[[
    'idLog','user_id', 'created_at', 'updated_at', 'workflow_state', 'last_request_at', 'intervaloAcesso', 'sis_user_id', 'tipoUsuario'
]].sort_values(['idLog','intervaloAcesso'])


# # Report

# In[18]:


agg_functions = {
    'created_at':'max',
    'updated_at':'max',
    'last_request_at': ['max', 'count'],
    'intervaloAcesso': 'first'
}

cols_group = [
    'idLog', 'user_id', 'sis_user_id', 'workflow_state', 'tipoUsuario'
]

df_logAcesso = df_canvas_t.groupby(cols_group, dropna=False).agg(agg_functions)

df_logAcesso.columns = [
    'created_at',
    'updated_at',
    'last_request_at',
    'count_request',
    'intervaloAcesso'
]

df_logAcesso = df_logAcesso.reset_index()

df_logAcesso = df_logAcesso.drop_duplicates(subset=['idLog','user_id']).dropna(subset=['sis_user_id','last_request_at'])


# In[19]:


df_aluno = df_log_matricula.drop_duplicates(subset=['sis_user_id']).drop(columns=['idLog'])


# In[20]:


dIntervaloAcesso = df_canvas_t[['intervaloAcesso']].drop_duplicates().reset_index(drop=True)
dIntervaloAcesso.intervaloAcesso = dIntervaloAcesso.intervaloAcesso.str[3:]
dIntervaloAcesso = dIntervaloAcesso.reset_index()


# # Exportação de dados

# In[21]:


filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares/canvas')
nome_arquivo = 'dIntervaloAcesso.csv'
dIntervaloAcesso.to_csv(f'{filepath}/{nome_arquivo}', sep=';', decimal =',', encoding='utf-8', index=False)
nome_arquivo = 'fLogAcesso.csv'
df_logAcesso.to_csv(f'{filepath}/{nome_arquivo}', sep=';', decimal =',', encoding='utf-8', index=False)
nome_arquivo = 'dAluno.csv'
df_aluno.to_csv(f'{filepath}/{nome_arquivo}', sep=';', decimal =',', encoding='utf-8', index=False)
