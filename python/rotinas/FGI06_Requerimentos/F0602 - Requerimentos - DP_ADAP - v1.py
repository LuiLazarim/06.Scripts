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
codigo_rotina = 'F0602'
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
            conn.timeout = 600
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")
    df_requerimentos = pd.read_sql(f""" 
	SELECT * FROM OPENQUERY ([{database}],'
		SELECT
			SALUNO.RA
			,PPESSOA.NOME [ALUNO]
			,SPLETIVO.DESCRICAO [PERIODO_LETIVO]
			,SSTATUS.DESCRICAO [STATUS]
			,STM.DESCRICAO [TIPO_MATRICULA]
			,SHABILITACAOFILIAL.CODCCUSTO
			,GCCUSTO.NOME [CENTRO_CUSTO]
			,SCURSO.CODCURSO
			,SCURSO.NOME [CURSO]
			,SMATRICPL.PERIODO [SEMESTRE]
			,UPPER(STURNO.NOME) [TURNO]
			,CASE
				WHEN SHABILITACAOFILIAL.CODFILIAL = 1 AND STURNO.NOME = ''EAD'' THEN ''EAD''
				WHEN SHABILITACAOFILIAL.CODFILIAL = 51 THEN ''MOOCA''
				ELSE ''PAULISTA''
			END [UNIDADE]
			,HATENDIMENTOBASE.CODATENDIMENTO
			,CAST(SPARCELASOLICITACAO.IDPARCELA AS VARCHAR) [IDPARCELA]
			,HTIPOATENDIMENTO.CODTIPOATENDIMENTO
			,HTIPOATENDIMENTO.NOME [REQUERIMENTO]
			,HPARAMATENDIMENTO.VALOR_TEXTO [DISCIPLINA]
			,CONVERT(DATE, HATENDIMENTOBASE.ABERTURA) [DTABERTURA]
			,HSOLICITACAO.TEXTOSOLICITACAO [DESCRICAO_SOLICITAÇÃO]
			,CASE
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
			END [STATUS_SOLICITACAO]
			,HTANT.NOME [ETAPA_ANTERIOR]
			,CONVERT(VARCHAR, HATENDIMENTOBASE.FECHAMENTO, 103) [DTFECHAMENTO]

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
			INNER JOIN STIPOMATRICULA STM (NOLOCK)
				ON STM.CODTIPOMAT = SMATRICPL.CODTIPOMAT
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
			INNER JOIN GCCUSTO (NOLOCK)
				ON GCCUSTO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
				AND GCCUSTO.CODCCUSTO = SHABILITACAOFILIAL.CODCCUSTO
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
			LEFT JOIN HTAREFA HTANT (NOLOCK)
				ON HATENDIMENTOBASE.CODCOLIGADA = HTANT.CODCOLIGADA
				AND HATENDIMENTOBASE.CODTIPOATENDIMENTO = HTANT.CODTIPOATENDIMENTO
				AND HATENDIMENTOBASE.CODTAREFAANTERIOR = HTANT.CODTAREFA
			LEFT JOIN HSOLICITACAO (NOLOCK)
				ON HATENDIMENTOBASE.CODCOLIGADA = HSOLICITACAO.CODCOLIGADA
				AND HATENDIMENTOBASE.CODATENDIMENTO = HSOLICITACAO.CODATENDIMENTO
				AND HATENDIMENTOBASE.CODLOCAL = HSOLICITACAO.CODLOCAL
			INNER JOIN HPARAMATENDIMENTO (NOLOCK)
				ON HPARAMATENDIMENTO.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
				AND HPARAMATENDIMENTO.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
				AND HPARAMATENDIMENTO.CODLOCAL = SATENDIMENTO.CODLOCAL
				AND HPARAMATENDIMENTO.CODPARAMETRO IN (60, 61, 123, 90, 64)
			LEFT JOIN SPARCELASOLICITACAO (NOLOCK)
				ON SPARCELASOLICITACAO.CODATENDIMENTO = HPARAMATENDIMENTO.CODATENDIMENTO
				AND SPARCELASOLICITACAO.CODCOLIGADA = HPARAMATENDIMENTO.CODCOLIGADA

		WHERE
			HATENDIMENTOBASE.ABERTURA >= ''2026-01-12''
			AND HATENDIMENTOBASE.ABERTURA <= ''2026-05-15''
			AND SALUNO.CODCOLIGADA = 1
			AND HTIPOATENDIMENTO.CODTIPOATENDIMENTO IN (
				83, 88, 107, 150, 151, 152, 153, 154, 164, 165, 166, 167, 174, 176, 177, 178, 186, 188, 189, 190, 191, 192, 207, 210, 211, 217, 228, 229, 235, 237, 244, 245
				,74 -- DP adiconal
				,169 -- ADAP adicional
			)
			
		ORDER BY 18 DESC, 2
	')
	""", conn)
    conn.close()
    df_requerimentos_t = df_requerimentos.copy()
    cols = ['TURNO', 'UNIDADE']
    df_requerimentos_t[cols] = df_requerimentos_t[cols].apply(lambda x: x.str.capitalize())
    df_requerimentos_t.rename(columns={
		'ALUNO':'Nome', 'PERIODO_LETIVO':'Período letivo', 'STATUS':'Status', 'TIPO_MATRICULA':'Tipo de matricula',
		'CENTRO_CUSTO':'Centro de custo', 'CURSO':'Curso', 'SEMESTRE':'Semestre', 'TURNO':'Turno',
		'UNIDADE':'Unidade', 'REQUERIMENTO':'Requerimento', 'DISCIPLINA':'Disciplina', 'DTABERTURA':'Data de abertura',
		'DESCICAO_SOLICITAÇÃO':'Descrição da solicitação', 'STATUS_SOLICITACAO':'Status da solicitação', 'ETAPA_ANTERIOR':'Etapa anterior', 'DTFECHAMENTO':'Data de fechamento',
	},inplace=True)
    sp_fam.salvar_dataframe(df_requerimentos_t,'/1 - Central de Atividades/1 - Periodico/1 - Financeiro/15 - Requerimentos','relatório de requerimentos dp adap 2026_1.xlsx')
    sp_crefisa.salvar_dataframe(df_requerimentos_t,'/01 - Financeiro/15 - Requerimentos','relatório de requerimentos dp adap 2026_1.xlsx')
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