#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Criado em 20/05/2026

Por: fam.052757 (Luis Eduardo Lazarim)
"""

import pandas as pd
import sys
from pathlib import Path
from dotenv import load_dotenv
import pyodbc
import psutil
import os
import warnings

# ==============================================================================
# CONFIGURAÇÕES GERAIS E DO PANDAS
# ==============================================================================
# Desativa o aviso de atribuição em cadeia (chained assignment)
pd.options.mode.chained_assignment = None
# Ignora avisos do openpyxl e SQLAlchemy para manter os logs limpos no terminal
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
# Configurações de exibição do Pandas para dataframes grandes e formatação decimal
pd.set_option('display.max_rows', 200)
pd.set_option('display.max_columns', None)
pd.options.display.float_format = '{:.8f}'.format

def definir_prioridade(nivel="NORMAL"):
    """
    Ajusta a prioridade do processo atual a nível de Sistema Operacional.
    Garante que o script consiga alocar os recursos necessários (CPU/RAM).
    """
    # Captura o processo atual utilizando o PID
    p = psutil.Process(os.getpid())
    if nivel == "ALTA":
        p.nice(psutil.HIGH_PRIORITY_CLASS)
    elif nivel == "BAIXA":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        
# Define a prioridade máxima para a execução deste ETL
definir_prioridade("ALTA")

# Captura o processo novamente e fixa a execução nos núcleos 2 e 3 da CPU
#p = psutil.Process(os.getpid())
#p.cpu_affinity([2, 3])

# Zera o bundle do CURL para evitar conflitos locais de certificados SSL
os.environ['CURL_CA_BUNDLE'] = ''

# ==============================================================================
# CONFIGURAÇÃO DE DIRETÓRIOS E VARIÁVEIS DE AMBIENTE
# ==============================================================================
# Identifica o diretório raiz (dois níveis acima deste script)
base_path = Path(__file__).resolve().parent.parent

# Insere a raiz no sys.path para permitir a importação de pacotes internos (ex: _utils)
if str(base_path) not in sys.path:
    sys.path.append(str(base_path))

# Carrega as credenciais sensíveis e configurações contidas no .env
dotenv_path = base_path / ".env"
load_dotenv(dotenv_path=dotenv_path, override=True) 

# Importação segura do conector customizado do SharePoint
try:
    from _utils.sharepoint_connector import ConectorSharePoint
except ImportError:
    raise SystemExit("Erro: Módulo '_utils.sharepoint_connector' não encontrado. Verifique o PATH.")

# ==============================================================================
# INSTANCIAÇÃO DOS CONECTORES DO SHAREPOINT
# ==============================================================================
# Inicializa cliente de conexão para o tenant da Crefisa
sp_crefisa = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_CREFISA'),
    client_secret=os.getenv('CLIENT_SECRET_CREFISA'),
    tenant_id=os.getenv('TENANT_ID_CREFISA'),
    host=os.getenv('SHAREPOINT_HOST_CREFISA'),
    site_path=os.getenv('SITE_PATH_CREFISA')
)

# Inicializa cliente de conexão para o tenant da FAM
sp_fam = ConectorSharePoint(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    host=os.getenv('SHAREPOINT_HOST_FAM'),
    site_path=os.getenv('SITE_PATH_FAM')
)

# ==============================================================================
# CONFIGURAÇÃO DE BANCO DE DADOS (SQL SERVER)
# ==============================================================================
# Coleta dos parâmetros de conexão de produção
server = os.getenv('DB_SERVER_PRD')
database = os.getenv('DB_DATABASE_FAM')
username = os.getenv('DB_USER_GI_FAM')
password = os.getenv('DB_PASSWORD_GI_FAM')

# Validação estrita: O script aborta caso falte alguma credencial de banco
if not all([server, database, username, password]):
    raise SystemExit("Erro: Faltam variáveis de ambiente do banco de dados. Verifique o arquivo .env.")

# Montagem da string de conexão (ODBC Driver 17)
conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};UID={username};PWD={password}"


def processar_etl():
    """
    Função principal de orquestração do ETL.
    Passo 1: Atualiza os dados executando as Procedures no SQL Server.
    Passo 2: Extrai o montante massivo utilizando tabelas temporárias e CTEs.
    Passo 3: Converte o retorno SQL em um DataFrame Pandas.
    Passo 4: Salva/Sincroniza os arquivos nos SharePoints definidos.
    """
    try:
        # Abre a conexão com o banco
        with pyodbc.connect(conn_str, timeout=60) as conn:
            
            # PARTE 1: Execução das SPs e carga das Tabelas Temporárias (DDL/DML sem retorno de dataset)
            with conn.cursor() as cursor:
                cursor.execute(f"EXEC {database}..SP_GI_FAM_PRE_MATRICULAS_V2")
                cursor.execute(f"EXEC {database}..PRC_GI_FAM_MATRICULAS")
                cursor.execute(f"EXEC {database}..SP_GI_MATRICULAS_FAM_GI")
                cursor.execute(f"EXEC {database}..SP_GI_FAM_LEADS_MIDIA")
                conn.commit() 
            
                query_setup = f"""
                    SET NOCOUNT ON;

                    IF OBJECT_ID('tempdb..#SMatricPL') IS NOT NULL DROP TABLE #SMatricPL;
                    IF OBJECT_ID('tempdb..#SLogPletivo') IS NOT NULL DROP TABLE #SLogPletivo;
                    IF OBJECT_ID('tempdb..#SBolsaAluno') IS NOT NULL DROP TABLE #SBolsaAluno;
                    IF OBJECT_ID('tempdb..#SBolsa') IS NOT NULL DROP TABLE #SBolsa;
                    IF OBJECT_ID('tempdb..#MatriculasBase') IS NOT NULL DROP TABLE #MatriculasBase;

                    SELECT * INTO #SMatricPL FROM OPENQUERY([DTOTVS02], 'SELECT DISTINCT CODCOLIGADA, RA, IDPERLET, DTSOLICITACAOALTERACAO, IDHABILITACAOFILIAL, CODSTATUS FROM SMATRICPL (NOLOCK) WHERE IDPERLET IN (526, 525, 524, 523, 521, 517, 516, 515, 514, 527, 552, 553, 554, 555, 556)');
                    SELECT * INTO #SLogPletivo FROM OPENQUERY([DTOTVS02], 'SELECT DISTINCT CODCOLIGADA, RA, IDPERLET, IDHABILITACAOFILIAL, CODSTATUS, DTALTERACAO FROM SLOGPLETIVO (NOLOCK) WHERE IDPERLET IN (526, 525, 524, 523, 521, 517, 516, 515, 514, 527, 552, 553, 554, 555, 556)');
                    SELECT * INTO #SBolsaAluno FROM OPENQUERY([DTOTVS02], 'SELECT DISTINCT RA, CODCONTRATO, ORDEMBOLSA, CODBOLSA, CODCOLIGADA, DATACONCESSAO, ATIVA, IDPERLET FROM SBOLSAAluno (NOLOCK) WHERE IDPERLET IN (526, 525, 524, 523, 521, 517, 516, 515, 514, 527, 552, 553, 554, 555, 556)');
                    SELECT * INTO #SBolsa FROM OPENQUERY([DTOTVS02], 'SELECT DISTINCT * FROM SBOLSA (NOLOCK)');

                    -- Bloco principal de consolidação dos dados
                    SELECT 
                        MAT.PERIODO COLLATE DATABASE_DEFAULT AS PERIODO, 
                        MAT.UNIDADE COLLATE DATABASE_DEFAULT AS UNIDADE, 
                        MAT.TIPO_CURSO COLLATE DATABASE_DEFAULT AS TIPO_CURSO, 
                        MAT.CODPERLET COLLATE DATABASE_DEFAULT AS CODPERLET, 
                        MAT.IDPERLET,
                        MAT.FORMA_INGRESSO COLLATE DATABASE_DEFAULT AS FORMA_INGRESSO, 
                        MAT.DATA_MATRICULA,
                        MAT.CIDADE COLLATE DATABASE_DEFAULT AS CIDADE, 
                        MAT.ESTADO COLLATE DATABASE_DEFAULT AS ESTADO, 
                        MAT.POLO COLLATE DATABASE_DEFAULT AS POLO, 
                        MAT.CODCURSO COLLATE DATABASE_DEFAULT AS CODCURSO,
                        MAT.CURSO COLLATE DATABASE_DEFAULT AS CURSO,
                        MAT.RA COLLATE DATABASE_DEFAULT AS RA, 
                        MAT.NOME COLLATE DATABASE_DEFAULT AS NOME, 
                        MAT.TELEFONE COLLATE DATABASE_DEFAULT AS TELEFONE, 
                        MAT.EMAIL COLLATE DATABASE_DEFAULT AS EMAIL, 
                        MAT.TURNO COLLATE DATABASE_DEFAULT AS TURNO,
                        MAT.CPF COLLATE DATABASE_DEFAULT AS CPF, 
                        MAT.IDHABILITACAOFILIAL, 
                        MAT.NUMERO_INSCRICAO,
                        IIF(
                            MAT.STATUS IN ('Pré matriculado') AND (MAT.RA IS NULL OR PSSTATUSAPROVACAO.DESCRICAO != 'APROVADO'),'N',
                            IIF(
                                MAT.STATUS IN ('Pré matriculado') AND MAT.RA IS NOT NULL AND PSSTATUSAPROVACAO.DESCRICAO = 'APROVADO','N-DOC',
                                IFF(
                                    MAT.STATUS IN ('Pré matriculado') AND MAT.RA IS NOT NULL AND PSSTATUSAPROVACAO.DESCRICAO = 'DOCUMENTAÇÃO INVÁLIDA','I-DOC',
                                    'S'
                                )
                            )
                        ) COLLATE DATABASE_DEFAULT AS APROVADO
                        --IIF(PSSTATUSAPROVACAO.DESCRICAO = 'APROVADO', 'SIM','NÃO') COLLATE DATABASE_DEFAULT AS APROVADO,
                        CASE WHEN MAT.STATUS LIKE '%Transf%' THEN 'Matriculado' ELSE MAT.STATUS END COLLATE DATABASE_DEFAULT AS STATUS,
                        ISNULL(INSC.IDCONSULTOR, PSLEAD.CONSULTORORIGEM) COLLATE DATABASE_DEFAULT AS CUPOM_PROMOCIONAL,
                        PSBOLSA_GI.NOME COLLATE DATABASE_DEFAULT AS CONVENIO_PS,
                        M_MIDIA.DESCRICAO COLLATE DATABASE_DEFAULT AS DESCRICAO_MIDIA,
                        PSEMPRESA.NOMEFANTASIA COLLATE DATABASE_DEFAULT AS EMPRESA_PARCEIRA,
                        PSINSTITUICAOENSINOMEDIO.COLEGIO COLLATE DATABASE_DEFAULT AS COLEGIO,
                        (SELECT TOP 1 PS.RECCREATEDON FROM dbpsfam..PSLEAD ps WITH (NOLOCK) WHERE ps.CODPSINSCRICAO = PSINSCRICAO.CODPSINSCRICAO ORDER BY ps.RECCREATEDON) AS DATA_INSCRICAO,
                        CAST(PSINSCRICAO.RECCREATEDON AS DATE) AS DATA_INSCRICAO_COMP,
                        CAST(PSAPROVACAO.RECCREATEDON AS DATE) AS DATAAPROVACAO,
                        CAST(PSCONTRATO.RECCREATEDON AS DATE) AS DT_PRE_MATRICULA,
                        PSPESSOA.DTNASCIMENTO, 
                        PSPESSOA.SEXO COLLATE DATABASE_DEFAULT AS SEXO, 
                        PSPESSOA.ENSINOMEDIOEJA,
                        PSPESSOA.SERIE, 
                        PSPESSOA.ESTADONATAL COLLATE DATABASE_DEFAULT AS ESTADONATAL,
                        PSENDERECO.CIDADE COLLATE DATABASE_DEFAULT AS CIDADEE, 
                        PSENDERECO.ENDERECO COLLATE DATABASE_DEFAULT AS RUA, 
                        PSENDERECO.CEP COLLATE DATABASE_DEFAULT AS CEP,
                        PSCORRACA.NOME COLLATE DATABASE_DEFAULT AS ETNIA,
                        PSLEAD.UTMCAMPAIGN COLLATE DATABASE_DEFAULT AS UTMCAMPAIGN, 
                        PSLEAD.UTMMEDIUM COLLATE DATABASE_DEFAULT AS UTMMEDIUM, 
                        PSLEAD.UTMSOURCE COLLATE DATABASE_DEFAULT AS UTMSOURCE, 
                        PSLEAD.CONSULTORORIGEM COLLATE DATABASE_DEFAULT AS CONSULTORORIGEM,
                        VIITF.INSTITUICAO COLLATE DATABASE_DEFAULT AS INSTITUICAO_ORIGEM,
                        PSPROGRAMAPARCEIRO.CNPJ COLLATE DATABASE_DEFAULT AS CNPJ, 
                        PSPROGRAMAPARCEIRO.RAZAOSOCIAL COLLATE DATABASE_DEFAULT AS RAZAOSOCIAL,
                        PSCONSULTORPARCEIRO.NOME COLLATE DATABASE_DEFAULT AS NOME_CONSULTOR_PARCEIRO,
                        PSSISTEMA.NOME COLLATE DATABASE_DEFAULT AS IDENTIFICACAO,
                        SMATRICPL.DTSOLICITACAOALTERACAO,
                        SLOGPLETIVO.DTALTERACAO,
                        CASE WHEN ISNULL(MAT.CUPOM_PROMOCIONAL, PSLEAD.IDCONSULTOR) LIKE '%campanha_modo_turbo%' THEN 'campanha_modo_turbo' ELSE '-' END COLLATE DATABASE_DEFAULT AS CAMPANHA,
                        (SELECT TOP 1 ML.PERIODO FROM DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS_FAM_GI ML (NOLOCK) WHERE ML.RA COLLATE Latin1_General_CI_AS = MAT.RA AND ML.IDPERLET = MAT.IDPERLET AND ML.CODCURSO COLLATE Latin1_General_CI_AS = MAT.CODCURSO ORDER BY ML.DTMATRICULA) AS PERIODO_ENTRADA,
                        CONVERT(date, PSREQENEM.RECCREATEDON, 103) AS DATA_ENEM,
                        PSREQENEM.ANO AS ANO_REALIZACAO_ENEM,
                        SBOLSAALUNO.DATACONCESSAO AS DATACONCESSAO,
                        ROW_NUMBER() OVER(PARTITION BY MAT.RA, MAT.CODCURSO ORDER BY SBOLSAALUNO.DATACONCESSAO DESC) AS ORDEM,
                        ROW_NUMBER() OVER(PARTITION BY MAT.RA, MAT.CURSO ORDER BY MAT.IDHABILITACAOFILIAL) AS ROW_NUM
                    INTO #MatriculasBase
                    FROM {database}..VW_GI_FAM_MATRICULAS MAT (NOLOCK)
                    LEFT JOIN DBPSFAM..PSINSCRICAO INSC (NOLOCK) ON INSC.RA COLLATE SQL_LATIN1_GENERAL_CP1_CI_AI = MAT.RA AND INSC.IDPERLET = MAT.IDPERLET
                    LEFT JOIN DBPSFAM..PSINSCRICAO PSINSCRICAO (NOLOCK) ON PSINSCRICAO.CODPSINSCRICAO = MAT.NUMERO_INSCRICAO AND MAT.CODCURSO COLLATE SQL_LATIN1_GENERAL_CP1_CI_AI = PSINSCRICAO.CODCURSO AND MAT.IDPERLET = PSINSCRICAO.IDPERLET
                    LEFT JOIN DBPSFAM..PSPESSOA PSPESSOA (NOLOCK) ON PSPESSOA.CODPSPESSOA = PSINSCRICAO.CODPSPESSOA
                    LEFT JOIN DBPSFAM..PSLEAD PSLEAD (NOLOCK) ON PSLEAD.CODPSINSCRICAO = INSC.CODPSINSCRICAO
                    LEFT JOIN DBPSFAM..PSBOLSA PSBOLSA_GI (NOLOCK) ON PSBOLSA_GI.CODCOLIGADA = PSINSCRICAO.CODCOLIGADA AND PSBOLSA_GI.CODBOLSA = PSINSCRICAO.CODBOLSA
                    LEFT JOIN DBPSFAM..PSAPROVACAO PSAPROVACAO (NOLOCK) ON PSAPROVACAO.CODCOLIGADA = PSINSCRICAO.CODCOLIGADA AND PSAPROVACAO.CODPSAPROVACAO = PSINSCRICAO.CODPSAPROVACAO
                    LEFT JOIN DBPSFAM..PSSTATUSAPROVACAO (NOLOCK) ON PSSTATUSAPROVACAO.CODPSSTATUSAPROVACAO = PSAPROVACAO.CODPSSTATUSAPROVACAO
                    LEFT JOIN DBPSFAM..PSCONTRATO (NOLOCK) ON PSCONTRATO.CODPSINSCRICAO = MAT.NUMERO_INSCRICAO AND PSCONTRATO.STATUS = 1 AND PSCONTRATO.IDHABILITACAOFILIAL = MAT.IDHABILITACAOFILIAL
                    LEFT JOIN DBPSFAM..PSENDERECO (NOLOCK) ON PSENDERECO.CODPSPESSOA = PSPESSOA.CODPSPESSOA
                    LEFT JOIN DBPSFAM..PSCORRACA (NOLOCK) ON PSCORRACA.CODPSCORRACA = PSPESSOA.CODPSCORRACA
                    LEFT JOIN DBPSFAM..PSSISTEMA (NOLOCK) ON PSSISTEMA.CODPSSISTEMA = PSINSCRICAO.CODPSSISTEMA
                    LEFT JOIN {database}..TB_GI_FAM_LEADS_MIDIA M_MIDIA (NOLOCK) ON M_MIDIA.NOME COLLATE LATIN1_GENERAL_CI_AS = MAT.NOME AND M_MIDIA.CODPSINSCRICAO = MAT.NUMERO_INSCRICAO AND M_MIDIA.CODPSLEAD = PSLEAD.CODPSLEAD
                    LEFT JOIN {database}..TB_GI_INSCRICOES_IES_TRANSF_PORTADOR_INSC VIITF (NOLOCK) ON VIITF.NUMERO_INSCRICAO = MAT.NUMERO_INSCRICAO AND VIITF.IDPERLET = MAT.IDPERLET
                    LEFT JOIN DBPSFAM..PSBOLSADOCUMENTOVALIDACAO VAL (NOLOCK) ON VAL.CODCOLIGADA = INSC.CODCOLIGADA AND VAL.CODPSINSCRICAO = INSC.CODPSINSCRICAO
                    LEFT JOIN DBPSFAM..PSEMPRESA PSEMPRESA (NOLOCK) ON VAL.CODCOLIGADA = PSEMPRESA.CODCOLIGADA AND VAL.DOCUMENTO = REPLACE(REPLACE(REPLACE(PSEMPRESA.CNPJ,'.',''),'-',''),'/','')
                    LEFT JOIN DBPSFAM..PSINSTITUICAOENSINOMEDIO PSINSTITUICAOENSINOMEDIO (NOLOCK) ON PSINSTITUICAOENSINOMEDIO.CODPSUSUARIO = PSPESSOA.CODPSUSUARIO
                    LEFT JOIN DBPSFAM..PSCONSULTORPARCEIRO PSCONSULTORPARCEIRO (NOLOCK) ON RTRIM(LTRIM(SUBSTRING(PSCONSULTORPARCEIRO.IDCONSULTOR, CHARINDEX('_', PSCONSULTORPARCEIRO.IDCONSULTOR, 1) + 1, 100))) = RTRIM(LTRIM(SUBSTRING(ISNULL(PSLEAD.CONSULTORORIGEM, PSLEAD.IDCONSULTOR), CHARINDEX('_', ISNULL(PSLEAD.CONSULTORORIGEM, PSLEAD.IDCONSULTOR), 1) + 1, 100)))
                    LEFT JOIN DBPSFAM..PSPROGRAMAPARCEIRO PSPROGRAMAPARCEIRO (NOLOCK) ON PSPROGRAMAPARCEIRO.CODPSPROGRAMAPARCEIRO = PSCONSULTORPARCEIRO.CODPSPROGRAMAPARCEIRO
                    LEFT JOIN DBPSFAM..PSREQUISITOS (NOLOCK) ON PSREQUISITOS.CODPSINSCRICAO = MAT.NUMERO_INSCRICAO AND PSREQUISITOS.CODCOLIGADA = 1
                    LEFT JOIN DBPSFAM..PSREQENEM (NOLOCK) ON PSREQENEM.CODPSREQUISITOS = PSREQUISITOS.CODPSREQUISITOS
                    LEFT JOIN #SMatricPL SMATRICPL ON SMATRICPL.RA COLLATE SQL_LATIN1_GENERAL_CP1_CI_AI = MAT.RA AND SMATRICPL.IDPERLET = MAT.IDPERLET
                    LEFT JOIN #SLogPletivo SLOGPLETIVO ON SLOGPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA AND SLOGPLETIVO.RA = SMATRICPL.RA AND SLOGPLETIVO.IDPERLET = SMATRICPL.IDPERLET AND SLOGPLETIVO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL AND SLOGPLETIVO.CODSTATUS = SMATRICPL.CODSTATUS AND SMATRICPL.CODSTATUS = 12
                    LEFT JOIN #SBolsaAluno SBOLSAALUNO ON SBOLSAALUNO.RA = MAT.RA COLLATE SQL_LATIN1_GENERAL_CP1_CI_AI AND SBOLSAALUNO.IDPERLET = MAT.IDPERLET AND SBOLSAALUNO.ORDEMBOLSA = 5 AND SBOLSAALUNO.ATIVA = 'S'
                    WHERE MAT.CODPERLET IN ('2026/1','E2026/1','S2026/1','SP2026/1','2026/2','E2026/2','S2026/2','SP2026/2','2027/1','E2027/1','S2027/1','SP2027/1');
                """
                cursor.execute(query_setup)
            
            # PARTE 2: Apenas o dataset final (Consumo via Pandas)
            query_select = f"""
                SET NOCOUNT ON;
                
                WITH CTE_UNION_FINAL AS (
                    SELECT 
                        B.PERIODO, B.UNIDADE, B.TIPO_CURSO, B.CODPERLET, B.IDPERLET, B.FORMA_INGRESSO, B.DATA_MATRICULA,
                        B.CIDADE, B.ESTADO, B.POLO, B.CODCURSO, B.CURSO, B.RA, B.NOME, B.TELEFONE, B.EMAIL, B.TURNO, B.CPF,
                        B.IDHABILITACAOFILIAL, B.NUMERO_INSCRICAO, B.APROVADO, B.STATUS, B.CUPOM_PROMOCIONAL,
                        B.DESCRICAO_MIDIA AS DESCRICAO, B.EMPRESA_PARCEIRA, B.COLEGIO, 
                        B.DATA_INSCRICAO, B.DATA_INSCRICAO_COMP, B.DATAAPROVACAO, B.DT_PRE_MATRICULA, B.DTNASCIMENTO, 
                        B.SEXO, B.ENSINOMEDIOEJA, B.SERIE, B.ESTADONATAL, B.CIDADEE, B.RUA, B.CEP, B.ETNIA,
                        B.UTMCAMPAIGN, B.UTMMEDIUM, B.UTMSOURCE, B.CONSULTORORIGEM, B.INSTITUICAO_ORIGEM, B.CNPJ, B.RAZAOSOCIAL,
                        B.NOME_CONSULTOR_PARCEIRO, B.IDENTIFICACAO, B.DTSOLICITACAOALTERACAO, B.DTALTERACAO, B.CAMPANHA,
                        B.PERIODO_ENTRADA, B.ORDEM, B.ROW_NUM,
                        B.DATA_ENEM, B.ANO_REALIZACAO_ENEM, B.DATACONCESSAO,
                        PG.FORMA_PG COLLATE DATABASE_DEFAULT AS FORMA_PG,
                        CASE WHEN B.CURSO = 'Medicina' THEN CAST(PG.DATA_PAGAMENTO AS DATE) ELSE NULL END AS DT_PG_TAXA_INSC,
                        ISNULL(B.CONVENIO_PS, BOL.NOME) COLLATE DATABASE_DEFAULT AS CONVENIO_PS,
                        IIF(BOL.NOME IN ('MATRÍCULA R$ 99,00','MATRÍCULA R$ 79,00','ISENÇÃO DE MENSALIDADE'), 1, 0) AS CLASSBOLSA2

                    FROM #MatriculasBase B
                    LEFT JOIN DB_INFO_GERENCIAIS_FAM..VW_GI_FAM_TRANSACAO_PGTO PG (NOLOCK) ON B.CPF = PG.CPF COLLATE DATABASE_DEFAULT AND PG.RA = B.RA COLLATE DATABASE_DEFAULT AND PG.CODPSINSCRICAO = B.NUMERO_INSCRICAO AND B.IDPERLET = PG.IDPERLET
                    LEFT JOIN DB_INFO_GERENCIAIS_FAM..TB_BI_MATRICULAS MAT (NOLOCK) ON MAT.RA COLLATE DATABASE_DEFAULT = B.RA COLLATE DATABASE_DEFAULT AND MAT.CURSO = B.CODCURSO AND B.CODPERLET COLLATE DATABASE_DEFAULT = MAT.CODPERLET COLLATE DATABASE_DEFAULT AND MAT.BOLSAATIVA = 'S' AND MAT.CODBOLSA <> 318
                    LEFT JOIN #SBolsa BOL ON BOL.CODBOLSA COLLATE SQL_LATIN1_GENERAL_CP1_CI_AI = MAT.CODBOLSA
                    WHERE B.ORDEM = 1 AND B.ROW_NUM = 1
                        AND B.STATUS <> 'PRÉ MATRICULADO'

                    UNION ALL
                                
                    SELECT 
                        PERIODO COLLATE DATABASE_DEFAULT, UNIDADE COLLATE DATABASE_DEFAULT, TIPO_CURSO COLLATE DATABASE_DEFAULT, CODPERLET COLLATE DATABASE_DEFAULT, NULL, FORMA_INGRESSO COLLATE DATABASE_DEFAULT, DATA_MATRICULA, 
                        CIDADE COLLATE DATABASE_DEFAULT, ESTADO COLLATE DATABASE_DEFAULT, POLO COLLATE DATABASE_DEFAULT, CODCURSO COLLATE DATABASE_DEFAULT, CURSO COLLATE DATABASE_DEFAULT, RA COLLATE DATABASE_DEFAULT, NOME COLLATE DATABASE_DEFAULT, TELEFONE COLLATE DATABASE_DEFAULT, EMAIL COLLATE DATABASE_DEFAULT, TURNO COLLATE DATABASE_DEFAULT, CPF COLLATE DATABASE_DEFAULT, 
                        IDHABILITACAOFILIAL, NUMERO_INSCRICAO, APROVADO COLLATE DATABASE_DEFAULT, STATUS COLLATE DATABASE_DEFAULT, CUPOM_PROMOCIONAL COLLATE DATABASE_DEFAULT, 
                        DESCRICAO COLLATE DATABASE_DEFAULT, EMPRESA_PARCEIRA COLLATE DATABASE_DEFAULT, COLEGIO COLLATE DATABASE_DEFAULT, 
                        DATA_INSCRICAO, DATA_INSCRICAO_COMP, DATAAPROVACAO, DT_PRE_MATRICULA, DTNASCIMENTO, 
                        SEXO COLLATE DATABASE_DEFAULT, ENSINOMEDIOEJA, SERIE, ESTADONATAL COLLATE DATABASE_DEFAULT, CIDADEE COLLATE DATABASE_DEFAULT, RUA COLLATE DATABASE_DEFAULT, CEP COLLATE DATABASE_DEFAULT, ETNIA COLLATE DATABASE_DEFAULT, 
                        UTMCAMPAIGN COLLATE DATABASE_DEFAULT, UTMMEDIUM COLLATE DATABASE_DEFAULT, UTMSOURCE COLLATE DATABASE_DEFAULT, CONSULTORORIGEM COLLATE DATABASE_DEFAULT, INSTITUICAO_ORIGEM COLLATE DATABASE_DEFAULT, CNPJ COLLATE DATABASE_DEFAULT, RAZAOSOCIAL COLLATE DATABASE_DEFAULT, 
                        NOME_CONSULTOR_PARCEIRO COLLATE DATABASE_DEFAULT, IDENTIFICACAO COLLATE DATABASE_DEFAULT, DTSOLICITACAOALTERACAO, DTALTERACAO, CAMPANHA COLLATE DATABASE_DEFAULT, 
                        PERIODO_ENTRADA, 1, 1, 
                        DATA_ENEM, ANO_REALIZACAO_ENEM,
                        DATACONCESSAO,
                        FORMA_PG COLLATE DATABASE_DEFAULT, 
                        DT_PG_TAXA_INSC,
                        CONVÊNIO COLLATE DATABASE_DEFAULT AS CONVENIO_PS, 
                        CLASSBOLSA2
                    FROM DB_INFO_GERENCIAIS_FAM..TB_GI_PRE_MAT_FAM (NOLOCK)
                )
                SELECT 
                    PERIODO, UNIDADE, TIPO_CURSO, CODPERLET, FORMA_INGRESSO, DATA_MATRICULA, CIDADE, ESTADO,
                    MAX(APROVADO) AS APROVADO, POLO, CODCURSO, CURSO, 
                    STATUS, CUPOM_PROMOCIONAL, MAX(CONVENIO_PS) AS CONVÊNIO_ORIGEM, MIN(CONVENIO_PS) AS CONVÊNIO_ATUAL, 
                    NUMERO_INSCRICAO, RA, NOME, TELEFONE, EMAIL, TURNO, 
                    CONSULTORORIGEM, CPF, DESCRICAO, EMPRESA_PARCEIRA, COLEGIO, DATA_INSCRICAO, DATA_INSCRICAO_COMP,
                    DATAAPROVACAO, DT_PRE_MATRICULA, MAX(DT_PG_TAXA_INSC) AS DT_PG_TAXA_INSC, DTNASCIMENTO, 
                    CIDADEE, RUA, ESTADONATAL, SEXO, ETNIA, CEP, CAMPANHA, MAX(PERIODO_ENTRADA) AS PERIODO_ENTRADA, 
                    INSTITUICAO_ORIGEM, CNPJ, RAZAOSOCIAL, NOME_CONSULTOR_PARCEIRO, DTSOLICITACAOALTERACAO, DTALTERACAO, 
                    IDENTIFICACAO, UTMCAMPAIGN, UTMMEDIUM, UTMSOURCE,
                        CASE 
                            WHEN FORMA_PG LIKE '%Cartão%' THEN 'Cartão'
                            WHEN FORMA_PG LIKE '%PIX%' THEN 'PIX'
                            ELSE 'Boleto' 
                        END AS FORMA_PG,
                    MAX(DATACONCESSAO) AS DATACONCESSAO_1, MIN(DATACONCESSAO) AS DATACONCESSAO_2, DATA_ENEM, IDHABILITACAOFILIAL, ANO_REALIZACAO_ENEM, 
                    ENSINOMEDIOEJA, SERIE, ROW_NUM
                FROM CTE_UNION_FINAL
                WHERE CLASSBOLSA2 = 0
                GROUP BY 
                    PERIODO, UNIDADE, TIPO_CURSO, CODPERLET, FORMA_INGRESSO, DATA_MATRICULA, CIDADE, ESTADO, POLO, CODCURSO, CURSO, STATUS,
                    CUPOM_PROMOCIONAL, NUMERO_INSCRICAO, RA, NOME, TELEFONE, EMAIL, TURNO, CONSULTORORIGEM, CPF,
                    DESCRICAO, EMPRESA_PARCEIRA, COLEGIO, DATA_INSCRICAO, DATA_INSCRICAO_COMP, DATAAPROVACAO, DT_PRE_MATRICULA,
                    DTNASCIMENTO, CIDADEE, RUA, ESTADONATAL, SEXO, ETNIA, CEP, CAMPANHA, INSTITUICAO_ORIGEM, CNPJ,
                    RAZAOSOCIAL, NOME_CONSULTOR_PARCEIRO, DTSOLICITACAOALTERACAO, DTALTERACAO, IDENTIFICACAO,
                    UTMCAMPAIGN, UTMMEDIUM, UTMSOURCE, FORMA_PG, DATA_ENEM, IDHABILITACAOFILIAL, ANO_REALIZACAO_ENEM,
                    ENSINOMEDIOEJA, SERIE, ROW_NUM
                OPTION (MAXDOP 2, MIN_GRANT_PERCENT = 25);
            """
            
            # Executa apenas o select consolidado via pandas
            fam_matriculas = pd.read_sql(query_select, conn)

    except pyodbc.Error as e:
        print(f"Erro: Falha na execução da query ou Stored Procedures.\nDetalhes: {e}", file=sys.stderr)
        sys.exit(1)

    # ==============================================================================
    # EXPORTAÇÃO E CARGA DE ARQUIVOS (SHAREPOINT)
    # ==============================================================================
    # Tenta realizar o overwrite da planilha no ambiente da Crefisa
    try:
        sp_crefisa.salvar_dataframe(fam_matriculas, '/02 - Marketing/12 - FAM Matriculas', 'fam_matriculas.xlsx')
    except Exception as e:
        print(f"Erro de Integração: Falha ao salvar arquivo no SharePoint (Crefisa).\nDetalhes: {e}", file=sys.stderr)
        sys.exit(1)

    # Tenta realizar o overwrite da planilha no ambiente da FAM
    try:
        sp_fam.salvar_dataframe(fam_matriculas, '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/11 - FAM Matriculas', 'fam_matriculas.xlsx')
    except Exception as e:
        print(f"Erro de Integração: Falha ao salvar arquivo no SharePoint (FAM).\nDetalhes: {e}", file=sys.stderr)
        sys.exit(1)

# Ponto de entrada padrão: só roda a extração se o script não for importado como módulo
if __name__ == "__main__":
    processar_etl()