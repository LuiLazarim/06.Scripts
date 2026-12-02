#!/usr/bin/env python
# coding: utf-8

"""
Created on 23-03-2025

@author: 052757
"""

# # Importe de biblioteca

# In[]:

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
codigo_rotina = 'F0603'
status_execucao = 0

def definir_prioridade(nivel="NORMAL"):
    p = psutil.Process(os.getpid())
    if nivel == "ALTA":
        p.nice(psutil.HIGH_PRIORITY_CLASS)
    elif nivel == "BAIXA":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        
definir_prioridade("BAIXA")

os.environ['CURL_CA_BUNDLE'] = ''

base_path = Path(__file__).resolve().parent.parent

if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True) 

from _utils.sharepoint_connector import ConectorSharePoint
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
			conn.timeout = 300
		except Exception as e:
			print(f"Erro ao conectar no banco: {e}")

	df_requerimentos = pd.read_sql(f""" 
	SELECT * FROM OPENQUERY ([{database}],'
		SELECT DISTINCT 
			HTIPOATENDIMENTO.CODTIPOATENDIMENTO AS ''NUMERO ATENDIMENTO'',
			HTIPOATENDIMENTO.NOME,
			SALUNO.RA,
			PPESSOA.NOME AS ''ALUNO'',
			SCURSO.NOME AS ''CURSO'',
			HATENDIMENTOBASE.CODATENDIMENTO AS ''REQUERIMENTO'',
			CONVERT(DATE, HATENDIMENTOBASE.ABERTURA) AS ''DATA DO REQUERIMENTO'',
			HLOCALENTREGA.PRAZO,
			
			CASE
				WHEN HLOCALENTREGA.PRAZO NOT LIKE ''%teis%''
				AND HLOCALENTREGA.PRAZO LIKE ''%dias%''
				AND HLOCALENTREGA.PRAZO NOT LIKE ''%Período%''
					THEN CONVERT(VARCHAR, HATENDIMENTOBASE.ABERTURA + CONVERT(INT, SUBSTRING(HLOCALENTREGA.PRAZO, 1, CHARINDEX('' '', HLOCALENTREGA.PRAZO, 0) - 1)), 103)
				WHEN HLOCALENTREGA.PRAZO LIKE ''%MESES%''
					THEN CONVERT(VARCHAR, DATEADD(MONTH, CONVERT(INT, SUBSTRING(HLOCALENTREGA.PRAZO, 1, CHARINDEX('' '', HLOCALENTREGA.PRAZO, 0) - 1)), HATENDIMENTOBASE.ABERTURA), 103)
				WHEN HLOCALENTREGA.PRAZO LIKE ''%teis%''
					THEN CONVERT(VARCHAR, DBO.UFN_ADD_WORKING_DAYS(CAST(HATENDIMENTOBASE.ABERTURA AS DATE), CONVERT(INT, SUBSTRING(HLOCALENTREGA.PRAZO, 1, CHARINDEX('' '', HLOCALENTREGA.PRAZO, 0) - 1))), 103)
			END AS VENCIMENTO,
			
			CASE HATENDIMENTOBASE.CODSTATUS
				WHEN ''A'' THEN ''Em andamento''
				WHEN ''R'' THEN ''Concluído a responder''
				WHEN ''G'' THEN ''Agendado a responder''
				WHEN ''T'' THEN ''Aguardando terceiros''
				WHEN ''D'' THEN ''Despertado''
				WHEN ''O'' THEN ''Concluído respondido''
				WHEN ''F'' THEN ''Concluído confirmado''
				WHEN ''U'' THEN ''Concluído automático pelo sistema''
				WHEN ''C'' THEN ''Cancelado''
				WHEN ''E'' THEN ''Agendado respondido''
				WHEN ''V'' THEN ''Avaliado''
				ELSE ''''
			END AS ''STATUS'',
			
			HTAREFA.NOME AS ''ETAPA ATUAL'',
			HATENDIMENTOBASE.ASSUNTOOC AS ''ASSUNTO'',
			
			/*INICIO*/
			CONVERT(DATE, HATENDIMENTOBASE.FECHAMENTO) AS ''DATA DO FECHAMENTO'',
			ATD.NOME AS ''ATENDENTE RESPONSAVEL'',
			
			ISNULL(LEFT(
				(CONVERT(VARCHAR(1000), (
					SELECT CONVERT(VARCHAR(200), CONVERT(VARCHAR, HGRUPO.NOME) + '' / '')
					FROM HATENDENTEGRUPO (NOLOCK)
					LEFT JOIN HGRUPO (NOLOCK) 
						ON HGRUPO.CODGRUPO = HATENDENTEGRUPO.CODGRUPO
					WHERE HATENDENTEGRUPO.CODATENDENTE = HATENDENTE.CODATENDENTE
					FOR XML PATH(''''), TYPE
				))), 
				LEN((CONVERT(VARCHAR(1000), (
					SELECT CONVERT(VARCHAR(200), CONVERT(VARCHAR, HGRUPO.NOME) + '' / '')
					FROM HATENDENTEGRUPO (NOLOCK)
					LEFT JOIN HGRUPO (NOLOCK) 
						ON HGRUPO.CODGRUPO = HATENDENTEGRUPO.CODGRUPO
					WHERE HATENDENTEGRUPO.CODATENDENTE = HATENDENTE.CODATENDENTE
					FOR XML PATH(''''), TYPE
				)))) - 1
			), ''SEM GRUPO DEFINIDO'') AS ''GRUPO DO ATENDENTE'',
			
			SHABILITACAOFILIAL.CODFILIAL AS ''FILIAL DO ALUNO'',
			
			CASE SHABILITACAOFILIAL.CODTIPOCURSO
				WHEN 1 THEN ''Presencial''
				WHEN 2 THEN ''Técnico''
				WHEN 3 THEN ''Pós''
				WHEN 4 THEN ''EAD''
				ELSE ''''
			END AS ''NIVEL DE ENSINO DO ALUNO'',
			
			SSTATUS.DESCRICAO AS ''STATUS NO PERIODO LETIVO'',
			SPLETIVO.CODPERLET AS ''PERIODO LETIVO DA SOLICITAÇÃO''
			/*FIM*/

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
		INNER JOIN SPLETIVO (NOLOCK)
			ON SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
			AND SPLETIVO.IDPERLET = SMATRICPL.IDPERLET
		INNER JOIN SHABILITACAOALUNO (NOLOCK)
			ON SHABILITACAOALUNO.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
			AND SHABILITACAOALUNO.RA = SATENDIMENTO.RA
			AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SATENDIMENTO.IDHABILITACAOFILIAL
		INNER JOIN SHABILITACAOFILIAL (NOLOCK)
			ON SHABILITACAOALUNO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
			AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
		INNER JOIN SCURSO (NOLOCK)
			ON SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
			AND SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
		INNER JOIN HATENDIMENTOBASE (NOLOCK)
			ON HATENDIMENTOBASE.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
			AND HATENDIMENTOBASE.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
			AND HATENDIMENTOBASE.CODLOCAL = SATENDIMENTO.CODLOCAL
		INNER JOIN HTIPOATENDIMENTO (NOLOCK)
			ON HATENDIMENTOBASE.CODCOLIGADA = HTIPOATENDIMENTO.CODCOLIGADA
			AND HATENDIMENTOBASE.CODTIPOATENDIMENTO = HTIPOATENDIMENTO.CODTIPOATENDIMENTO
		LEFT JOIN HLOCALENTREGA (NOLOCK)
			ON HATENDIMENTOBASE.CODCOLIGADA = HLOCALENTREGA.CODCOLIGADA
			AND HATENDIMENTOBASE.CODTIPOATENDIMENTO = HLOCALENTREGA.CODTIPOATENDIMENTO
			AND HLOCALENTREGA.CODLOCAL = HATENDIMENTOBASE.CODLOCAL
		INNER JOIN HTAREFA (NOLOCK)
			ON HATENDIMENTOBASE.CODCOLIGADA = HTAREFA.CODCOLIGADA
			AND HATENDIMENTOBASE.CODTIPOATENDIMENTO = HTAREFA.CODTIPOATENDIMENTO
			AND HATENDIMENTOBASE.CODTAREFA = HTAREFA.CODTAREFA
		LEFT JOIN HATENDENTE (NOLOCK)
			ON HATENDIMENTOBASE.CODCOLIGADA = HATENDENTE.CODCOLIGADA
			AND HATENDIMENTOBASE.CODATENDENTERESP = HATENDENTE.CODATENDENTE
		LEFT JOIN PPESSOA ATD (NOLOCK)
			ON ATD.CODIGO = HATENDENTE.CODPESSOA
		LEFT JOIN HATENDENTEGRUPO (NOLOCK)
			ON HATENDENTEGRUPO.CODATENDENTE = HATENDENTE.CODATENDENTE
			AND HATENDENTEGRUPO.CODCOLIGADA = HATENDENTE.CODCOLIGADA

		WHERE SALUNO.CODCOLIGADA = 1
		AND HATENDIMENTOBASE.CODSTATUS = ''A''
		AND HTAREFA.NOME NOT IN (''Aguardando o Pagamento'', ''Aguardando Pagamento'')
		AND HATENDIMENTOBASE.ABERTURA >= ''2026-07-01''

		ORDER BY 
			[DATA DO REQUERIMENTO],
			HTIPOATENDIMENTO.CODTIPOATENDIMENTO,
			RA,
			[ALUNO]
	')
	""", conn)

	# Feche a conexão
	conn.close()


	# ### Exportação dos dados

	# In[]:

	sp_fam.salvar_dataframe(df_requerimentos,'/1 - Central de Atividades/1 - Periodico/14 - Secretaria e CAA','relatório de requerimentos gerais - 2026.xlsx')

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