#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[ ]:


import pandas as pd
import numpy as np
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import warnings

os.environ['CURL_CA_BUNDLE'] = ''

base_path = Path(__file__).resolve().parent.parent

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True)

# # Configurações globais

# In[ ]:


pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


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

if not username:
    print(f"Erro: arquivo não foi encontrato ou a variável DB_USER está vazia.")
elif not all([server, database, username, password]):
    raise ValueError("Faltam variáveis de ambiente. Verifique o arquivo .env")
else:
    try:
        conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}"
        )
    except Exception as e:
        print(f"Erro ao conectar no banco: {e}")


# ### Query para import

# In[ ]:
ano = 2026

query_pagamentos = f"""
SELECT * FROM OPENQUERY ([{database}],
	'SELECT DISTINCT 
		SALUNO.RA,
		FLAN.CODCFO,
		PPESSOA.NOME,
		SPLETIVO.CODPERLET,
		SCURSO.CODCURSO,
		SCURSO.NOME AS [CURSO],
		SCONTRATO.CODCONTRATO,
		SCONTRATO.STATUS AS [CONTRATO_CANCELADO],
		SCONTRATO.TIPOCONTRATO,
		SPARCELA.PARCELA,
		SPARCELA.IDPARCELA,
		SPARCELA.DTVENCIMENTO,
		SPARCELA.TIPOPARCELA,
		SPARCELA.DTCOMPETENCIA,
		SPARCELA.ORIGEM,
		SPARCELA.VALOR AS [VALOR_ORIGINAL],
		SSERVICO.CODSERVICO,
		SSERVICO.NOME AS [DESCRICAO_SERVICO],
		FLAN.IDLAN AS [IDLANCAMENTO],
		FLANBAIXA.IDBAIXA,
		CASE
			WHEN FLAN.STATUSLAN = 0 THEN ''EM ABERTO''
			WHEN FLAN.STATUSLAN = 1 THEN ''BAIXADO''
			WHEN FLAN.STATUSLAN = 2 THEN ''CANCELADO''
			WHEN FLAN.STATUSLAN = 3 THEN ''BAIXADO POR ACORDO''
			WHEN FLAN.STATUSLAN = 4 THEN ''BAIXADO PARCIALMENTE''
			ELSE ''LANÇAMENTO FUTURO''
		END AS [STATUS_LCTO],
		SCONTRATO.CODPLANOPGTO,
		TABELAPRECO.VALORD9,
		TFORMAPAGTO.DESCFORMAPAGTO AS [FORMA_PAGAMENTO],
		FLANBAIXA.VALORBAIXA,
		--FLANBAIXA.VALOROP4 AS [VALOR_BOLSA_CONDICIONAL],
		
		FLANBAIXA.VALOROP7 AS [VALOR_BOLSA],
		FLANBAIXA.VALOROP8 AS [VALOR_DESCONTO_CONCEDIDO],

		FLANBAIXA.VALORJUROS AS [VALOR_JUROS],
		FLANBAIXA.VALORMULTA AS [VALOR_MULTA],
		--FLANBAIXA.VALORDESCONTO AS [VALOR_DESCONTO],
		FLANBAIXA.VALORDESCONTOACORDO AS [VALOR_DESCONTO_POR_ACORDO],
		FLANBAIXA.VALORDESCONTOPONTUAL AS [VALOR_DESCONTO_ANTECIPACAO],
		FLANBAIXA.VALORDEVOLUCAO AS [VALOR_DEVOLUCAO],
		FLANBAIXA.VALORJUROSACORDO AS [VALOR_JUROS_ACORDO],

		SCONTRATO.CODFILIAL,
		SSTATUS.DESCRICAO AS [MATRICULA],
		FLAN.DATABAIXA AS [DATA_BAIXA]
        
	FROM SALUNO (NOLOCK)
		LEFT JOIN PPESSOA (NOLOCK)
			ON SALUNO.CODPESSOA = PPESSOA.CODIGO
		LEFT JOIN SCONTRATO (NOLOCK)
			ON SALUNO.RA = SCONTRATO.RA
				AND SALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA
		LEFT JOIN SPARCELA (NOLOCK)
			ON SCONTRATO.RA = SPARCELA.RA
				AND SCONTRATO.CODCONTRATO = SPARCELA.CODCONTRATO
				AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET
				AND SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA
		LEFT JOIN SLAN (NOLOCK)
			ON SPARCELA.IDPARCELA = SLAN.IDPARCELA
				AND SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA
		LEFT JOIN FLAN (NOLOCK)
			ON SLAN.IDLAN = FLAN.IDLAN
				AND FLAN.CODCOLIGADA = SLAN.CODCOLIGADA	
		LEFT JOIN FCFO (NOLOCK)
			ON FLAN.CODCFO = FCFO.CODCFO
				AND FCFO.CODCOLIGADA = FLAN.CODCOLCFO
		LEFT JOIN SMATRICPL (NOLOCK)
			ON SCONTRATO.IDPERLET = SMATRICPL.IDPERLET
				AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL
				AND SCONTRATO.RA = SMATRICPL.RA
				AND SMATRICPL.CODCOLIGADA = SCONTRATO.CODCOLIGADA
		LEFT JOIN SSTATUS (NOLOCK)
			ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA
				AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS
		LEFT JOIN SHABILITACAOFILIAL (NOLOCK)
			ON SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
				AND SHABILITACAOFILIAL.CODCOLIGADA = SMATRICPL.CODCOLIGADA
		LEFT JOIN SCURSO (NOLOCK)
			ON SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
				AND SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
		LEFT JOIN FTDO (NOLOCK)
			ON FLAN.CODTDO = FTDO.CODTDO
				AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA
		LEFT JOIN SPLETIVO (NOLOCK)
			ON SMATRICPL.IDPERLET = SPLETIVO.IDPERLET
				AND SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
		INNER JOIN SSERVICO (NOLOCK)
			ON SPARCELA.CODSERVICO = SSERVICO.CODSERVICO
		LEFT JOIN FLANBAIXA (NOLOCK)
			ON FLANBAIXA.IDLAN = FLAN.IDLAN
				AND FLANBAIXA.CODCOLIGADA = FLAN.CODCOLIGADA
		LEFT JOIN TFORMAPAGTO (NOLOCK)
			ON FLANBAIXA.IDFORMAPAGTO = TFORMAPAGTO.IDFORMAPAGTO
				AND FLANBAIXA.CODCOLIGADA = TFORMAPAGTO.CODCOLIGADA
				AND FLANBAIXA.IDFORMAPAGTO = TFORMAPAGTO.IDFORMAPAGTO
		LEFT JOIN ZMDCMPSPARC01 TABELAPRECO (NOLOCK)
			ON SCONTRATO.CODPLANOPGTO = TABELAPRECO.CODPLANOPGTO
				AND TABELAPRECO.CODSERVIÇO = SPARCELA.CODSERVICO
				AND TABELAPRECO.CODPARCELA = SPARCELA.PARCELA
				AND TABELAPRECO.ID = SCONTRATO.IDPERLET

	WHERE 
		(SPLETIVO.CODPERLET like ''%{ano-1}%''
		OR SPLETIVO.CODPERLET like ''%{ano}%'')

	ORDER BY SALUNO.RA, SCONTRATO.CODCONTRATO, SPARCELA.PARCELA
')
"""


# In[ ]:


query_desconto_bolsas = f"""
SELECT * FROM OPENQUERY ([{database}],
	'SELECT DISTINCT 
        SCURSO.NOME AS ''CURSO'',
		SCURSO.CODCURSO,
		SPLETIVO.CODPERLET,
		SALUNO.RA,
		SCONTRATO.CODCONTRATO,
		SCONTRATO.STATUS AS ''CONTRATO_CANCELADO'',
		SCONTRATO.TIPOCONTRATO,
		SPARCELA.PARCELA,
		SPARCELA.IDPARCELA,
		SPARCELA.TIPOPARCELA,
		SSERVICO.CODSERVICO,
		SSERVICO.NOME AS ''DESCRICAO_SERVICO'',
		SBOLSAALUNO.CODBOLSA,
		SBOLSA.NOME AS DESCRICAO_DESCONTO_BOLSA,
		SBOLSAALUNO.DESCONTO AS ''DESCONTO_BOLSA'',
		SBOLSAALUNO.TIPODESC AS ''TIPO_DESCONTO_BOLSA'',
		SBOLSAALUNO.ORDEMBOLSA AS ''ORDEM_BOLSA''
	FROM SALUNO (NOLOCK)
		LEFT JOIN PPESSOA (NOLOCK)
			ON SALUNO.CODPESSOA = PPESSOA.CODIGO
		LEFT JOIN SCONTRATO (NOLOCK)
			ON SALUNO.RA = SCONTRATO.RA
				AND SALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA
		LEFT JOIN SPARCELA (NOLOCK)
			ON SCONTRATO.RA = SPARCELA.RA
				AND SCONTRATO.CODCONTRATO = SPARCELA.CODCONTRATO
				AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET
				AND SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA
		LEFT JOIN SMATRICPL (NOLOCK)
			ON SCONTRATO.IDPERLET = SMATRICPL.IDPERLET
				AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL
				AND SCONTRATO.RA = SMATRICPL.RA
				AND SMATRICPL.CODCOLIGADA = SCONTRATO.CODCOLIGADA
		LEFT JOIN SSTATUS (NOLOCK)
			ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA
				AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS
		LEFT JOIN SHABILITACAOFILIAL (NOLOCK)
			ON SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
				AND SHABILITACAOFILIAL.CODCOLIGADA = SMATRICPL.CODCOLIGADA
		LEFT JOIN SCURSO (NOLOCK)
			ON SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
				AND SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
		LEFT JOIN SPLETIVO (NOLOCK)
			ON SMATRICPL.IDPERLET = SPLETIVO.IDPERLET
				AND SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
		INNER JOIN SSERVICO (NOLOCK)
			ON SPARCELA.CODSERVICO = SSERVICO.CODSERVICO
		LEFT JOIN SBOLSAALUNO (NOLOCK)
			ON SPARCELA.RA = SBOLSAALUNO.RA
				AND SBOLSAALUNO.CODCONTRATO = SPARCELA.CODCONTRATO
				AND SBOLSAALUNO.IDPERLET = SPARCELA.IDPERLET
				AND SPARCELA.CODCOLIGADA = SBOLSAALUNO.CODCOLIGADA
				AND SPARCELA.CODSERVICO = SBOLSAALUNO.CODSERVICO
				AND SPARCELA.PARCELA BETWEEN SBOLSAALUNO.PARCELAINICIAL AND SBOLSAALUNO.PARCELAFINAL
		LEFT JOIN SBOLSA (NOLOCK)
			ON SBOLSA.CODBOLSA=SBOLSAALUNO.CODBOLSA
	WHERE 
		SBOLSAALUNO.CODBOLSA IS NOT NULL
		AND (SPLETIVO.CODPERLET like ''%{ano-1}%''
		OR SPLETIVO.CODPERLET like ''%{ano}%'')
	ORDER BY SALUNO.RA, SCONTRATO.CODCONTRATO, SPARCELA.PARCELA
')
"""


# ### Importe de dados via SQL server

# In[ ]:


# Executa a consulta e armazene o resultado em um DataFrame de pagamentos
df_pagamentos = pd.read_sql(query_pagamentos, conn)


# In[ ]:


# Executa a consulta e armazene o resultado em um DataFrame de planos de pagamento
df_desconto_bolsas = pd.read_sql(query_desconto_bolsas, conn)


# In[ ]:


# Feche a conexão com SQL server
conn.close()


# # Importe de dataframes

# In[ ]:


# In[ ]:


# Import alternativo da base de dados de pagamentos
exec_temp_pagamentos = """
filepath = Path(f'{diretorio}/02-Restrito/Prd/import/')
nome_arquivo = 'tb_pagamentos.csv'
df_pagamentos = pd.read_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='UTF-8',
                           decimal='.', low_memory=False,
                            parse_dates=['DTVENCIMENTO','DTCOMPETENCIA','DATA_BAIXA'],
                            dtype={'IDLANCAMENTO':'str', 'IDBAIXA':'str', 'CODSERVICO':'str', 'CODCONTRATO':'str', 'IDPARCELA':'str'})
# import de base de dados dos descontos aplicados aos pagamentos , caso seja necessário realizar via diretório
nome_arquivo = 'tb_bolsas_descontos.csv'
df_desconto_bolsas = pd.read_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='UTF-8',
                           decimal='.', low_memory=False,
                            dtype={'CODCONTRATO':'str', 'IDPARCELA':'str'})
"""
#exec(exec_temp_pagamentos)


# In[ ]:


# importa a base de dados de refernecia sobre os cursos
filepath = Path(f'{diretorio}/02-Restrito/Prd/import/')
nome_arquivo = 'tb_cursos.xlsx'
df_cursos = pd.read_excel(f'{filepath}/{nome_arquivo}', sheet_name='cursos')
df_cursos.drop(columns=['CURSO','W_MODALIDADE'], inplace=True)


# In[ ]:


# importa a base de dados matriculares após pré-processamento (vide script de processamentoDados_matricula.py)
filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações matriculares')

nome_arquivo = 'df_matriculas_t.csv'
df_matriculas_t = pd.read_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='UTF-8',
                            decimal='.', low_memory=False,
                            parse_dates=['DTINGRESSO', 'DTMATRICULA', 'DTASSINATURA'],
                            dtype={'CODCONTRATO':'str', 'CODCAMPUS':'str'})


# # Dicionários e declaração de variáveis

# In[ ]:


# alterações de nomenclaturas
dict_unidade = {
    1:'Paulista',
    51:'Mooca'
}

# normalização de nomemclaturas do tipo de matricula
dict_norm_tipoMatricula = {
    'Rematricula':'Rematrícula',
    'Matricula':'Matrícula',
    'Entrada 2':'Matrícula',
    'Retoma de Vínculo':'Retomada de Vínculo',
    'Em trancamento - 6 meses':'Trancamento'
}
# normalização de nomemclaturas da descrição do curso
dict_norm_descição = {
    '.':'Bacharelado'
}
# Normalização de nomenclatura dos turnos
dict_norm_turno = {
    'VESPERTINO I':'VESPERTINO'
}

# determinação de filtros de periodo letivo
semestre_vigente = '2025/2'
semestre_futuro = '2026/1'
semestre_calculo_futuro = [semestre_vigente,semestre_futuro]

# Variavel usada para localizar se algum STATUS da função não foi classficado conforme determinado na função
verificador_error = 'Não encontrado'


# # Funções globais

# ### Funções para manipulação dos dados

# In[ ]:


def gerar_modalidade (codperlet):
    # referência pelo padrão do primeiro termo das expressções da coluna CODPERLET
    # se iniciada com número, retorna como curso presncial
    if codperlet == '2':
        return 'Presencial'
    # se iniciada com a letra E, retorna como curso EaD
    elif codperlet == 'E':
        return 'EaD'
    # se iniciada com a letra P, retorna como curso de pós-graduação
    elif codperlet == 'P':
        return 'Pós-graduação'
    # se iniciada com a letra S, retorna como curso semi-digital
    elif codperlet in ['S','M']:
        return 'Semi-digital'
    # conferencia, não deve haver esse retorno.
    else:
        return verificador_error


# In[ ]:


# Função de normalização dos códigos de cursos aplicados para curso com distinção de Licenciatura e Bacharelado
def normalizar_codcurso (row):
    # Parâmetros observados para normalização
    codcurso = row.get('CODCURSO')
    habilitacao = row.get('DESCRICAO')
    # Normalização para distinção dos cursos de licenciatura
    if habilitacao == 'Licenciatura':
        if codcurso in ['EDF','E49']:
            return f'{codcurso}_L'
        elif codcurso == 'E49_LIC':
            return 'E49_L'
        elif codcurso == 'EDF_LIC':
            return 'EDF_L'
        elif codcurso == 'CBIO':
            return f'{codcurso}_L'
        elif codcurso == 'QUI':
            return f'{codcurso}_L'
        else:
            return codcurso
    # Normalização para distinção dos cursos de bacharelado
    elif habilitacao == 'Bacharelado':
        if codcurso in ['EDF','E49']:
            return f'{codcurso}_B'
        elif codcurso == 'EDF_BACH':
            return 'EDF_B'
        elif codcurso == 'CBIO':
            return f'{codcurso}_B'
        elif codcurso == 'QUI':
            return f'{codcurso}_B'
        else:
            return codcurso
    else:
        return codcurso


# In[ ]:


# Define uma função chamada 'criando_sku' que recebe uma linha (presumivelmente uma linha de DataFrame ou dicionário)
def gerar_sku (row):
    # Extrai os valores das chaves específicas da linha
    unidade = row.get('W_UNIDADE').upper()      # Unidade da instituição (ex: Paulista, Mooca)
    turno = row.get('TURNO')                    # Turno do curso (ex: MATUTINO, NOTURNO)
    modalidade = row.get('W_MODALIDADE')        # Modalidade do curso (ex: PESENCIAL, EAD)
    codcurso = row.get('CODCURSO')              # Código identificador do curso
    periodo = row.get('W_PERIODO_LETIVO')       # Período letivo (ex: 2025.1)

    # Verifica se a modalidade é presencial
    if modalidade == 'Presencial':
        # Se a unidade for 'Paulista', monta o SKU com a estrutura específica
        if unidade in ['PAULISTA', 'MOOCA']:
            return f'{codcurso}-{unidade}-{turno}-{periodo}'
    else:
        # Se a modalidade não for presencial (ou seja, EaD), monta o SKU com estrutura simplificada
        return f'{codcurso}-EaD-{periodo}'
    return None


# ### Funções para classificação dos dados

# #### Classificadores de informações matriculares

# In[ ]:


# Estabelece os critérios classificar o enquadramento do aluno em um storytelling
def gerar_tipoAluno (row):
    # declaração de variaveis
    semestre = row.get('SEMESTRE')
    ult_semestre = row.get('W_ULTIMO_SEMESTRE')
    matricula = row.get('TIPO_MATRICULA')
    status = row.get('STATUS')
    status_categoria = row.get('W_CATEGORIA_STATUS')
    try:
        # referente a solicitações que geram duplicidades de registro
        if matricula in ['DP/ADAP', 'DP', 'ADAP'] or status == 'Concluinte DP/ADAP':
            return 'DP/ADAP'
        # valor negativo de saida do registro a qualquer semestre
        elif matricula == 'Trancamento' or status_categoria == 'Evadido':
            return 'Evadido'
        # valor negativo de saida do registro do aluno no último semestre
        elif semestre >= ult_semestre and not matricula in ['Matrícula','Retomada de Vínculo']:
            return 'Formando'
        # valor positivo de entrada no registro no primeiro semestre
        elif semestre == 1 or matricula in ['Matrícula','Retomada de Vínculo']:
            return 'Ingresso'
        # valor positivo de entrada no registro em qualquer semestre além do primeiro
        elif semestre > 1 or matricula == 'Rematrícula':
            return 'Veterano'
        # conferencia, não deve haver esse retorno.
        else:
            return verificador_error
    except IndexError:
        return verificador_error


# In[ ]:


# Estabelece os critérios para classificar o enquadramento da entrada do aluno de acordo com um storytelling
def gerar_tipoEntrada(row):
    # Declaração de variáveis: obtém valores dos campos do dicionário `row`
    semestre = row.get('SEMESTRE')  # Semestre atual do aluno
    ult_semestre = row.get('W_ULTIMO_SEMESTRE')  # Último semestre esperado para conclusão do curso
    matricula = row.get('TIPO_MATRICULA')  # Tipo de matrícula do aluno
    status = row.get('STATUS')  # Status do aluno na instituição
    status_categoria = row.get('W_CATEGORIA_STATUS')  # Categoria do status acadêmico do aluno
    tipoaluno = row.get('W_TIPO_ALUNO')  # Tipo do aluno (Ingresso, Veterano, etc.)
    forma_entrada = row.get('FORMA_INGRESSO')  # Forma como o aluno ingressou na instituição
    curso = row.get('CODCURSO')  # Código do curso

    # Árvore de decisão para classificação do tipo de entrada do aluno
    try:
        # Caso o aluno esteja em dependência ou adaptação
        if matricula in ['DP/ADAP', 'DP', 'ADAP'] or status == 'Concluinte DP/ADAP':
            return 'DP/ADAP'
        
        # Caso o aluno tenha trancado o curso ou esteja evadido
        elif matricula == 'Trancamento' or status_categoria == 'Evadido':
            return 'Evadido'
        
        # Caso o status do aluno seja pendente de pagamento
        elif status_categoria == 'Pendente':
            return 'Pendência de pagamento'
        
        # Caso o aluno ingressante esteja pendente de rematrícula
        elif status_categoria == 'Ingressante' and tipoaluno in ['Veterano', 'Formando']:
            return 'Pendência de rematricula'
        
        # Caso o aluno ingressante esteja pendente de matrícula inicial
        elif status_categoria == 'Ingressante' and tipoaluno == 'Ingresso':
            return 'Pendência de matricula'
        
        # Caso o aluno tenha se matriculado e não esteja no primeiro semestre
        elif matricula == 'Matrícula' and semestre > 1:
            if forma_entrada == 'Portador de Diploma' and curso != '018':  # Se portador de diploma e não seja do curso específico
                return 'Portador de diploma'
            else:
                return 'Transferido'
        
        # Caso o aluno tenha retomado vínculo com a instituição
        elif matricula == 'Retomada de Vínculo':
            return 'Retomada de vínculo'
        
        # Caso o aluno esteja no último semestre previsto para a conclusão
        elif semestre >= ult_semestre:
            if status == 'Inapto para Colação de Grau':  # Se ainda não pode colar grau
                return 'A concluir'
            else:
                return 'Concluente'
        
        # Caso o aluno esteja no primeiro semestre
        elif semestre == 1:
            return 'Calouro'
        
        # Para alunos veteranos em diferentes fases do curso
        elif semestre > 1:
            if ult_semestre == 12:
                if semestre > ult_semestre - 6:
                    return 'Veterano Avançado'
                elif semestre <= ult_semestre - 8:
                    return 'Veterano Iniciante'
                else:
                    return 'Veterano Intermediário'
            elif ult_semestre == 10:
                if semestre > ult_semestre - 4:
                    return 'Veterano Avançado'
                elif semestre <= ult_semestre - 6:
                    return 'Veterano Iniciante'
                else:
                    return 'Veterano Intermediário'
            elif ult_semestre == 8:
                if semestre > ult_semestre - 3:
                    return 'Veterano Avançado'
                elif semestre <= ult_semestre - 5:
                    return 'Veterano Iniciante'
                else:
                    return 'Veterano Intermediário'
            elif ult_semestre == 7:
                if semestre > ult_semestre - 3:
                    return 'Veterano Avançado'
                elif semestre <= ult_semestre - 4:
                    return 'Veterano Iniciante'
                else:
                    return 'Veterano Intermediário'
            elif ult_semestre == 6:
                if semestre > ult_semestre - 2:
                    return 'Veterano Avançado'
                elif semestre <= ult_semestre - 3:
                    return 'Veterano Iniciante'
                else:
                    return 'Veterano Intermediário'
            elif ult_semestre == 5:
                if semestre > ult_semestre - 2:
                    return 'Veterano Avançado'
                elif semestre <= ult_semestre - 3:
                    return 'Veterano Iniciante'
                else:
                    return 'Veterano Intermediário'
            else:
                return 'Veterano'
        
        # Se não entrar em nenhum dos critérios acima, retorna erro de verificação
        else:
            return verificador_error
    except IndexError:
        return verificador_error  # Captura exceção se houver problema com os índices


# #### Classificadores de informações de pagamento

# In[ ]:


# Função de classificação dos tipos de pagamentos por agrupados das descrições de pagamento
def classificar_pagamentos(row):
    # Define o qual a descrição de pagamento a ser classficicado a coluna DESCRICAO_SERVIÇO tem o nome alterado para DESCRICAO_PAGAMENTO
    tipo_pagamento = row.get('DESCRICAO_PAGAMENTO')
    # Agrupa em lista as descrições de pagamento a depender da regra de negócio   
    acordos = ['Acordos','Acordo', 'Acordos - Ao pagar primeira Parcela','Antec. Financ. Bradesco',
        'EAD - Acordos','Parcela Compensado','Acordo Judicial','EAD - Acordo', 'SEMI - Acordo', 'Acordo Pós-Graduação', 
        'Rec. Dif. e/ou Aditam. FIES não efetuado','EAD - UC - Unidade Curricular', 
        'Acordos Extra Judicial','SEMI - Acordos', 'Acordo - FIES (FNDE)', 
        'Acordo - FIES (Aluno)','Antec. Financ. Santander','Aditamento FIES não efetuado']
    mensalidades = ['Antecipação de Matricula','EAD - Antecipação de Matrícula','EAD - Antecipação de Mensalidade','EAD - Mensalidade',
        'Mensalidade','Mensalidade Medicina','Pós Graduação','SEMI - Antecipação de Matrícula',
        'SEMI - Mensalidade','SEMI - Antecipação de Mensalidade','Antecipação de Mensalidade',
        'Antecipação de Matrícula Pós Graduação','EAD - Antecipação de Matricula',
        'SEMI - Antecipação de Matricula','Antecipação de Matricula Pós-Graduação',
        'Mensalidade Pós-Graduação','Antecipação de Parcelas', 'Antecipação Mensalidade Fevereiro/21',
        'SEMIPRES - Antecipação de Matrícula', 'SEMIPRES - Mensalidade', 'SEMIPRES - Antecipação de Mensalidade']
    pendencias = ['Antecipação Matrícula DP/ADAP','SEMI - Antecipação Matrícula Adaptação',
        'EAD - Antecipação Matrícula DP/ADAP','PÓS - Antecipação Matrícula DP/ADAP',
        'SEMI - Antecipação Matrícula DP/ADAP','Antecipação Matrícula DP','Parcela Compensado - ECOMMERCE',
        'Antecipação de matrícula DP / ADAP - disciplina on','Antecipação Matricula Adaptação',
        'SEMI - Antecipação Matrícula DP','PÓS - Antecipação Matrícula DP', 'PÓS - Pendencia Acadêmica',
        'Antecipação de matrícula DP / ADAP - disciplina online','PÓS - Antecipação Matrícula Adaptação',
        'EAD - Antecipação Matrícula Adaptação', 'EAD - Antecipação Matrícula DP']
    taxas = ['Dependência de Disciplina','Taxas Educacionais','Carteira Estudantil \x96 2ª via',
        'Colação de Grau Extraordinária (antes ou após a da','Transferência de Modalidade/Unidade', 'Aproveitamento de Estudos',
        'Declaração', 'Troca de Turno', 'Troca de Curso e ou CORE','Colação de Grau Extraordinária',
        'Transferência de Campus/Turno/Curso','Mudança de Curso e ou CORE','Certidão de Colação de Grau - 2ª via', 'Diploma 2º via',
        'Transferência de Pólo - EAD', 'Conteúdo Programatico','Carteira Estudantil - 2ª via',
        'Carteria Estudantil - 2º via', 'Diploma 2º Via', 'Diploma 2ª via','Certificado de Conclusão Pós-Graduação - 2ª via',
        'Transferência de Curso - Pós', 'EAD - UC Unidade Curricular','Transferência de Campus/Turno',
        'Colação de Grau Extraordinária (antes ou após a data da Col)','Certidão de Colação de Grau - 2ª via ',
        'Carteira Estudantil – 2ª via', 'Mudança de Curso', 'Transferência (Campus/Turno/Curso/Modalidade)']
    # Árvore de classficação de acordo com a lista de descrição de serviços
    if tipo_pagamento in acordos:
        return 'ACORDO'
    elif tipo_pagamento in mensalidades:
        return 'MENSALIDADE'
    elif tipo_pagamento in pendencias:
        return 'PENDENCIA DICIPLINAR'
    elif tipo_pagamento in taxas:
        return 'TAXAS'
    else:
        return verificador_error


# In[ ]:


# Localiza o qual o tipo de bolsa esta associado ao lançamento
def localizar_tipoBolsa(row):
    # Define o qual a descrição do serviço a ser classficicado
    tipo_bolsa = row.get('DESCRICAO_DESCONTO_BOLSA')
    desconto = row.get('DESCONTO_BOLSA')
    # Agrupa em lista as descrições da bolsa a depender da regra de negócio 
    bolsa_aluno = ['BOLSA FAM 100%', 'CONTRAPARTIDA FAM', 'CONVÊNIO CREFISA','PROUNI',
                  'Desconto Aluno Escola da Família','IFOOD - EMPRESA','Vestibular FAM 100%']
    bolsa_colaborador = ['FAM - CONVENÇÃO COLETIVA','FAM - PARENTE COLABORADOR','FAM - PARENTE COLABORADOR ']
    # Árvore de classficação de acordo com a lista de descrição da bolsa
    if tipo_bolsa in bolsa_colaborador:
        return 'BOLSA COLABORADOR'
    elif (tipo_bolsa in bolsa_aluno and desconto == 100):
        return 'BOLSA ALUNO'
    else:
        return 'PAGANTEMENTO REGULAR'


# ### Funções de calculo

# In[ ]:


def calcular_totalDesconto(row):
    # Obtém o tipo de desconto da bolsa ('P' para percentual, 'V' para valores)
    parcela = row.get('TIPO_DESCONTO_BOLSA')
    # Obtém a lista de descontos aplicáveis
    lista = row.get('DESCONTO_BOLSA')

    if parcela == 'P':  # Se o desconto for percentual
        if np.prod(lista) == 100:
            return 100  # Se a multiplicação de todos os elementos da lista for 100, retorna 100 diretamente
        else:
            # Ajusta os valores percentuais para representar os descontos acumulados corretamente
            lista = [(100 - x) / 100 for x in lista]
            return np.prod(lista)  # Retorna o produto dos descontos aplicados

    elif parcela == 'V':  # Se o desconto for um valor fixo
        return np.sum(lista)  # Retorna a soma dos valores da lista

    # Se 'TIPO_DESCONTO_BOLSA' não for 'P' ou 'V', a função retorna None implicitamente


# In[ ]:


def calcular_descontoAplicado(valor, desconto):
    # Verifica se existe um dicionário de desconto
    if desconto != None:
        desconto_P = desconto.get('P')  # Obtém o desconto percentual, se existir
        desconto_V = desconto.get('V')  # Obtém o desconto em valor fixo, se existir

        # Se o desconto percentual for 100%, retorna 0, pois o valor total é descontado
        if desconto_P == 100:
            return 0
        # Se houver tanto desconto percentual quanto em valor fixo, aplica ambos
        elif desconto_P != None and desconto_V != None:
            resultado = (valor - (valor * (1 - desconto_P))) - desconto_V
            return resultado
        # Se houver apenas desconto percentual, aplica sobre o valor
        elif desconto_P != None and desconto_V == None:
            resultado = valor - (valor * (1 - desconto_P))
            return resultado
        # Se houver apenas desconto em valor fixo, subtrai diretamente do valor
        elif desconto_P == None and desconto_V != None:
            resultado = valor - desconto_V
            return resultado
        # Se não houver descontos aplicáveis, retorna o valor original
        else:
            return valor
    else:    
        return valor  # Caso o desconto seja None, retorna o valor original

def calcular_valorApagar(row, dicionario_descontos):
    
    lancamento = row.get('STATUS_LCTO')  # Obtém o status do lançamento
    semestre_letivo = row.get('W_PERIODO_LETIVO')  # Obtém o periodo letivo
    status = row.get('W_CATEGORIA_STATUS')  # Obtém a categoria de status do aluno
    status_contrato = row.get('CONTRATO_CANCELADO')  # Verifica se o contrato foi cancelado
    valor_baixa = row.get('VALORBAIXA')  # Obtém o valor baixado
    descricao_pagamento = row.get('DESCRICAO_PAGAMENTO')  # Obtém a descrição do pagamento
    tipobolsa = row.get('W_TIPO_BOLSA')  # Obtém o tipo de bolsa do aluno
    
    id_bolsa = row.get('ID_BOLSA')  # Obtém o ID da bolsa do aluno
    valor_original = row.get('VALOR_ORIGINAL')  # Obtém o valor original do pagamento
    descontos = dicionario_descontos.get(id_bolsa)  # Obtém os descontos aplicáveis a partir do dicionário
    
    # Lista de descrições de pagamento que indicam antecipação de matrícula
    pagamento_matricula = ['Antecipação de Matricula', 'EAD - Antecipação de Matricula', 'SEMI - Antecipação de Matricula']

    # Se o lançamento estiver baixado e houver um valor de baixa, retorna esse valor
    if lancamento == 'BAIXADO' and valor_baixa > 0:
        return valor_baixa
    # Se o aluno estiver em situação de evasão, movimentação ou tiver o contrato cancelado, o valor a pagar é 0
    elif ((lancamento in ['LANÇAMENTO FUTURO','EM ABERTO'] and status == 'Evadido') or
        (lancamento in ['LANÇAMENTO FUTURO','EM ABERTO'] and status == 'Movimentação' and status_contrato == 'S') or
        (lancamento in ['LANÇAMENTO FUTURO','EM ABERTO'] and status_contrato == 'S') or 
        tipobolsa == 'BOLSA COLABORADOR' or 
        tipobolsa == 'BOLSA ALUNO' or
        descricao_pagamento in pagamento_matricula
       ):
        return 0
    # Se o lançamento for futuro ou em aberto e o semestre letivo estiver na lista de cálculo futuro, aplica o desconto
    elif (lancamento == 'LANÇAMENTO FUTURO' or lancamento == 'EM ABERTO') and semestre_letivo in semestre_calculo_futuro:
        return calcular_descontoAplicado(valor_original, descontos)
    else:
        return valor_baixa  # Caso contrário, retorna o valor baixado


# In[ ]:


def ajustar_valorDesconto(row):
    # Obtém o valor do desconto
    desconto = row.get('W_TOTAL_DESCONTO')
    # Obtém o valor do lançamento (valor a pagar)
    lancamento = row.get('W_VALORAPAGAR')
    # Obtém o valor original do item
    valororiginal = row.get('VALOR_ORIGINAL')
    # Obtém o tipo de bolsa aplicada
    tipobolsa = row.get('W_TIPO_BOLSA')

    # Se o tipo de bolsa for 'BOLSA COLABORADOR' ou 'BOLSA ALUNO', ou se o desconto for 100%, retorna 1
    if tipobolsa in ['BOLSA COLABORADOR', 'BOLSA ALUNO'] or desconto == 100:
        return 1
    # Se o desconto for negativo, retorna 0
    elif desconto < 0:
        return 0
    # Se houver um lançamento, calcula o ajuste baseado no valor original
    elif lancamento > 0:
        ajuste = 1 - (lancamento / valororiginal)
        # Se o ajuste for negativo, retorna 0
        if ajuste < 0:
            return 0
        else:
            return ajuste
    # Se houver um desconto positivo, retorna o valor do desconto como ajuste
    elif desconto > 0:
        ajuste = desconto
        return ajuste
    # Caso nenhuma das condições anteriores seja atendida, retorna 0
    else:
        return 0


# # Processamento dos dados

# ## Processamento dos dados de bolsas e desconto

# In[ ]:


# Faz uma cópia do DataFrame original para evitar alterações indesejadas
df_desconto_bolsas_t = df_desconto_bolsas.copy()


# In[ ]:


# Substitui valores NaN na coluna ORDEM_BOLSA por 1
df_desconto_bolsas_t.ORDEM_BOLSA.fillna(1, inplace=True)


# In[ ]:


# Converte os tipos das colunas para garantir consistência nos dados
df_desconto_bolsas_t = df_desconto_bolsas_t.astype({
    'CODCONTRATO': 'str',  # Código do contrato como string
    'IDPARCELA': 'str',  # Identificação da parcela como string
    'DESCONTO_BOLSA': 'float64',  # Valor do desconto como número decimal
    'ORDEM_BOLSA': 'int64'  # Ordem da bolsa como inteiro
})


# In[ ]:


# Aplica a função localizar_tipoBolsa para determinar o tipo da bolsa
df_desconto_bolsas_t['W_TIPO_BOLSA'] = df_desconto_bolsas_t.apply(localizar_tipoBolsa, axis=1)


# In[ ]:


# Cria uma chave única para cada bolsa, combinando RA, CODCONTRATO e IDPARCELA
df_desconto_bolsas_t['ID_BOLSA'] = \
    df_desconto_bolsas_t.RA + \
    df_desconto_bolsas_t.CODCONTRATO + \
    df_desconto_bolsas_t.IDPARCELA


# In[ ]:


# Agrupa os descontos por ID_BOLSA, W_TIPO_BOLSA e TIPO_DESCONTO_BOLSA e armazena como lista
df_descontos_calculados = df_desconto_bolsas_t.sort_values('ORDEM_BOLSA').groupby(
    ['ID_BOLSA', 'W_TIPO_BOLSA', 'TIPO_DESCONTO_BOLSA']
)['DESCONTO_BOLSA'].apply(list).reset_index()


# In[ ]:


# Aplica a função calcular_totalDesconto para obter o valor total do desconto
df_descontos_calculados['W_TOTAL_DESCONTO'] = df_descontos_calculados.apply(calcular_totalDesconto, axis=1)


# In[ ]:


# Remove a coluna DESCONTO_BOLSA após o cálculo do total
df_descontos_calculados.drop(columns={'DESCONTO_BOLSA'}, inplace=True)


# In[ ]:


# Obtém o primeiro valor do desconto para cada combinação de ID_BOLSA e TIPO_DESCONTO_BOLSA
list_descontos = df_descontos_calculados.groupby([
    'ID_BOLSA', 'TIPO_DESCONTO_BOLSA'
], as_index=False)['W_TOTAL_DESCONTO'].first()


# In[ ]:


# Cria um dicionário para armazenar os descontos organizados por ID_BOLSA
dict_descontos = {}
for bolsa_id, grupo in list_descontos.groupby('ID_BOLSA'):
    # Para cada grupo de ID_BOLSA, armazena o TIPO_DESCONTO_BOLSA e o valor correspondente do desconto
    dict_descontos[bolsa_id] = {row['TIPO_DESCONTO_BOLSA']: row['W_TOTAL_DESCONTO'] for _, row in grupo.iterrows()}


# ## Processamento dos dados de pagamento

# #### Gerar os dataframes de informações matriculares

# In[ ]:


# Faz uma cópia do DataFrame df_matriculas_t para preservar os dados originais
df_historico_matricula = df_matriculas_t.copy()

# Cria um identificador único para o histórico do aluno concatenando diferentes campos
df_historico_matricula['ID_HISTORICO_ALUNO'] = \
    df_historico_matricula.RA+\
    df_historico_matricula.CODCURSO+\
    df_historico_matricula.W_PERIODO_LETIVO+\
    df_historico_matricula.CODCONTRATO

# Remove as linhas onde CODCONTRATO é nulo para garantir que apenas dados completos sejam mantidos
df_historico_matricula.dropna(subset=['CODCONTRATO'], inplace=True)

# Seleciona apenas as colunas relevantes para o DataFrame df_historico_matricula
df_historico_matricula = df_historico_matricula[
    ['ID_HISTORICO_ALUNO','SEMESTRE','TURNO','STATUS','W_TIPO_ALUNO','W_TIPO_ENTRADA','W_CATEGORIA_STATUS',
     'TIPO_MATRICULA','DESCRICAO', 'DTINGRESSO','DTMATRICULA','DTASSINATURA']]

# Ordena os dados pelo identificador do aluno e pelo semestre para manter a organização
df_historico_matricula.sort_values(['ID_HISTORICO_ALUNO','SEMESTRE'], inplace=True)


# In[ ]:


# Seleciona apenas as colunas 'ID_ALUNO' e 'W_PERIODO_LETIVO' do dataframe original 'df_matriculas_t'
df_historico_calouros = df_matriculas_t[['ID_ALUNO','W_PERIODO_LETIVO']]

# Renomeia a coluna 'W_PERIODO_LETIVO' para 'W_PERIODO_INGRESSO', indicando o período de ingresso do aluno
df_historico_calouros.rename(columns={'W_PERIODO_LETIVO':'W_PERIODO_INGRESSO'}, inplace=True)

# Ordena os dados pelo período de ingresso dos alunos, garantindo que o primeiro período apareça primeiro
# Remove duplicatas, mantendo apenas o primeiro registro de cada aluno com base no 'ID_ALUNO'
# Reseta o índice para manter a organização do dataframe após as transformações
df_historico_calouros = df_historico_calouros.sort_values([
    'W_PERIODO_INGRESSO'
]).drop_duplicates('ID_ALUNO').reset_index(drop=True)


# #### Tratamento dos dados de pagamento

# In[ ]:


# Criando uma cópia do DataFrame original para evitar modificar os dados originais
df_pagamentos_t = df_pagamentos.copy()


# In[ ]:


# Removendo linhas onde a coluna 'DESCRICAO_SERVICO' possui valores nulos
df_pagamentos_t.dropna(subset=['DESCRICAO_SERVICO'], inplace=True)

# Excluindo as colunas 'CODPLANOPGTO' e 'CODSERVICO' que não são necessárias
df_pagamentos_t = df_pagamentos_t.drop(columns=['CODPLANOPGTO', 'CODSERVICO'])


# In[ ]:


# Filtrando apenas registros onde 'STATUS_LCTO' não seja 'CANCELADO'
df_pagamentos_t = df_pagamentos_t.loc[df_pagamentos_t['STATUS_LCTO'] != 'CANCELADO']


# In[ ]:


# Criando a coluna 'W_MODALIDADE' com base no primeiro caractere de 'CODPERLET' aplicando a função 'gerar_modalidade'
df_pagamentos_t['W_MODALIDADE'] = df_pagamentos_t['CODPERLET'].str.slice(0, 1).apply(gerar_modalidade)

# Removendo caracteres indesejados da coluna 'CODPERLET'
df_pagamentos_t['CODPERLET'] = df_pagamentos_t['CODPERLET'].str.strip('.IC.CPESM ')

# Substituindo valores de 'CODFILIAL' de acordo com o dicionário 'dict_unidade'
df_pagamentos_t['CODFILIAL'] = df_pagamentos_t['CODFILIAL'].replace(dict_unidade)


# In[ ]:


# Criando identificadores únicos para alunos e seus históricos
df_pagamentos_t['ID_ALUNO'] = df_pagamentos_t.RA + df_pagamentos_t.CODCURSO
df_pagamentos_t['ID_HISTORICO_ALUNO'] = df_pagamentos_t.RA + df_pagamentos_t.CODCURSO + df_pagamentos_t.CODPERLET + df_pagamentos_t.CODCONTRATO
df_pagamentos_t['ID_BOLSA'] = df_pagamentos_t.RA + df_pagamentos_t.CODCONTRATO + df_pagamentos_t.IDPARCELA.astype('str')


# In[ ]:


# Realizando junções (merge) entre diferentes DataFrames para enriquecer os dados
df_pagamentos_t = df_pagamentos_t.merge(df_cursos, on='CODCURSO', how='left')
df_pagamentos_t = df_pagamentos_t.merge(df_historico_matricula, on='ID_HISTORICO_ALUNO', how='inner')
df_pagamentos_t = df_pagamentos_t.merge(df_historico_calouros, on='ID_ALUNO', how='inner')
df_pagamentos_t = df_pagamentos_t.merge(df_descontos_calculados, on='ID_BOLSA', how='left') 


# In[ ]:


# Agrupando os dados por 'ID_BOLSA' e mantendo apenas o primeiro registro de cada grupo
#df_pagamentos_t = df_pagamentos_t.groupby('ID_BOLSA', as_index=False).first()


# In[ ]:


# Renomeando colunas para padronizar nomenclatura
df_pagamentos_t = df_pagamentos_t.rename(columns={
    'CODPERLET': 'W_PERIODO_LETIVO',
    'CODFILIAL': 'W_UNIDADE',
    'EIXO': 'W_EIXO',
    'SITUAÇÃO': 'W_SITUAÇÃO',
    'ULTIMO_SEMESTRE': 'W_ULTIMO_SEMESTRE',
    'DESCRICAO_SERVICO': 'DESCRICAO_PAGAMENTO'
})


# In[ ]:


# Classificando pagamentos com base na função 'classificar_pagamentos'
df_pagamentos_t['W_CATEGORIA_PAGAMENTO'] = df_pagamentos_t.apply(classificar_pagamentos, axis=1)

# Normalizando códigos de curso através da função 'normalizar_codcurso'
df_pagamentos_t['CODCURSO'] = df_pagamentos_t.apply(normalizar_codcurso, axis=1)

# Gerando identificadores SKU usando a função 'gerar_sku'
df_pagamentos_t['SKU'] = df_pagamentos_t.apply(gerar_sku, axis=1)

# Calculando o valor a pagar considerando descontos
df_pagamentos_t['W_VALORAPAGAR'] = df_pagamentos_t.apply(lambda x: calcular_valorApagar(x, dict_descontos), axis=1)

# Ajustando valores de desconto
df_pagamentos_t['W_TOTAL_DESCONTO'] = df_pagamentos_t.apply(ajustar_valorDesconto, axis=1)


# In[ ]:


# Identificando contratos de antecipação de parcelas
lista_contratos_antecipacao = df_pagamentos_t.loc[df_pagamentos_t.DESCRICAO_PAGAMENTO == 'Antecipação de Parcelas']['CODCONTRATO'].values

# Ajustando valores a pagar para lançamentos futuros de antecipação de parcelas
df_pagamentos_t.loc[
    (df_pagamentos_t.CODCONTRATO.isin(lista_contratos_antecipacao)) &
    (df_pagamentos_t.STATUS_LCTO == 'LANÇAMENTO FUTURO'),
    'W_VALORAPAGAR'
] = df_pagamentos_t.loc[
    (df_pagamentos_t.CODCONTRATO.isin(lista_contratos_antecipacao)) &
    (df_pagamentos_t.STATUS_LCTO == 'LANÇAMENTO FUTURO'),
    'W_VALORAPAGAR'
].replace({value_to_replace: 0 for value_to_replace in df_pagamentos_t['W_VALORAPAGAR'].unique()})


# In[ ]:


# Preenchendo valores nulos com valores padrão
df_pagamentos_t.fillna({
    'REF_LANCAMENTO': 0,
    'VALORBAIXA': 0,
    'FORMA_PAGAMENTO': '-',
    'W_TIPO_BOLSA': '-',
    'TIPO_DESCONTO_BOLSA': '-',
    'W_TOTAL_DESCONTO': 0,
    'CODCFO': '-',  
}, inplace=True)


# In[ ]:


# Selecionando apenas as colunas necessárias para a saída final
df_pagamentos_t = df_pagamentos_t[[
    'ID_ALUNO', 'RA', 'CODCFO', 'NOME', 'DTINGRESSO', 'DTMATRICULA', 'W_PERIODO_INGRESSO', 'W_PERIODO_LETIVO', 
    'W_UNIDADE', 'TURNO', 'SEMESTRE', 'W_ULTIMO_SEMESTRE', 'W_CATEGORIA_STATUS', 'W_TIPO_ALUNO', 'W_TIPO_ENTRADA', 'STATUS', 'TIPO_MATRICULA',
    'CODCURSO', 'W_EIXO', 'W_MODALIDADE', 'CURSO', 'DESCRICAO', 'W_SITUAÇÃO', 
    'W_CATEGORIA_PAGAMENTO', 'CODCONTRATO', 'DTASSINATURA', 'CONTRATO_CANCELADO', 'TIPOCONTRATO', 
    'DESCRICAO_PAGAMENTO', 'STATUS_LCTO', 'IDPARCELA', 'IDBAIXA', 'PARCELA', 
    'VALOR_ORIGINAL', 'W_TOTAL_DESCONTO', 'W_VALORAPAGAR', 'VALORBAIXA', 'FORMA_PAGAMENTO',
    'W_TIPO_BOLSA', 'TIPO_DESCONTO_BOLSA', 
    'TIPOPARCELA', 'DTCOMPETENCIA', 'DTVENCIMENTO', 'DATA_BAIXA', 'ID_BOLSA',
    'SKU'
]]


# # Reports

# ### Relatório de pagamentos

# In[ ]:


tb_report_pagamentos = df_pagamentos_t.loc[
    ## Filtros referente ao cenário financeiro
    # Filtro para incluir apenas pagamentos referentes a mensalidades
    (df_pagamentos_t.W_CATEGORIA_PAGAMENTO=='MENSALIDADE')
    # Exclui lançamentos futuros, a menos que estejam em um período letivo específico
    &(~(df_pagamentos_t.STATUS_LCTO=='LANÇAMENTO FUTURO')|(df_pagamentos_t.W_PERIODO_LETIVO.isin(semestre_calculo_futuro)))
    # Considera apenas lançamentos que foram baixados ou que ainda estão como lançamentos futuros
    &(df_pagamentos_t.STATUS_LCTO.isin(['BAIXADO','LANÇAMENTO FUTURO']))
    # Filtra apenas contratos do tipo "P"
    &(df_pagamentos_t.TIPOCONTRATO=='P')
    # Exclui contratos que foram cancelados
    &(df_pagamentos_t.CONTRATO_CANCELADO=='N')
    ## Filtro referente ao cenário matricular
    # Filtro para incluir apenas determinados tipos de alunos
    &(df_pagamentos_t.W_TIPO_ALUNO.isin(['Ingresso','Calouro','Veterano', 'Formando']))
    # Exclui alunos da modalidade de pós-graduação
    &(df_pagamentos_t.W_MODALIDADE!='Pós-graduação')
]


# ### Relatório da forma de pagamento

# In[ ]:


tb_report_formaPagmaento = df_pagamentos_t.query(
    # Filtra os pagamentos referentes a alunos que ingressaram no período 2025/1
    'W_PERIODO_INGRESSO == "2025/1" and FORMA_PAGAMENTO != "-"'
).groupby(
    # Agrupa os dados pela forma de pagamento
    ['FORMA_PAGAMENTO'], as_index=False
).agg(
    {
        # Calcula a quantidade de pagamentos e o valor total baixado
        'VALORBAIXA': ['count', 'sum']
    }
)


# ### Relatório de ticket médio

# In[ ]:

tb_report_pagamentos_g = tb_report_pagamentos.groupby(
    ['ID_ALUNO','W_PERIODO_LETIVO','W_TIPO_ALUNO','W_TIPO_ENTRADA','SKU','CODCURSO','CURSO','W_EIXO','W_MODALIDADE','W_UNIDADE','TURNO','DESCRICAO','IDPARCELA']
, as_index=False).agg({
    'W_VALORAPAGAR':'sum',
    'W_TOTAL_DESCONTO':'mean'
})

def metricas_pagamentos(x):
    # Removendo outliers de 'W_VALORAPAGAR' usando IQR
    Q1 = x['W_VALORAPAGAR'].quantile(0.25)
    Q3 = x['W_VALORAPAGAR'].quantile(0.75)
    IQR = Q3 - Q1
    limite_inferior = Q1 - 1.5 * IQR
    limite_superior = Q3 + 1.5 * IQR
    
    # Criando uma série filtrada para o cálculo do ticket médio
    valores_limpos = x['W_VALORAPAGAR'][
        (x['W_VALORAPAGAR'] > limite_inferior) & (x['W_VALORAPAGAR'] < limite_superior)
    ]
    
    return pd.Series({
        # TICKET_MÉDIO com uma série de 'valores_limpos'
        'TICKET_MÉDIO': valores_limpos.mean(),
        'DP': valores_limpos.std(),
        'MIN': valores_limpos.min(),
        'MAX': valores_limpos.max(),
        'TICKET_MÉDIO_CALOURO': x[
            (x['W_TIPO_ENTRADA'] == 'Calouro')
            &(x['W_VALORAPAGAR'].isin(valores_limpos))
        ]['W_VALORAPAGAR'].mean(),
        'TICKET_MÉDIO_VETERANO': x[
            ((x['W_TIPO_ALUNO'] == 'Veterano')|(x['W_TIPO_ALUNO'] == 'Formando'))
            &(x['W_VALORAPAGAR'].isin(valores_limpos))
        ]['W_VALORAPAGAR'].mean(),
        'DESCONTO_MÉDIO': x['W_TOTAL_DESCONTO'].median()
    })
# filtro utilizado para analise estatistica da receita de mensalidade
df_report_tickemedio = tb_report_pagamentos_g.groupby([
    'SKU','CODCURSO','CURSO','W_EIXO','W_MODALIDADE','W_UNIDADE','TURNO','DESCRICAO'
]).apply(metricas_pagamentos, include_groups=False).reset_index()

#df_report_tickemedio = df_report_tickemedio[['SKU', 'CODCURSO', 'CURSO', 'W_EIXO', 'W_MODALIDADE', 'W_UNIDADE', 'TURNO', 'DESCRICAO', 'TICKET_MÉDIO']]


# # Exportação de dados

# In[ ]:


# Define o caminho do diretório onde os arquivos CSV serão salvos
filepath = Path(f'{diretorio}/02-Restrito/Dev/Informações financeiras')
# Define o nome do primeiro arquivo CSV
nome_arquivo = 'df_pagamentos_t.csv'
# Salva o DataFrame df_pagamentos_t no caminho especificado com separador ';', codificação 'utf-8' e sem índice
df_pagamentos_t.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                       encoding='utf-8', index=False)
# Define o nome do segundo arquivo CSV
nome_arquivo = 'df_desconto_bolsas.csv'
# Salva o DataFrame df_desconto_bolsas no caminho especificado com separador ';', codificação 'utf-8' e sem índice
df_desconto_bolsas.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                                       encoding='utf-8', index=False)

# Define o caminho do diretório onde os arquivos CSV serão salvos
filepath = Path(f'{diretorio}/02-Restrito/Dev/Export')

# Define o nome do segundo arquivo CSV
nome_arquivo = 'df_report_ticketmedio.csv'
# Salva o DataFrame df_report_ticketmedio no caminho especificado com separador ';', codificação 'utf-8' e sem índice
df_report_tickemedio.to_csv(f'{filepath}/{nome_arquivo}', sep=';', 
                               encoding='utf-8', index=False)


# # Conferência da integridade

# In[ ]:


# Obtém as colunas que contêm pelo menos um valor igual a verificador_error
list_erro_columns = df_pagamentos_t.loc[:, (df_pagamentos_t == verificador_error).any()].columns

# Cria um DataFrame contendo apenas as colunas identificadas como tendo erro
df_erro_columns = pd.DataFrame({'Classificação com erro': list_erro_columns})

# Filtra as linhas do DataFrame original onde pelo menos uma célula contém o verificador_error
df_erro_registro = df_pagamentos_t.loc[df_pagamentos_t.isin([verificador_error]).any(axis=1)][
    [
        'ID_ALUNO',  # Identificação do aluno
        'W_PERIODO_LETIVO',  # Período letivo do pagamento
        'SEMESTRE',  # Semestre correspondente
        'W_ULTIMO_SEMESTRE',  # Último semestre registrado
        'STATUS',  # Status atual da matrícula ou pagamento
        'TIPO_MATRICULA',  # Tipo de matrícula do aluno
        'DESCRICAO_PAGAMENTO',  # Descrição do pagamento realizado
        'W_CATEGORIA_STATUS',  # Categoria do status do aluno
        'W_TIPO_ALUNO',  # Tipo de aluno (regular, especial, etc.)
        'W_TIPO_ENTRADA'  # Tipo de entrada do aluno na instituição
    ]
]


# In[ ]:

# ================================================================================================================ #
print('{:=<{}}'.format("",100))

titulo = " CONFERÊNCIA DA INTEGRIDADE DOS DADOS DE PAGAMENTO "
print("\n{:=^{}}".format(titulo, 100))

sub_titulo = ' Informações do DataFrame de pagamentos após tratamento '
print("\n{:-^{}}\n".format(sub_titulo, 100))
df_pagamentos_t.info(show_counts=True)

sub_titulo = ' Visão geral de erros encontrados '
print("\n{:-^{}}".format(sub_titulo, 100))
if df_erro_columns.empty:
    msg_semErro = ' NÃO HÁ ERROS '
    print("\n{:*^{}}".format(msg_semErro, 50))
else:
    msg_Erro = ' ERRO LOCALIZADO '
    print("\n\t{:*^{}}".format(msg_Erro, 50))
    print("\n\t{:><{}} Foram localizados erros nas seguintes classificações:\n".format("",3))
    print(df_erro_columns.to_markdown(index=False, tablefmt="grid"))

    sub_titulo = ' Visão detalhada dos erros encontrados '
    print("\n{:-^{}}".format(sub_titulo, 100))
    print("\n\t{:><{}} Foram localizados os seguintes registros com erro de classificação:\n".format("",3))
    print(df_erro_registro.to_markdown(index=False, tablefmt="grid"))

