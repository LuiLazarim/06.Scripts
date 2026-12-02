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
from io import BytesIO
import os
import psutil
import warnings
from datetime import datetime

# Inicializando variáveis de controle
dt_execucao = datetime.now()
codigo_rotina = 'F0802'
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

    df_contratos = pd.read_sql(f"""SELECT * FROM OPENQUERY ([{database}],'
    SELECT DISTINCT
        TCNT.CODCOLIGADA,
        TITMCNT.CODFILIALFAT,
        TCNT.IDCNT,
        TITMCNT.NUMEROSEQUENCIAL ''ITEM'',
        TITMCNT.CODCFO,
        FCFO.CGCCFO AS CNPJ,
        FCFO.NOME AS RAZSOCIALCLIFOR,
        FCFO.NOMEFANTASIA AS FANTANSIACLIFOR,
        TCNT.NOME AS NOMECONTRATO,
        REPLACE(REPLACE(REPLACE(
            CONVERT(VARCHAR(255), ISNULL(TCNTHISTORICO.HISTORICOLONGO,TCNTHISTORICO.HISTORICOCURTO)), 
            CHAR(13), '' ''), 
            CHAR(10), '' ''), 
            '';'', '' ''
        ) AS HISTORICO,
        TCNT.DATACONTRATO,
        TITMCNT.CODCCUSTO,
        GCCUSTO.NOME AS CENTROCUSTO,
        TITMCNT.QUANTIDADE ''PARCELA/QTDA'',
        TITMCNT.PRECOFATURAMENTO ''SALDO'',
        TTCN.DESCRICAO AS TIPOCONTRATO,
        TSTACNT.DESCRICAO AS STATUS,
        CASE TCNT.NATUREZA
            WHEN 0 THEN ''VENDA''
            WHEN 1 THEN ''COMPRA''
            WHEN 2 THEN ''AMBOS''
            WHEN 3 THEN ''ARRENDAMENTO MERCANTIL''
        END AS NATUREZA,
        TCNT.DATAINICIO,
        TCNT.DATAFIM,
        (SELECT 
            CONCAT(CODUSUARIO,'' - '',NOME) 
            FROM GUSUARIO (NOLOCK) 
            WHERE CODUSUARIO = TCNT.RECCREATEDBY
        ) AS USUARIOCRIACAO,
        TCNT.RECMODIFIEDON AS ULT_ALTER,
        (SELECT 
            CONCAT(CODUSUARIO,'' - '',NOME) 
            FROM GUSUARIO (NOLOCK) 
            WHERE CODUSUARIO = TCNT.RECMODIFIEDBY
        ) AS [USUARIOALTERACAO]

    FROM TCNT (NOLOCK)
        LEFT JOIN TCNTHISTORICO (NOLOCK) 
            ON TCNT.CODCOLIGADA = TCNTHISTORICO.CODCOLIGADA 
            AND TCNT.IDCNT = TCNTHISTORICO.IDCNT
        LEFT JOIN TTCN (NOLOCK)
            ON TCNT.CODCOLIGADA = TTCN.CODCOLIGADA 
            AND TCNT.CODTCN = TTCN.CODTCN
        INNER JOIN TSTACNT (NOLOCK) 
            ON TCNT.CODCOLIGADA =TSTACNT.CODCOLIGADA 
            AND TCNT.CODSTACNT = TSTACNT.CODSTACNT
        INNER JOIN TITMCNT (NOLOCK) 
            ON TCNT.CODCOLIGADA = TITMCNT.CODCOLIGADA 
            AND TCNT.IDCNT = TITMCNT.IDCNT
        LEFT JOIN GCCUSTO (NOLOCK)
            ON GCCUSTO.CODCOLIGADA = TITMCNT.CODCOLIGADA
            AND GCCUSTO.CODCCUSTO = TITMCNT.CODCCUSTO
        LEFT JOIN FCFO (NOLOCK) 
            ON TITMCNT.CODCOLIGADA = FCFO.CODCOLIGADA 
            AND TITMCNT.CODCFO = FCFO.CODCFO
    ORDER BY 1,3,4
    ')
    """, conn)

    df_medicoes = pd.read_sql(f"""SELECT * FROM OPENQUERY ([{database}],'
    SELECT  
        ITM.CODCOLIGADA [COLIGADA]
        ,ITC.CODFILIALFAT [FILIAL]
        ,TC.IDCNT [CONTRATO]
        ,FORN.CODCFO
        ,FORN.NOMEFANTASIA [FORNECEDOR]
        ,FORN.CGCCFO [CNPJ/CPF]
        ,ITC.DATAINICIO [DTINICIOCONTRATO]
        ,ITC.DATAFIM [DTFIMCONTRATO]
        ,COALESCE(ITC.CODCCUSTO, ITM.CODCCUSTO) [CODCCUSTO]
        ,COALESCE(CCF.NOME, CCM.NOME) [CCUSTO]
        ,ITC.NUMEROSEQUENCIAL [ITEM DO CONTRATO]
        ,ITMMED.NSEQMEDICAO [SEQUENCIA DA MEDICAO]
        ,ITMMED.QUANTIDADE
        ,ITMMED.VALOR [VALOR MEDICAO]
        ,ITMMED.DATA [DTMEDICAO]
        ,COALESCE(USRMED.NOME, ITMMED.RECCREATEDBY) [USUARIO MEDICAO]
        ,TP.NOMEFANTASIA [DESCRICAO DO ITEM]
        ,TP.TIPO
        ,TCPG.NOME [FORMA DE PAGAMENTO]
        ,MOV.NUMEROMOV [CODMEDICAO]
        ,CASE 
            WHEN COALESCE(MOV_N2.STATUS, MOV_N1.STATUS) = ''C'' OR MOV.STATUS = ''C'' THEN ''CANCELADO''
            WHEN MOV.CODTMV IS NULL THEN ''À FATURAR''
            WHEN (COALESCE(MOV_N2.STATUS, MOV_N1.STATUS) IN (''Q'',''F'') AND FBX.DATABAIXA IS NULL) OR COALESCE(MOV_N2.STATUS, MOV_N1.STATUS) = ''P'' OR MOV.STATUS = ''P'' THEN ''À PAGAR''
            WHEN COALESCE(MOV_N2.STATUS, MOV_N1.STATUS) IN (''Q'',''F'') AND FBX.DATABAIXA IS NOT NULL THEN ''PAGO'' 
            WHEN MOV.NUMEROMOV IS NOT NULL AND COALESCE(MOV_N2.CODTMV, MOV_N1.CODTMV) IS NOT NULL THEN ''FATURADO''
            ELSE NULL
        END [STATUS MEDICAO]
        ,FIN.NUMERODOCUMENTO
        ,FIN.DATAEMISSAO [DTEMISSAO]
        ,FIN.DATAPREVBAIXA [DTPREVISAO]
        ,FBX.DATABAIXA [DTPAGAMENTO]
        ,CASE 
            WHEN FBX.VALORBAIXA = 0 AND FBX.DATABAIXA IS NOT NULL THEN FREL.VALORVINCULO 
            ELSE FBX.VALORBAIXA 
        END [VALOR BAIXADO]
        ,TCPG.NOME [FORMA PAGTO]
    FROM TITMMOV ITM (NOLOCK)
        INNER JOIN TMOV MOV (NOLOCK) ON MOV.CODCOLIGADA = ITM.CODCOLIGADA AND MOV.IDMOV = ITM.IDMOV
        INNER JOIN TITMCNTMEDICAO ITMMED (NOLOCK) 
            ON ITMMED.CODCOLIGADA = ITM.CODCOLIGADA 
            AND ITMMED.IDCNT = ITM.IDCNT 
            AND ITMMED.NSEQITMCNT = ITM.NSEQITMCNT 
            AND ITMMED.NSEQMEDICAO = ITM.NSEQITMCNTMEDICAO
        LEFT JOIN GUSUARIO USRMED (NOLOCK)
            ON USRMED.CODUSUARIO = ITMMED.RECCREATEDBY
        INNER JOIN TITMCNT ITC (NOLOCK) 
            ON ITC.CODCOLIGADA = ITMMED.CODCOLIGADA 
            AND ITC.IDCNT = ITMMED.IDCNT 
            AND ITC.NSEQITMCNT = ITMMED.NSEQITMCNT
        INNER JOIN FCFO FORN (NOLOCK) 
            ON FORN.CODCOLIGADA = ITC.CODCOLIGADA 
            AND FORN.CODCFO = ITC.CODCFODEST
        LEFT JOIN GCCUSTO CCM (NOLOCK) 
            ON CCM.CODCOLIGADA = ITM.CODCOLIGADA 
            AND CCM.CODCCUSTO = ITM.CODCCUSTO
        LEFT JOIN GCCUSTO CCF (NOLOCK)
            ON CCF.CODCOLIGADA = ITC.CODCOLIGADA
            AND	CCF.CODCCUSTO = ITC.CODCCUSTO
        INNER JOIN TCNT TC (NOLOCK)
            ON TC.CODCOLIGADA = ITM.CODCOLIGADA
            AND	TC.IDCNT = ITM.IDCNT
        LEFT JOIN TITMMOVRELAC REL_N1 (NOLOCK)
            ON REL_N1.CODCOLORIGEM = ITM.CODCOLIGADA
            AND	REL_N1.IDMOVORIGEM = ITM.IDMOV
            AND	REL_N1.NSEQITMMOVORIGEM = ITM.NSEQITMMOV
        LEFT JOIN TITMMOV ITM_N1 (NOLOCK)
            ON ITM_N1.CODCOLIGADA = REL_N1.CODCOLDESTINO
            AND	ITM_N1.IDMOV = REL_N1.IDMOVDESTINO
            AND	ITM_N1.NSEQITMMOV = REL_N1.NSEQITMMOVDESTINO
        LEFT JOIN TMOV MOV_N1 (NOLOCK)
            ON MOV_N1.CODCOLIGADA = ITM_N1.CODCOLIGADA
            AND	MOV_N1.IDMOV = ITM_N1.IDMOV
        LEFT JOIN TITMMOVRELAC REL_N2 (NOLOCK)
            ON REL_N2.CODCOLORIGEM = ITM_N1.CODCOLIGADA
            AND REL_N2.IDMOVORIGEM = ITM_N1.IDMOV
            AND REL_N2.NSEQITMMOVORIGEM = ITM_N1.NSEQITMMOV
        LEFT JOIN TITMMOV ITM_N2 (NOLOCK)
            ON ITM_N2.CODCOLIGADA = REL_N2.CODCOLDESTINO
            AND ITM_N2.IDMOV = REL_N2.IDMOVDESTINO
            AND ITM_N2.NSEQITMMOV = REL_N2.NSEQITMMOVDESTINO
        LEFT JOIN TMOV MOV_N2 (NOLOCK)
            ON MOV_N2.CODCOLIGADA = ITM_N2.CODCOLIGADA
            AND MOV_N2.IDMOV = ITM_N2.IDMOV
        LEFT JOIN FLAN FIN (NOLOCK)
            ON FIN.CODCOLIGADA = COALESCE(MOV_N2.CODCOLIGADA, MOV_N1.CODCOLIGADA)
            AND	FIN.IDMOV = COALESCE(MOV_N2.IDMOV, MOV_N1.IDMOV)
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
            ON TCPG.CODCOLIGADA = ITC.CODCOLIGADA
            AND TCPG.CODCPG = ITC.CODCPG
        LEFT JOIN TPRODUTO TP (NOLOCK)
            ON TP.CODCOLPRD = ITC.CODCOLIGADA
            AND TP.IDPRD = ITC.IDPRD
    WHERE
        MOV.CODTMV = ''1.1.07''
        AND	FBX.DATACANCELBAIXA IS NULL

    UNION ALL

    SELECT 
        TC.CODCOLIGADA [COLIGADA]
        ,TC.CODFILIAL [FILIAL]
        ,TC.IDCNT [CONTRATO]
        ,FORN.CODCFO
        ,FORN.NOMEFANTASIA [FORNECEDOR]
        ,FORN.CGCCFO [CNPJ/CPF]
        ,ITC.DATAINICIO [DTINICIOCONTRATO]
        ,ITC.DATAFIM [DTFIMCONTRATO]
        ,COALESCE(ITC.CODCCUSTO, ITM.CODCCUSTO) [CODCCUSTO]
        ,COALESCE(CCF.NOME, CCM.NOME) [CCUSTO]
        ,ITMMED.NSEQITMCNT [ITEM DO CONTRATO]
        ,ITMMED.NSEQMEDICAO [SEQUENCIA DA MEDICAO]
        ,ITMMED.QUANTIDADE
        ,ITMMED.VALOR [VALOR MEDICAO]
        ,ITMMED.DATA [DTMEDICAO]
        ,COALESCE(USRMED.NOME, ITMMED.RECCREATEDBY) [USUARIO MEDICAO]
        ,TP.NOMEFANTASIA [DESCRICAO DO ITEM]
        ,TP.TIPO
        ,TCPG.NOME [FORMA DE PAGAMENTO]
        ,NULL [CODMEDICAO]
        ,''À FATURAR'' [STATUS MEDICAO]
        ,NULL [NUMERODOCUMENTO]
        ,NULL [DTEMISSAO]
        ,NULL [DTPREVISAO]
        ,NULL [DTPAGAMENTO]
        ,0 [VALOR BAIXADO]
        ,NULL [FORMA PAGTO]
    FROM TITMCNTMEDICAO ITMMED (NOLOCK)
        INNER JOIN TCNT TC (NOLOCK) 
            ON ITMMED.CODCOLIGADA = TC.CODCOLIGADA 
            AND ITMMED.IDCNT = TC.IDCNT
        LEFT JOIN GUSUARIO USRMED (NOLOCK)
            ON USRMED.CODUSUARIO = ITMMED.RECCREATEDBY
        INNER JOIN FCFO FORN (NOLOCK)
            ON FORN.CODCOLIGADA = TC.CODCOLIGADA
            AND FORN.CODCFO = TC.CODCFO
        INNER JOIN TITMCNT ITC (NOLOCK)
            ON ITC.CODCOLIGADA = ITMMED.CODCOLIGADA
            AND ITC.IDCNT = ITMMED.IDCNT
            AND ITC.NSEQITMCNT = ITMMED.NSEQITMCNT
        LEFT JOIN TITMMOV ITM (NOLOCK)
            ON ITMMED.CODCOLIGADA = ITM.CODCOLIGADA
            AND ITMMED.IDCNT = ITM.IDCNT
            AND ITMMED.NSEQITMCNT = ITM.NSEQITMCNT
            AND ITMMED.NSEQMEDICAO = ITM.NSEQITMCNTMEDICAO
        LEFT JOIN GCCUSTO CCM (NOLOCK)
            ON CCM.CODCOLIGADA = ITM.CODCOLIGADA
            AND	CCM.CODCCUSTO = ITM.CODCCUSTO
        LEFT JOIN GCCUSTO CCF (NOLOCK)
            ON CCF.CODCOLIGADA = ITC.CODCOLIGADA
            AND	CCF.CODCCUSTO = ITC.CODCCUSTO
        LEFT JOIN TCPG (NOLOCK)
            ON TCPG.CODCOLIGADA = ITC.CODCOLIGADA
            AND TCPG.CODCPG = ITC.CODCPG
        LEFT JOIN TPRODUTO TP (NOLOCK)
            ON TP.CODCOLPRD = ITC.CODCOLIGADA
            AND TP.IDPRD = ITC.IDPRD
    WHERE 
        ITM.IDMOV IS NULL 
    ORDER BY 1, 3, 15 DESC
    ')
    """, conn)

    conn.close()

    nomeDoArquivo = 'Relatório de acompanhamento de contratos.xlsx'

    output = BytesIO()

    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_contratos.to_excel(writer, sheet_name='Contratos', index=False)
        df_medicoes.to_excel(writer, sheet_name='Medições', index=False)
    
    sp_fam.upload_buffer(
        output,
        nome_arquivo=nomeDoArquivo,
        pasta_sharepoint='/1 - Central de Atividades/1 - Periodico/9 - Planejamento Acadêmico e Suprimentos/2 - Suprimentos'
    )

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