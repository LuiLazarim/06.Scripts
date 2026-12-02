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
codigo_rotina = 'F0803'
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

    df_pagamentos = pd.read_sql(f"""SELECT * FROM OPENQUERY ([{database}],'
    DECLARE @DT_INICIAL DATE
    SET @DT_INICIAL = ''2025-01-01''
    --DECLARE @DT_FINAL DATE
    --SET @DT_FINAL = ''2025-09-11''

    SELECT
        M1.CODCOLIGADA AS [COLIGADA]
        ,M1.CODFILIAL AS [FILIAL]
        ,M1.IDMOV AS [ID_MOV_ENTRADA]
        ,M1.NUMEROMOV AS [MOV_1_1_05]
        ,M1.DATAEMISSAO AS [DTEMISSAO_ENTRADA]
        ,U1.NOME AS [USUARIO_CRIACAO]
        ,REPLACE(TRANSLATE(CONVERT(VARCHAR(MAX), COALESCE(HM.HISTORICOCURTO, HM.HISTORICOLONGO, '''')), CHAR(13)+CHAR(10)+CHAR(9)+'';'', ''    ''),''    '', '' '') AS [HISTÓRICO]
        ,I1.NUMEROSEQUENCIAL AS [SEQUENCIAL]
        ,P.CODIGOPRD AS [CODPRODUTO]
        ,P.NOMEFANTASIA AS [PRODUTO]
        ,I1.QUANTIDADEORIGINAL AS [QUANTIDADE_ENTRADA]
        ,I1.CODUND AS [UNIDADE]
        ,CC.CODCCUSTO
        ,CC.NOME AS [CENTRO_CUSTO]
        ,F.NOME AS [FORNECEDOR]
        ,CASE M1.STATUS
            WHEN ''C'' THEN ''Cancelado''
            WHEN ''A'' THEN ''Pendente''
            WHEN ''F'' THEN ''Recebido''
            WHEN ''G'' THEN ''Parcialmente Recebido''
            WHEN ''N'' THEN ''Normal''
        END AS [STATUS_ENTRADA]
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
        END AS [STATUSATEND]
        ,AP1.NOME AS [APROVADOR_ENTRADA]
        ,M2.NUMEROMOV AS [NOTA_FISCAL_1_2_01]
        ,M2.DATAEMISSAO AS [DTEMISSAO_NF]
        ,I2.QUANTIDADEORIGINAL AS [QUANTIDADE_FATURADA]
        ,M2.VALORLIQUIDOORIG AS [VALOR_TOTAL_NF]
        ,FIN.NUMERODOCUMENTO
        ,FIN.DATAEMISSAO [DTEMISSAO_FIN]
        ,FIN.DATAPREVBAIXA [DTPREVISAO]
        ,FBX.DATABAIXA [DTPAGAMENTO]
        ,CASE 
            WHEN FBX.VALORBAIXA = 0 AND FBX.DATABAIXA IS NOT NULL THEN FREL.VALORVINCULO 
            ELSE FBX.VALORBAIXA 
        END [VALOR_BAIXADO]
        ,TPG.DESCFORMAPAGTO [FORMA_PAGTO]

    FROM TMOV M1 (NOLOCK)
        INNER JOIN TITMMOV I1 (NOLOCK) 
            ON M1.CODCOLIGADA = I1.CODCOLIGADA 
            AND M1.IDMOV = I1.IDMOV
        INNER JOIN TPRODUTO P (NOLOCK) 
            ON I1.CODCOLIGADA = P.CODCOLPRD 
            AND I1.IDPRD = P.IDPRD
        INNER JOIN GUSUARIO U1 (NOLOCK) 
            ON M1.USUARIOCRIACAO = U1.CODUSUARIO
        LEFT JOIN FCFO F (NOLOCK) 
            ON M1.CODCOLCFO = F.CODCOLIGADA 
            AND M1.CODCFO = F.CODCFO
        LEFT JOIN TMOVHISTORICO HM (NOLOCK) 
            ON M1.CODCOLIGADA = HM.CODCOLIGADA 
            AND M1.IDMOV = HM.IDMOV
        LEFT JOIN GCCUSTO CC (NOLOCK) 
            ON I1.CODCOLIGADA = CC.CODCOLIGADA 
            AND I1.CODCCUSTO = CC.CODCCUSTO
        LEFT JOIN TMOVATEND MA1 (NOLOCK) 
            ON M1.CODCOLIGADA = MA1.CODCOLIGADA 
            AND M1.IDMOV = MA1.IDMOV
        LEFT JOIN HATENDIMENTOBASE A1 (NOLOCK) 
            ON MA1.CODCOLIGADA = A1.CODCOLIGADA 
            AND MA1.CODATENDIMENTO = A1.CODATENDIMENTO
        LEFT JOIN HATENDENTE AT1 (NOLOCK) 
            ON A1.CODCOLIGADA = AT1.CODCOLIGADA 
            AND A1.CODATENDENTERESP = AT1.CODATENDENTE
        LEFT JOIN PPESSOA AP1 (NOLOCK) 
            ON  AT1.CODPESSOA = AP1.CODIGO
        LEFT JOIN TITMMOVRELAC R1 (NOLOCK) 
            ON I1.CODCOLIGADA = R1.CODCOLORIGEM 
            AND I1.IDMOV = R1.IDMOVORIGEM 
            AND I1.NSEQITMMOV = R1.NSEQITMMOVORIGEM
        LEFT JOIN TITMMOVRELAC R2 (NOLOCK)
            ON R1.CODCOLDESTINO = R2.CODCOLORIGEM
            AND R1.IDMOVDESTINO = R2.IDMOVORIGEM
            AND R1.NSEQITMMOVDESTINO = R2.NSEQITMMOVORIGEM
        LEFT JOIN TITMMOV I2 (NOLOCK) 
            ON COALESCE(R2.CODCOLDESTINO, R1.CODCOLDESTINO) = I2.CODCOLIGADA 
            AND COALESCE(R2.IDMOVDESTINO, R1.IDMOVDESTINO) = I2.IDMOV 
            AND COALESCE(R2.NSEQITMMOVDESTINO, R1.NSEQITMMOVDESTINO) = I2.NSEQITMMOV
        LEFT JOIN TMOV M2 (NOLOCK) 
            ON I2.CODCOLIGADA = M2.CODCOLIGADA 
            AND I2.IDMOV = M2.IDMOV
            AND M2.CODTMV IN (''1.1.10'',''1.2.01'', ''1.2.02'', ''1.2.03'', ''1.2.05'', ''1.2.06'', ''1.2.07'', ''1.2.08'', ''1.2.09'', ''1.2.13'', ''1.2.14'')
        LEFT JOIN FLAN FIN (NOLOCK)
            ON FIN.CODCOLIGADA = M2.CODCOLIGADA
            AND	FIN.IDMOV = M2.IDMOV
        LEFT JOIN FLANBAIXA FBX (NOLOCK)
            ON FBX.CODCOLIGADA = FIN.CODCOLIGADA
            AND	FBX.IDLAN = FIN.IDLAN
        LEFT JOIN TFORMAPAGTO TPG (NOLOCK)
            ON TPG.CODCOLIGADA = FBX.CODCOLIGADA
            AND	TPG.IDFORMAPAGTO = FBX.IDFORMAPAGTO
        LEFT JOIN FRELLAN FREL (NOLOCK)
            ON FREL.CODCOLIGADA = FIN.CODCOLIGADA
            AND	FREL.IDLAN = FIN.IDLAN
        LEFT JOIN TCPG (NOLOCK)
            ON TCPG.CODCOLIGADA = M2.CODCOLIGADA
            AND TCPG.CODCPG = M2.CODCPG
            
    WHERE 
        M1.CODTMV = ''1.1.05''
        AND M1.CODCOLIGADA = 1
        AND M1.DATAEMISSAO >= @DT_INICIAL 
        --AND M1.DATAEMISSAO <= @DT_FINAL
        AND (A1.CODSTATUS != ''C'' AND M1.STATUS != ''C'')

    ORDER BY 5 DESC
    ')
    """, conn)

    # Feche a conexão
    conn.close()


    # ### Exportação dos dados

    # In[]:

    sp_fam.salvar_dataframe(df_pagamentos,'/1 - Central de Atividades/1 - Periodico/9 - Planejamento Acadêmico e Suprimentos/2 - Suprimentos','Relatório de acompanhamento de implantação de pagamentos.xlsx')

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