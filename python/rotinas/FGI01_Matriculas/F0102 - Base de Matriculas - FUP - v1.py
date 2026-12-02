#!/usr/bin/env python
# coding: utf-8

# In[1]:


import pandas as pd
import numpy as np
import sys
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import pyodbc
import psutil
import os
import warnings

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'F0102'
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

pd.options.mode.chained_assignment = None
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format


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
		except Exception as e:
			print(f"Erro ao conectar no banco: {e}")


	# In[4]:


	query_matriculas = """SELECT * FROM OPENQUERY ([DTOTVS02],'
	SELECT
		SALUNO.RA,
		PPESSOA.NOME AS ''Nome'',
		PPESSOA.TELEFONE1 AS ''Telefone'',
		PPESSOA.EMAIL AS ''E-mail'',
		DATEDIFF(MONTH, PPESSOA.DTNASCIMENTO, GETDATE()) / 12 AS Idade,
		PPESSOA.SEXO AS ''Sexo'',
		--PPESSOA.RUA AS ''Rua'',
		--PPESSOA.NUMERO AS ''Numero'',
		PPESSOA.BAIRRO AS ''Bairro'',
		PPESSOA.ESTADO AS ''Estado'',
		PPESSOA.CIDADE AS ''Cidade'',
		PPESSOA.CEP AS ''Cep'',
		CASE 
			WHEN SPLETIVO.IDPERLET IN (526,525,524,523,521,517,516,515,514) THEN ''2026/1''
			WHEN SPLETIVO.IDPERLET IN (527, 552, 553, 554, 555, 556) THEN ''2026/2''
			ELSE NULL
		END AS ''Periodo Letivo'',
		CASE 
			WHEN stm.DESCRICAO = ''Rematrícula'' THEN ''Veterano''
			WHEN stm.DESCRICAO = ''Matrícula'' THEN ''Ingresso''
			WHEN stm.DESCRICAO = ''Retomada de Vínculo'' THEN ''Ingresso''
			WHEN stm.DESCRICAO = ''ADAP'' THEN ''Adap ou DP''
			WHEN stm.DESCRICAO = ''DP/ADAP'' THEN ''Adap ou DP''
			WHEN stm.DESCRICAO = ''DP'' THEN ''Veterano''
			WHEN stm.DESCRICAO = ''Em trancamento - 6 meses'' THEN ''Veterano''
			ELSE NULL
		END AS ''Tipo'',
		SMATRICPL.CODTURMA AS ''Codigo da turma'',
		SHABILITACAO.NOME AS ''Degree'',
		SCURSO.CODCURSO AS ''Codigo do curso'',
		SCURSO.NOME AS ''Curso'', 
		SHABILITACAOALUNO.CODCAMPUS AS ''Codigo do campus'',
		SCAMPUS.DESCRICAO AS ''Campus'',
		STURNO.CODTURNO AS ''Codigo do turno'',
		STURNO.NOME AS ''Turno'',
		SMATRICPL.PERIODO AS ''Semestre'',
		SSTATUS.DESCRICAO AS ''Status'',
		SMATRICPL.DTMATRICULA AS ''Data de matricula'',
		SLOGPLETIVO.DTALTERACAO AS ''Data de cancelamento'',
		SCONTRATO.CODPLANOPGTO AS ''Plano de pagamento'',
		SPARCPLANO.VALOR AS ''Valor de Lista'',
		SB_MAT.DESCONTO AS ''Bolsa Matricula'',
		SB_OUT.DESCONTO AS ''Bolsa'',
		SBOLSA.NOME AS ''Tipo de Bolsa''

	FROM SALUNO (NOLOCK)
		INNER JOIN PPESSOA (NOLOCK)
			ON SALUNO.CODPESSOA = PPESSOA.CODIGO
		INNER JOIN SMATRICPL (NOLOCK)
			ON SALUNO.CODCOLIGADA = SMATRICPL.CODCOLIGADA
			AND SALUNO.RA = SMATRICPL.RA
		INNER JOIN SMATRICPLCOMPL (NOLOCK)
			ON SMATRICPLCOMPL.CODCOLIGADA = SMATRICPL.CODCOLIGADA
			AND SMATRICPLCOMPL.IDPERLET = SMATRICPL.IDPERLET
			AND SMATRICPLCOMPL.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL
			AND SMATRICPLCOMPL.RA = SMATRICPL.RA
		INNER JOIN SSTATUS (NOLOCK)
			ON SMATRICPL.CODCOLIGADA = SSTATUS.CODCOLIGADA
			AND SMATRICPL.CODSTATUS = SSTATUS.CODSTATUS
		INNER JOIN SPLETIVO (NOLOCK)
			ON SMATRICPL.CODCOLIGADA = SPLETIVO.CODCOLIGADA
			AND SMATRICPL.IDPERLET = SPLETIVO.IDPERLET
		INNER JOIN SHABILITACAOFILIAL (NOLOCK)
			ON SMATRICPL.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
			AND SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL
		INNER JOIN SCURSO (NOLOCK)
			ON SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA
			AND SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO
		INNER JOIN STURNO (NOLOCK)
			ON SHABILITACAOFILIAL.CODCOLIGADA = STURNO.CODCOLIGADA
			AND SHABILITACAOFILIAL.CODTURNO = STURNO.CODTURNO
		INNER JOIN SHABILITACAOALUNO (NOLOCK)
			ON SMATRICPL.RA = SHABILITACAOALUNO.RA
			AND SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOALUNO.IDHABILITACAOFILIAL
		INNER JOIN SHABILITACAO (NOLOCK)
			ON SHABILITACAO.CODCOLIGADA = SHABILITACAOFILIAL.CODCOLIGADA
			AND SHABILITACAO.CODCURSO = SHABILITACAOFILIAL.CODCURSO
			AND SHABILITACAO.CODHABILITACAO = SHABILITACAOFILIAL.CODHABILITACAO
		INNER JOIN STIPOMATRICULA stm (NOLOCK)
			ON stm.CODTIPOMAT = SMATRICPL.CODTIPOMAT
		LEFT JOIN (
			SELECT CODCOLIGADA, IDPERLET, IDHABILITACAOFILIAL, RA, MAX(IDLOGPLETIVO) AS IDLOG
			FROM SLOGPLETIVO (NOLOCK)
			GROUP BY CODCOLIGADA, IDPERLET, IDHABILITACAOFILIAL, RA
		) LOGP
			ON SMATRICPL.RA = LOGP.RA
			AND SMATRICPL.IDPERLET = LOGP.IDPERLET
			AND SMATRICPL.IDHABILITACAOFILIAL = LOGP.IDHABILITACAOFILIAL
			AND SMATRICPL.CODCOLIGADA = LOGP.CODCOLIGADA
		LEFT JOIN SLOGPLETIVO (NOLOCK)
					ON LOGP.RA = SLOGPLETIVO.RA
						AND LOGP.IDPERLET = SLOGPLETIVO.IDPERLET
						AND LOGP.IDHABILITACAOFILIAL = SLOGPLETIVO.IDHABILITACAOFILIAL
						AND LOGP.CODCOLIGADA = SLOGPLETIVO.CODCOLIGADA
						AND LOGP.IDLOG = SLOGPLETIVO.IDLOGPLETIVO
		LEFT JOIN STIPOINGRESSO sti (NOLOCK)
			ON sti.CODTIPOINGRESSO = SHABILITACAOALUNO.CODTIPOINGRESSO

		LEFT JOIN SCAMPUS (NOLOCK)
			ON SHABILITACAOALUNO.CODCAMPUS = SCAMPUS.CODCAMPUS

		LEFT JOIN SHABILITACAOALUNOCOMPL (NOLOCK)
			ON SHABILITACAOALUNO.CODCOLIGADA = SHABILITACAOALUNOCOMPL.CODCOLIGADA
			AND SHABILITACAOALUNO.IDHABILITACAOFILIAL = SHABILITACAOALUNOCOMPL.IDHABILITACAOFILIAL
			AND SHABILITACAOALUNO.RA = SHABILITACAOALUNOCOMPL.RA

		LEFT JOIN SCONTRATO (NOLOCK) 
			ON SCONTRATO.CODCOLIGADA = SMATRICPL.CODCOLIGADA 
			AND SCONTRATO.RA = SMATRICPL.RA 
			AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL 
			AND SCONTRATO.IDPERLET = SMATRICPL.IDPERLET 
			AND SCONTRATO.TIPOCONTRATO = ''P''

		LEFT JOIN SPARCPLANO (NOLOCK) 
			ON SPARCPLANO.CODPLANOPGTO = SCONTRATO.CODPLANOPGTO
			AND SPARCPLANO.IDPERLET = SMATRICPL.IDPERLET
			AND SPARCPLANO.PARCELA = ''1''

		LEFT JOIN SBOLSAALUNO SB_OUT (NOLOCK)
			ON SB_OUT.RA = SALUNO.RA
			AND SB_OUT.IDPERLET = SMATRICPL.IDPERLET
			AND SB_OUT.PARCELAINICIAL = ''2''
			AND SB_OUT.TIPODESC = ''P''

		LEFT JOIN SBOLSAALUNO SB_MAT (NOLOCK)
			ON SB_MAT.RA = SALUNO.RA
			AND SB_MAT.IDPERLET = SMATRICPL.IDPERLET
			AND SB_MAT.PARCELAINICIAL = ''1''
			AND SB_MAT.TIPODESC = ''P''

		LEFT JOIN SBOLSA (NOLOCK)
			ON SBOLSA.CODBOLSA = COALESCE(SB_OUT.CODBOLSA, SB_MAT.CODBOLSA)

	WHERE SPLETIVO.IDPERLET IN (514,515,516,517,527,552,553,554,555,556)

	ORDER BY PPESSOA.NOME
	')
	"""


	# In[5]:


	query_bolsa = """SELECT * FROM OPENQUERY ([DTOTVS02], '
	SELECT 
	SBOLSAALUNO.RA,
	SBOLSAALUNO.IDPERLET,
	SBOLSAALUNO.DESCONTO,
	SBOLSAALUNO.TIPODESC,
	SBOLSAALUNO.PARCELAINICIAL, 
	SBOLSAALUNO.PARCELAFINAL

	FROM SBOLSAALUNO

	WHERE IDPERLET IN (514,515,516,517,527,552,553,554,555,556)
	') 
	"""


	# In[6]:


	query_Requerimento = """SELECT * FROM OPENQUERY ([DTOTVS02],'	
		SELECT 
			SALUNO.RA,
			PPESSOA.NOME AS ''ALUNO'',
			DATEDIFF(MONTH, PPESSOA.DTNASCIMENTO, GETDATE()) / 12 AS IDADE,
			SPLETIVO.DESCRICAO AS ''PERIODO_LETIVO'',
			SPLETIVO.IDPERLET AS ''PERIODO_CORRETO'',
			SSTATUS.DESCRICAO AS ''STATUS'',
			stm.DESCRICAO AS ''TIPO_MATRICULA'',
			SCURSO.CODCURSO,
			SCURSO.NOME AS ''CURSO'',
			SMATRICPL.PERIODO AS ''SEMESTRE'',
			UPPER(STURNO.NOME) AS ''TURNO'',
			SCAMPUS.CODCAMPUS,
			SCAMPUS.DESCRICAO AS [CAMPUS],
			HATENDIMENTOBASE.CODATENDIMENTO,
			HTIPOATENDIMENTO.CODTIPOATENDIMENTO,
			HTIPOATENDIMENTO.NOME AS ''REQUERIMENTO'',
			CONVERT(DATE, HATENDIMENTOBASE.ABERTURA) AS ''DTABERTURA'',
			REPLACE(REPLACE(REPLACE(
				CONVERT(VARCHAR(255), HSOLICITACAO.TEXTOSOLICITACAO), 
				CHAR(13), '' ''), 
				CHAR(10), '' ''), 
				'';'', '' '') 
			AS ''DESCRICAO_SOLICITAÇÃO'',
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
			END AS ''STATUS_SOLICITACAO'',
			HTANT.NOME AS ''ETAPA_ANTERIOR'',
			CONVERT(VARCHAR, HATENDIMENTOBASE.FECHAMENTO, 103) AS ''DTFECHAMENTO'',
			SHABILITACAOFILIAL.CODFILIAL,
			(SELECT TOP 1 CASE
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''1''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Acadêmico''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''2''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Financeiro''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''3''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Outros Motivos''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''4''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Não se adaptou ao curso''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''5''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Dificuldades acadêmicas''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''6''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Problemas com a plataforma de ensino CANVAS''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''7''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Financeiro''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''8''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 69, 70 ) THEN ''Outros Motivos''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''1''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 67, 68, 78, 79 ) THEN ''Não se adaptou ao curso''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''2''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 67, 68, 78, 79 ) THEN ''Dificuldades acadêmicas''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''3''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 67, 68, 78, 79 ) THEN ''Problemas com a plataforma de ensino CANVAS''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''4''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 67, 68, 78, 79 ) THEN ''Financeiro''
					WHEN CONVERT(VARCHAR, HPARAMATENDIMENTO.VALOR) = ''5''
						AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 67, 68, 78, 79 ) THEN ''Outros Motivos''
					END
				FROM   HPARAMATENDIMENTO (NOLOCK)
				WHERE  HPARAMATENDIMENTO.CODATENDIMENTO = SATENDIMENTO.CODATENDIMENTO
					AND HPARAMATENDIMENTO.CODCOLIGADA = SATENDIMENTO.CODCOLIGADA
					AND HPARAMATENDIMENTO.CODLOCAL = SATENDIMENTO.CODLOCAL
					AND HPARAMATENDIMENTO.VALOR IS NOT NULL
					AND HPARAMATENDIMENTO.CODPARAMETRO IN ( 67, 68, 69, 70,78, 79 )
			) AS ''MOTIVO''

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

			SPLETIVO.IDPERLET IN (514,515,516,517,527,552,553,554,555,556)
			AND SALUNO.CODCOLIGADA = 1
			AND HTIPOATENDIMENTO.CODTIPOATENDIMENTO IN (43,50,81,82,93,94,180,181)

			/*
			Query para consulta dos tipos de atendimentos:
				SELECT DISTINCT
					HT.CODTIPOATENDIMENTO AS CODATEND,
					HT.NOME AS TIPO_ATENDIMENTO
				FROM HTIPOATENDIMENTO AS HT
				WHERE HT.CODCOLIGADA = 1
			*/

		ORDER BY[DTABERTURA], RA,[ALUNO] 
	')"""



	# In[7]:


	df_fup = pd.read_sql(query_matriculas, conn)
	df_bolsa = pd.read_sql(query_bolsa, conn)
	df_requerimento = pd.read_sql(query_Requerimento, conn)
	df_fup_historico = df_fup

	filepath = Path('//F-FAM2-ISPRD01/Root/Departamentos/Informações Gerenciais/02-Restrito/Prd/import/')
	nome_arquivo = 'tb_cursos.xlsx'
	df_cursos = pd.read_excel(f'{filepath}/{nome_arquivo}', sheet_name='cursos')
	df_cursos.drop(columns=['CURSO','W_SITUAÇÃO'], inplace=True)
	df_cursos = df_cursos.rename(columns={"CODCURSO": "Codigo do curso"})
	df_cursos = df_cursos.rename(columns={"W_EIXO": "Eixo"})
	df_cursos = df_cursos.rename(columns={"W_MODALIDADE": "Modalidade"})
	df_cursos = df_cursos.rename(columns={"W_ULTIMO_SEMESTRE": "Ultimo semestre"})


	# In[8]:


	df_fup = df_fup.merge(df_cursos, on="Codigo do curso", how='left')

	df_requerimento['MOTIVO'] = df_requerimento['MOTIVO'].fillna('Sem informação')

	df_requerimento = df_requerimento.rename(columns={"REQUERIMENTO": "Requerimento"})
	df_requerimento = df_requerimento.rename(columns={"DTABERTURA": "Dt abertura req"})
	df_requerimento = df_requerimento.rename(columns={"DTFECHAMENTO": "Dt fechamento req"})
	df_requerimento = df_requerimento.rename(columns={"STATUS_SOLICITACAO": "Status req"})
	df_requerimento = df_requerimento.rename(columns={"MOTIVO": "Motivo Cancelamento"})

	df_fup = df_fup.merge(
		df_requerimento[["RA",'Requerimento', 'Dt abertura req', 'Dt fechamento req','Status req','Motivo Cancelamento']],
		on='RA',
		how='left'
	)


	# In[9]:


	df_fup["RA"] = df_fup["RA"].astype(str)
	df_fup["Nome"] = df_fup["Nome"].astype(str).str.capitalize()
	df_fup["Telefone"] = pd.to_numeric(df_fup["Telefone"], errors="coerce").astype("Int64")
	df_fup["E-mail"] = df_fup["E-mail"].astype(str).str.lower()
	df_fup["Idade"] = df_fup["Idade"].astype("Int64")
	df_fup["Sexo"] = df_fup["Sexo"].astype(str)
	df_fup["Bairro"] = df_fup["Bairro"].astype(str)
	df_fup["Estado"] = df_fup["Estado"].astype(str).str.capitalize()
	df_fup["Cidade"] = df_fup["Cidade"].astype(str).str.capitalize()
	df_fup["Cep"] = pd.to_numeric(df_fup["Cep"], errors="coerce").astype(str)
	df_fup["Periodo Letivo"] = df_fup["Periodo Letivo"].astype(str)
	df_fup["Tipo"] = df_fup["Tipo"].astype(str)
	df_fup["Codigo da turma"] = df_fup["Codigo da turma"].astype(str)
	df_fup["Degree"] = df_fup["Degree"].astype(str).str.capitalize()
	df_fup["Codigo do curso"] = df_fup["Codigo do curso"].astype(str)
	df_fup["Curso"] = df_fup["Curso"].astype(str).str.capitalize()
	df_fup["Codigo do campus"] = df_fup["Codigo do campus"].astype(str)
	df_fup["Campus"] = df_fup["Campus"].astype(str).str.capitalize()
	df_fup["Codigo do turno"] = df_fup["Codigo do turno"].astype(str)
	df_fup["Turno"] = df_fup["Turno"].astype(str).str.capitalize()
	df_fup["Status"] = df_fup["Status"].astype(str).str.capitalize()
	df_fup["Data de matricula"] = pd.to_datetime(df_fup["Data de matricula"], errors="coerce", dayfirst=True).dt.strftime("%d/%m/%Y")
	df_fup["Plano de pagamento"] = df_fup["Plano de pagamento"].astype(str)
	df_fup["Valor de Lista"] = pd.to_numeric(df_fup["Valor de Lista"], errors="coerce").fillna(0)
	df_fup["Bolsa"] = pd.to_numeric(df_fup["Bolsa"].astype(str).replace(r"[^\d,.-]", "", regex=True).str.replace(",", "."),errors="coerce").fillna(0)/100
	df_fup["Bolsa Matricula"] = pd.to_numeric(df_fup["Bolsa Matricula"].astype(str).replace(r"[^\d,.-]", "", regex=True).str.replace(",", "."),errors="coerce").fillna(0)/100
	df_fup["Tipo de Bolsa"] = df_fup["Tipo de Bolsa"].astype(str).str.capitalize()
	df_fup["Requerimento"] = df_fup["Requerimento"].astype(str).str.capitalize()
	df_fup["Status req"] = df_fup["Status req"].astype(str).str.capitalize()
	df_fup["Dt abertura req"] = pd.to_datetime(df_fup["Dt abertura req"], errors="coerce", dayfirst=True).dt.strftime("%d/%m/%Y")
	df_fup["Dt fechamento req"] = pd.to_datetime(df_fup["Dt fechamento req"], errors="coerce", dayfirst=True).dt.strftime("%d/%m/%Y")
	df_fup["Motivo Cancelamento"] = df_fup["Motivo Cancelamento"].astype(str).str.capitalize()
	df_fup["Data de cancelamento"] = pd.to_datetime(df_fup["Data de cancelamento"], errors="coerce", dayfirst=True).dt.strftime("%d/%m/%Y")


	# In[10]:


	df_fup["Formando"] = np.where(
		df_fup["Semestre"] == df_fup["Ultimo semestre"],
		"S",
		"N"
	)

	df_fup["DPU"] = np.where(
		(df_fup["Tipo"] == "Adap ou DP") & (df_fup["Formando"] == "S"),
		"S",
		"N"
	)

	df_fup["Prouni"] = np.where(
		df_fup["Tipo de Bolsa"].isin(["Prouni", "Prouni 50%"]),
		"S",
		"N"
	)


	# In[11]:


	df_fup["Valor da matricula"] = df_fup["Valor de Lista"] - (df_fup["Bolsa Matricula"] * df_fup["Valor de Lista"])
	df_fup["Valor da mensalidade"] = df_fup["Valor de Lista"] - (df_fup["Bolsa"] * df_fup["Valor de Lista"])


	# In[12]:


	df_fup['ChaveDuplicidade'] = (
		df_fup['RA'].astype(str) + ' - ' +
		df_fup['Curso'].astype(str) + ' - ' +
		df_fup['Campus'].astype(str) + ' - ' +
		df_fup['Turno'].astype(str)
	)

	df_fup = df_fup.drop_duplicates(subset=['ChaveDuplicidade'], keep='first')


	# In[13]:


	df_fup.loc[~df_fup['Status'].isin(['Cancelado', 'Matrícula trancada']), 'Data de cancelamento'] = np.nan

	df_fup = df_fup[[
		"RA","Nome","Telefone","E-mail","Idade","Sexo","Bairro","Estado",
		"Cidade","Cep","Periodo Letivo","Degree","Tipo","Eixo","Modalidade","Semestre","Codigo do curso",
		"Curso","Codigo do campus","Campus","Codigo do turno","Turno","Status","Data de matricula","Data de cancelamento",
		"Codigo da turma","DPU","Prouni","Formando","Valor de Lista","Bolsa Matricula","Bolsa","Tipo de Bolsa",
		"Valor da matricula","Valor da mensalidade","Requerimento","Status req","Dt abertura req","Dt fechamento req",
		"Motivo Cancelamento"
	]]

	obj_cols = df_fup.select_dtypes(include=["object","string"]).columns
	df_fup[obj_cols] = df_fup[obj_cols].replace(
		["None", "none", "nan", "NaN", "Nan"], ""
	)


	# In[14]:


	sp_fam.salvar_dataframe(df_fup , '/1 - Central de Atividades/1 - Periodico/13 - Informações Gerenciais', 'base_fup.xlsx')

	data_hoje = datetime.now().strftime("%d.%m.%y")
	sp_fam.salvar_dataframe(df_fup , '/1 - Central de Atividades/1 - Periodico/13 - Informações Gerenciais/02 - Histórico FUP', f"base_fup_{data_hoje}.xlsx")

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
