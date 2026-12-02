#!/usr/bin/env python
# coding: utf-8

# # Importe de biblioteca

# In[1]:


import pandas as pd
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import os
import psutil
import warnings

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'F0601'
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

# In[2]:


pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


# # Pré-processamento dos dados

# ## Configuração de acesso ao BD

# In[3]:


# Configure os parâmetros da conexão com SQL server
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

	# In[4]:


	# Parametros de datas para o intervalo de consulta no SQL server, gera as variáveis utilizadas na query de consulta
	data_inicial = pd.Timestamp(year=2023, month=1, day=1).to_pydatetime().strftime('%Y-%m-%d')
	data_final = pd.Timestamp.today().to_pydatetime().strftime('%Y-%m-%d')


	# In[5]:


	query_requerimentoEvasao = f"""
	SELECT * FROM OPENQUERY ([{database}],'
		DECLARE @DT_INICIAL DATE
		SET @DT_INICIAL = ''2023-01-01''
		DECLARE @DT_FINAL DATE
		SET @DT_FINAL = ''2026-12-30''

		SELECT 
			SALUNO.RA,
			PPESSOA.NOME AS [ALUNO],
			DATEDIFF(MONTH, PPESSOA.DTNASCIMENTO, GETDATE()) / 12 AS IDADE,
			SPLETIVO.DESCRICAO AS [PERIODO_LETIVO],
			SSTATUS.DESCRICAO AS [STATUS],
			stm.DESCRICAO AS [TIPO_MATRICULA],
			SCURSO.CODCURSO,
			SCURSO.NOME AS [CURSO],
			SMATRICPL.PERIODO AS [SEMESTRE],
			UPPER(STURNO.NOME) AS [TURNO],
			SHABILITACAOFILIAL.CODFILIAL,
			SCAMPUS.CODCAMPUS,
			SCAMPUS.DESCRICAO AS [CAMPUS],
			HATENDIMENTOBASE.CODATENDIMENTO,
			HTIPOATENDIMENTO.CODTIPOATENDIMENTO,
			HTIPOATENDIMENTO.NOME AS [REQUERIMENTO],
			CONVERT(DATE, HATENDIMENTOBASE.ABERTURA) AS [DTABERTURA],
			REPLACE(REPLACE(REPLACE(
				CONVERT(VARCHAR(255), HSOLICITACAO.TEXTOSOLICITACAO), 
				CHAR(13), '' ''), 
				CHAR(10), '' ''), 
				'';'', '' '') 
			AS [DESCRICAO_SOLICITAÇÃO],
			CASE
				WHEN HATENDIMENTOBASE.CODSTATUS = ''A'' THEN ''Em andamento''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''R'' THEN ''Concluído a responder''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''G'' THEN ''Agendado a responder''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''T'' THEN ''Aguardando terceiros''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''D'' THEN ''Despertado''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''O'' THEN ''Concluído respondido''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''F'' THEN ''Concluído confirmado''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''U'' THEN ''Concluído automático pelo sistema''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''C'' THEN ''Cancelado''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''E'' THEN ''Agendado respondido''
				WHEN HATENDIMENTOBASE.CODSTATUS = ''V'' THEN ''Avaliado''
				ELSE '''' 
			END AS [STATUS_SOLICITACAO],
			HTANT.NOME AS [ETAPA_ANTERIOR],
			CONVERT(VARCHAR, HATENDIMENTOBASE.FECHAMENTO, 103) AS [DTFECHAMENTO],
			(
				SELECT TOP 1
					G.DESCRICAO
				FROM HPARAMATENDIMENTO HP (NOLOCK)
				INNER JOIN GCONSIST G (NOLOCK)
					ON HP.VALOR = G.CODCLIENTE
					AND G.CODTABELA IN (''ATEND43'', ''ATEND50'')
				WHERE HP.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
				AND HP.CODLOCAL = SATENDIMENTO.CODLOCAL
				AND HP.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
				AND HP.CODPARAMETRO IN (67, 68, 69, 70, 78, 79)
				AND HP.VALOR IS NOT NULL
			) AS [MOTIVO]

		FROM SALUNO (NOLOCK)
			INNER JOIN PPESSOA (NOLOCK)
				ON PPESSOA.CODIGO = SALUNO.CODPESSOA
			INNER JOIN SATENDIMENTO (NOLOCK)
				ON SATENDIMENTO.RA = SALUNO.RA
				AND SATENDIMENTO.CODCOLIGADA = SALUNO.CODCOLIGADA
			INNER JOIN SMATRICPL (NOLOCK)
				ON SMATRICPL.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
				AND SMATRICPL.RA = SATENDIMENTO.RA
				AND SMATRICPL.IDHABILITACAOFILIAL = SATENDIMENTO.IDHABILITACAOFILIAL
				AND SMATRICPL.IDPERLET = SATENDIMENTO.IDPERLET
			INNER JOIN SSTATUS (NOLOCK)
				ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA
				AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS
			INNER JOIN STIPOMATRICULA stm (NOLOCK)
				ON stm.CODTIPOMAT = SMATRICPL.CODTIPOMAT
			INNER JOIN SPLETIVO (NOLOCK)
				ON SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
				AND SPLETIVO.IDPERLET = SMATRICPL.IDPERLET
			INNER JOIN SHABILITACAOALUNO (NOLOCK)
				ON SHABILITACAOALUNO.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
				AND SHABILITACAOALUNO.RA = SATENDIMENTO.RA
				AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SATENDIMENTO.IDHABILITACAOFILIAL
			LEFT JOIN SCAMPUS (NOLOCK)
				ON SHABILITACAOALUNO.CODCAMPUS = SCAMPUS.CODCAMPUS
			INNER JOIN SHABILITACAOFILIAL (NOLOCK)
				ON SHABILITACAOALUNO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
				AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
			INNER JOIN STURNO (NOLOCK)
				ON STURNO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
				AND STURNO.CODTURNO = SHABILITACAOFILIAL.CODTURNO
			INNER JOIN SCURSO (NOLOCK)
				ON SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
				AND SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
			INNER JOIN HATENDIMENTOBASE (NOLOCK)
				ON HATENDIMENTOBASE.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
				AND HATENDIMENTOBASE.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
				AND HATENDIMENTOBASE.CODLOCAL = SATENDIMENTO.CODLOCAL
			INNER JOIN HTIPOATENDIMENTO (NOLOCK)
				ON HTIPOATENDIMENTO.CODCOLIGADA = HATENDIMENTOBASE.CODCOLIGADA
				AND HTIPOATENDIMENTO.CODTIPOATENDIMENTO = HATENDIMENTOBASE.CODTIPOATENDIMENTO
			LEFT JOIN HTAREFA HTANT(NOLOCK)
				ON HATENDIMENTOBASE.CODCOLIGADA = HTANT.CODCOLIGADA
				AND HATENDIMENTOBASE.CODTIPOATENDIMENTO = HTANT.CODTIPOATENDIMENTO
				AND HATENDIMENTOBASE.CODTAREFAANTERIOR = HTANT.CODTAREFA
			LEFT JOIN HSOLICITACAO (NOLOCK)
				ON HATENDIMENTOBASE.CODCOLIGADA = HSOLICITACAO.CODCOLIGADA
				AND HATENDIMENTOBASE.CODATENDIMENTO = HSOLICITACAO.CODATENDIMENTO
				AND HATENDIMENTOBASE.CODLOCAL = HSOLICITACAO.CODLOCAL
				
		WHERE 
			HATENDIMENTOBASE.ABERTURA >= @DT_INICIAL
			AND SALUNO.CODCOLIGADA = 1
			AND HTIPOATENDIMENTO.CODTIPOATENDIMENTO IN (43,50,81,82,93,94,180,181)
					
		ORDER BY[DTABERTURA], RA,[ALUNO] 
	')
	"""


	# ## Importe de dados via SQL server

	# In[6]:


	# Execute a consulta e armazene o resultado em um DataFrame
	df_requerimentoEvasao = pd.read_sql(query_requerimentoEvasao, conn)


	# In[7]:


	# Feche a conexão
	conn.close()


	# ## Validador de diretório

	# In[8]:


	# Define os possíveis caminhos de rede para o diretório de "Informações Gerenciais".
	# Estes são os alvos primários, provavelmente em servidores diferentes.
	diretorio1 = '//f-fam2-fsprd01/Departamentos/Informações Gerenciais'

	# Define um caminho local mapeado como uma alternativa (plano B).
	diretorioLocal = 'Z:/Informações Gerenciais'

	# Inicializa a variável 'diretorio' como None. Ela armazenará o primeiro caminho válido encontrado.
	diretorio = None

	# Tenta localizar e definir um diretório de trabalho válido.
	# A estrutura if/elif/else verifica os caminhos em uma ordem de prioridade.

	# Verifica se o primeiro caminho de rede existe e é acessível.
	if os.path.exists(diretorio1):
		diretorio = diretorio1  # Se existir, define como o diretório de trabalho.

	# Se ambos os caminhos de rede falharem, verifica o diretório local mapeado.
	elif os.path.exists(diretorioLocal):
		diretorio = diretorioLocal  # Se existir, define como o diretório de trabalho.

	# Se nenhum dos caminhos anteriores for encontrado... a casa caiu.
	else:
		# Informa ao usuário que a festa acabou antes de começar.
		print("Nenhum dos diretórios pode ser acessado. Verifique a conexão de rede ou o mapeamento da unidade Z:")
		# Imprime os caminhos tentados para facilitar o diagnóstico do problema.
		print(f" - {diretorio1}")
		print(f" - {diretorioLocal}")
		# Encerra o script com um código de erro (1), indicando que algo deu muito errado.
		sys.exit(1)

	# Se o script continuar a partir daqui, a variável 'diretorio' contém um caminho válido.
	# print(f"Diretório de trabalho definido como: {diretorio}") # Exemplo de como usar a variável.


	# # Processamento dos dados

	# In[9]:


	df_requerimentoEvasao_t = df_requerimentoEvasao.copy()


	# In[10]:


	df_requerimentoEvasao_t = df_requerimentoEvasao_t.astype({
		'IDADE':'Int64', 
		'SEMESTRE':'Int64',
		'CODATENDIMENTO':'str',
		'CODTIPOATENDIMENTO':'str',
		'CODFILIAL':'str',
		'DTABERTURA':'datetime64[ns]'
	})


	# # Exportação de dados

	# In[11]:


	filepath = Path(f'{diretorio}/01-Publico/Requerimentos_evasao')
	hoje = datetime.now().strftime('%Y_%m_%d')
	nome_arquivo = f'tb_requerimentos_evasao_{hoje}.csv'
	df_requerimentoEvasao_t.to_csv(f'{filepath}/{nome_arquivo}', sep=';', encoding='utf-8', index=False)


	sp_crefisa.salvar_dataframe(df_requerimentoEvasao_t,'/01 - Financeiro/15 - Requerimentos','Requerimentos evasão.xlsx')
	sp_fam.salvar_dataframe(df_requerimentoEvasao_t,'/1 - Central de Atividades/1 - Periodico/8 - Planejamento e Permanência/5 - Requerimentos de Evasão','Requerimentos evasão.xlsx')
	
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