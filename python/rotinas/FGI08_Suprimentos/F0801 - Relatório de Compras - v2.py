#!/usr/bin/env python
# coding: utf-8

"""
Created on 11-09-2026

@author: Luis Eduardo Lazarim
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
codigo_rotina = 'F0801'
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

	df_compras = pd.read_sql(f"""SELECT * FROM OPENQUERY ([{database}],'
    DECLARE @DT_INICIAL DATE
    SET @DT_INICIAL = ''2023-01-01''
    --DECLARE @DT_FINAL DATE
    --SET @DT_FINAL = ''2026-05-21''
    SELECT
    M1.CODCOLIGADA [COLIGADA]
    ,M1.CODFILIAL [FILIAL]
    ,M1.IDMOV [SOLICITACAO]
    ,M1.NUMEROMOV [MOVIMENTO]
    ,CAST(M1.DATAEMISSAO AS DATE) [DTEMISSAO_SOLICITACAO]
    ,U1.NOME [SOLICITANTE]
    ,REPLACE(TRANSLATE(CONVERT(VARCHAR(MAX), COALESCE(HM.HISTORICOCURTO, HM.HISTORICOLONGO, '''')), CHAR(13)+CHAR(10)+CHAR(9)+'';'', ''    ''),''    '', '' '') [HISTÓRICO]
    ,I1.NUMEROSEQUENCIAL [SEQUENCIAL]
    ,P.CODIGOPRD [CODPRODUTO]
    ,P.NOMEFANTASIA [PRODUTO]
    ,REPLACE(TRANSLATE(CONVERT(VARCHAR(MAX), COALESCE(HI.HISTORICOCURTO, HI.HISTORICOLONGO, '''')), CHAR(13)+CHAR(10)+CHAR(9)+'';'', ''    ''),''    '', '' '') [DESCRICAO_PRODUTO]
    ,I1.QUANTIDADEORIGINAL [QUANTIDADE_SOLICITADA]
    ,I1.CODUND [UNIDADE]
    ,I1.QUANTIDADECONCLUIDA [QUANTIDADE_CANCELADA]
    ,CC.CODCCUSTO
    ,CC.NOME [CENTRO_CUSTO]
    ,CASE M1.STATUS
        WHEN ''C'' THEN ''Cancelado''
        WHEN ''A'' THEN ''Pendente''
        WHEN ''F'' THEN ''Recebido''
        WHEN ''G'' THEN ''Parcialmente Recebido''
    END [STATUSMOV]
    ,CASE A1.CODSTATUS 
        WHEN ''A'' THEN ''Em Andamento''
        WHEN ''C'' THEN ''Cancelado''
        WHEN ''D'' THEN ''Despertado''
        WHEN ''E'' THEN ''Agendado Responder''
        WHEN ''F'' THEN ''Confirmado''
        WHEN ''G'' THEN ''Agendado''
        WHEN ''M'' THEN ''Modelo''
        WHEN ''O'' THEN ''Concluído a confirmar''
        WHEN ''R'' THEN ''Concluído''
        WHEN ''T'' THEN ''Aguardando Terceiros''
        WHEN ''U'' THEN ''Concluído automático''
        WHEN ''V'' THEN ''Avaliado''
    END [STATUSATEND]
    ,AP1.NOME [APROVADOR_SOLICITACAO]
    ,M2.NUMEROMOV [PEDIDO]
    ,CAST(M2.DATAEMISSAO AS DATE) [DTEMISSAO_PEDIDO]
    ,I2.QUANTIDADEORIGINAL [QUANTIDADE_PEDIDO]
    ,I2.PRECOUNITARIO [VALOR_UNITÁRIO]
    ,I2.VALORLIQUIDO SUBTOTAL
    ,I2.QUANTIDADECONCLUIDA [QUANTIDADE_EXTORNADA]
    ,CAST(M2.DATAENTREGA AS DATE) [DTENTREGA_ESTIMADA]
    ,C.NOME [COMPRADOR]
    ,M2.CODCFO
    ,F.NOME [FORNECEDOR]
    ,F.EMAIL [E-MAIL_FORNECEDOR]
    ,CASE M2.STATUS 
        WHEN ''C'' THEN ''Cancelado''
        WHEN ''A'' THEN ''Pendente''
        WHEN ''F'' THEN ''Recebido''
        WHEN ''G'' THEN ''Parcialmente Recebido''
    END [STATUS_PEDIDO]
    ,CASE 
        WHEN M2.STATUS = ''A'' THEN CASE WHEN DATEDIFF(DD,GETDATE(),M2.DATAENTREGA) < 0 THEN ''ATRASADO''ELSE ''EM DIA/NO PRAZO'' END 
        WHEN M2.STATUS = ''F'' THEN ''ENTREGUE''
        WHEN M2.STATUS = ''C'' THEN ''CANCELADO''
        WHEN M2.STATUS = ''G'' THEN ''PARCIALMENTE ENTREGUE''
    END [STATUS_ENTREGA]
    ,M3.NUMEROMOV [RECEBIMENTO_FISICO]
    ,CAST(M3.DATAEMISSAO AS DATE) [DTEMISSAO_RECEBIMENTO]
    ,I3.QUANTIDADEORIGINAL [QUANTIDADE_ENTREGUE]
    ,I3.QUANTIDADECONCLUIDA [QUANTIDADE_DEVOLVIDA]
    ,M3.DATASAIDA [DTENTRADA]
    ,CASE M3.STATUS 
        WHEN ''C'' THEN ''Cancelado''
        WHEN ''A'' THEN ''Pendente''
        WHEN ''F'' THEN ''Recebido''
        WHEN ''G'' THEN ''Parcialmente Recebido''
    END [STATUS_RECEBIMENTO]
    ,U3.NOME [RECEBEDOR]
    ,AP3.NOME [APROVADOR_ENTRADA]
    ,CASE A3.CODSTATUS 
        WHEN ''A'' THEN ''Em Andamento''
        WHEN ''C'' THEN ''Cancelado''
        WHEN ''D'' THEN ''Despertado''
        WHEN ''E'' THEN ''Agendado Responder''
        WHEN ''F'' THEN ''Confirmado''
        WHEN ''G'' THEN ''Agendado''
        WHEN ''M'' THEN ''Modelo''
        WHEN ''O'' THEN ''Concluído a confirmar''
        WHEN ''R'' THEN ''Concluído''
        WHEN ''T'' THEN ''Aguardando Terceiros''
        WHEN ''U'' THEN ''Concluído automático''
        WHEN ''V'' THEN ''Avaliado''
    END [STATUSAPROV]
    ,M4.NUMEROMOV [NOTA_FISCAL]
    ,M4.DATAEMISSAO [DTEMISSAO_NF]
    ,I4.QUANTIDADEORIGINAL [QUANTIDADE_FATURADA]
    ,M4.VALORLIQUIDOORIG [VALOR_TOTAL_NF]
    ,TCPG.NOME [FORMA PAGTO]
    ,FIN.NUMERODOCUMENTO
    ,FIN.DATAEMISSAO [DTEMISSAO]
    ,FIN.DATAPREVBAIXA [DTPREVISAO]
    ,FBX.DATABAIXA [DTPAGAMENTO]
    ,CASE WHEN FBX.VALORBAIXA = 0 AND FBX.DATABAIXA IS NOT NULL THEN FREL.VALORVINCULO ELSE FBX.VALORBAIXA END [VALOR BAIXADO]
    ,TPG.DESCFORMAPAGTO [FORMA BAIXA]
    FROM TMOV M1 (NOLOCK)
    INNER JOIN TITMMOV I1 (NOLOCK) ON M1.CODCOLIGADA = I1.CODCOLIGADA AND M1.IDMOV = I1.IDMOV
    INNER JOIN TPRODUTO P (NOLOCK) ON I1.CODCOLIGADA = P.CODCOLPRD AND I1.IDPRD = P.IDPRD
    INNER JOIN GUSUARIO U1 (NOLOCK) ON M1.USUARIOCRIACAO = U1.CODUSUARIO
    LEFT JOIN TMOVHISTORICO HM (NOLOCK) ON M1.CODCOLIGADA = HM.CODCOLIGADA AND M1.IDMOV = HM.IDMOV
    LEFT JOIN TITMMOVHISTORICO HI (NOLOCK) ON I1.CODCOLIGADA = HI.CODCOLIGADA AND I1.IDMOV = HI.IDMOV AND I1.NSEQITMMOV = HI.NSEQITMMOV
    LEFT JOIN GCCUSTO CC (NOLOCK) ON I1.CODCOLIGADA = CC.CODCOLIGADA AND I1.CODCCUSTO = CC.CODCCUSTO
    LEFT JOIN TMOVATEND MA1 (NOLOCK) ON M1.CODCOLIGADA = MA1.CODCOLIGADA AND M1.IDMOV = MA1.IDMOV
    LEFT JOIN HATENDIMENTOBASE A1 (NOLOCK) ON MA1.CODCOLIGADA = A1.CODCOLIGADA AND MA1.CODATENDIMENTO = A1.CODATENDIMENTO
    LEFT JOIN HATENDENTE AT1 (NOLOCK) ON A1.CODCOLIGADA = AT1.CODCOLIGADA AND A1.CODATENDENTERESP = AT1.CODATENDENTE
    LEFT JOIN PPESSOA AP1 (NOLOCK) ON  AT1.CODPESSOA = AP1.CODIGO
    LEFT JOIN TITMMOVRELAC R1 (NOLOCK) ON I1.CODCOLIGADA = R1.CODCOLORIGEM AND I1.IDMOV = R1.IDMOVORIGEM AND I1.NSEQITMMOV = R1.NSEQITMMOVORIGEM
    LEFT JOIN TITMMOV I2 (NOLOCK) ON R1.CODCOLDESTINO = I2.CODCOLIGADA AND R1.IDMOVDESTINO = I2.IDMOV AND R1.NSEQITMMOVDESTINO = I2.NSEQITMMOV
    LEFT JOIN TMOV M2 (NOLOCK) ON I2.CODCOLIGADA = M2.CODCOLIGADA AND I2.IDMOV = M2.IDMOV
    LEFT JOIN FCFO F (NOLOCK) ON M2.CODCOLCFO = F.CODCOLIGADA AND M2.CODCFO = F.CODCFO
    LEFT JOIN TITMMOVRELAC R2 (NOLOCK) ON I2.CODCOLIGADA = R2.CODCOLORIGEM AND I2.IDMOV = R2.IDMOVORIGEM AND I2.NSEQITMMOV = R2.NSEQITMMOVORIGEM
    LEFT JOIN TITMMOV I3 (NOLOCK) ON R2.CODCOLDESTINO = I3.CODCOLIGADA AND R2.IDMOVDESTINO = I3.IDMOV AND R2.NSEQITMMOVDESTINO = I3.NSEQITMMOV
    LEFT JOIN TMOV M3 (NOLOCK) ON I3.CODCOLIGADA = M3.CODCOLIGADA AND I3.IDMOV = M3.IDMOV
    LEFT JOIN GUSUARIO U3 (NOLOCK) ON M3.USUARIOCRIACAO = U3.CODUSUARIO
    LEFT JOIN TVEN C (NOLOCK) ON M2.CODCOLIGADA = C.CODCOLIGADA AND M2.CODVEN1 = C.CODVEN
    LEFT JOIN TMOVATEND MA3 (NOLOCK) ON M3.CODCOLIGADA = MA3.CODCOLIGADA AND M3.IDMOV = MA3.IDMOV
    LEFT JOIN HATENDIMENTOBASE A3 (NOLOCK) ON MA3.CODCOLIGADA = A3.CODCOLIGADA AND MA3.CODATENDIMENTO = A3.CODATENDIMENTO
    LEFT JOIN HATENDENTE AT3 (NOLOCK) ON A3.CODCOLIGADA = AT3.CODCOLIGADA AND A3.CODATENDENTERESP = AT3.CODATENDENTE
    LEFT JOIN PPESSOA AP3 (NOLOCK) ON  AT3.CODPESSOA = AP3.CODIGO
    LEFT JOIN TITMMOVRELAC R3 (NOLOCK) ON I3.CODCOLIGADA = R3.CODCOLORIGEM AND I3.IDMOV = R3.IDMOVORIGEM AND I3.NSEQITMMOV = R3.NSEQITMMOVORIGEM
    LEFT JOIN TITMMOV I4 (NOLOCK) ON R3.CODCOLDESTINO = I4.CODCOLIGADA AND R3.IDMOVDESTINO = I4.IDMOV AND R3.NSEQITMMOVDESTINO = I4.NSEQITMMOV
    LEFT JOIN TMOV M4 (NOLOCK) ON I4.CODCOLIGADA = M4.CODCOLIGADA AND I4.IDMOV = M4.IDMOV
    LEFT JOIN FLAN FIN (NOLOCK) ON FIN.CODCOLIGADA = M4.CODCOLIGADA AND	FIN.IDMOV = M4.IDMOV
    LEFT JOIN FLANBAIXA FBX (NOLOCK) ON FBX.CODCOLIGADA = FIN.CODCOLIGADA AND FBX.IDLAN = FIN.IDLAN
    LEFT JOIN TFORMAPAGTO TPG (NOLOCK) ON TPG.CODCOLIGADA = FBX.CODCOLIGADA AND	TPG.IDFORMAPAGTO = FBX.IDFORMAPAGTO
    LEFT JOIN FRELLAN FREL (NOLOCK) ON FREL.CODCOLIGADA = FIN.CODCOLIGADA AND FREL.IDLAN = FIN.IDLAN
    LEFT JOIN TCPG (NOLOCK) ON TCPG.CODCOLIGADA = M4.CODCOLIGADA AND TCPG.CODCPG = M4.CODCPG
    WHERE 
    M1.CODTMV = ''1.1.01''
    AND M1.CODCOLIGADA = 1
    AND M1.DATAEMISSAO >= @DT_INICIAL 
    --AND M1.DATAEMISSAO <= @DT_FINAL
    AND (A1.CODSTATUS != ''C'' AND M1.STATUS != ''C'')
    AND (M2.CODTMV = ''1.1.02'' OR M2.CODTMV IS NULL)
    ORDER BY 5 DESC,2,8
    ')
	""", conn)

	# Feche a conexão
	conn.close()


	# ### Exportação dos dados

	# In[]:

	sp_fam.salvar_dataframe(df_compras,'/1 - Central de Atividades/1 - Periodico/9 - Planejamento Acadêmico e Suprimentos/2 - Suprimentos','Relatório de acompanhamento de compras.xlsx')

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