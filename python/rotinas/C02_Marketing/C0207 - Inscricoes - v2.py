# # Importe de biblioteca

# In[]:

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
codigo_rotina = 'C0207'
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
database = os.getenv('DB_DATABASE_CREFISA')
username = os.getenv('DB_USER_GI_CREFISA')
password = os.getenv('DB_PASSWORD_GI_CREFISA')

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
            conn.timeout = 2700
        except Exception as e:
            print(f"Erro ao conectar no banco: {e}")

    cursor = conn.cursor()

    cursor.execute(f"{database}..SP_GI_TB_ADM_DASHBOARDPROSPECCAO")
    cursor.execute(f"{database}..SP_GI_TMP_INSCRITOS")
    cursor.execute(f"{database}..SP_GI_INSCRICOES_IES_TRANSF_PORTADOR_INSC_v2")
    cursor.execute(f"{database}..SP_GI_INSCRITOS_FINALIZACOES")
    cursor.execute(f"{database}..PRC_GI_INSCRITOS_FINALIZACOES")
    #cursor.execute(f"{database}..SP_GI_FAM_LEADS_MIDIA")
    cursor.commit()

    cursor.close()

    inscricoes = pd.read_sql(f"""
    select distinct 
    i.PROCESSO_SELETIVO,
    i.NUMERO_INSCRICAO,
    i.CPF,
    i.CODPERLET,
    i.STATUS_INSCRICAO,
    i.APROVADO,
    i.DATA_INSCRICAO,
    i.CIDADE,
    i.ESTADO,
    i.FORMA_INGRESSO,
    i.CURSO,
    i.TURNO,
    i.CONVENIO,
    i.[STATUS REQ. AVALIACAO],
    i.[STATUS REQ. DOCUMENTAÇÃO],
    i.[STATUS REQ. ENEM],
    i.[STATUS REQ. HISTÓRICO],
    i.[STATUS REQ. DOCUMENTAÇÃO DE MATRÍCULA],
    isnull(i.CUPOM_PROMOCIONAL,isnull(PSINSCRICAO.IDCONSULTOR,pslead.IDCONSULTOR)) CUPOM_PROMOCIONAL,
    isnull(i.CONSULTORORIGEM,pslead.CONSULTORORIGEM) as CONSULTORORIGEM,
    i.UTMSOURCE,
    i.DESCRICAO,
    i.EMPRESA_PARCEIRA,
    i.COLEGIO,
    i.[TAXA DE INSCRICAO],
    i.nome,
    i.DATA_INSCRICAO_INSCOMP,
    i.DATA_INSCRICAO_COMP,
    i.DATAAPROVACAO,
    i.DT_PRE_MATRICULA,
    i.DT_PG_TAXA_INSC,
    i.DTNASCIMENTO,
    i.RUA,
    i.ESTADONATAL,
    i.SEXO,
    i.ETNIA,
    i.CEP,
    i.EMAIL,
    i.CAMPUS,
    i.CAMPANHA,
    i.INSTITUICAO,
    i.TELEFONE,
    i.CNPJ,
    i.RAZAOSOCIAL,
    i.NOME_CONSULTOR_PARCEIRO,
    i.IDENTIFICACAO,
    i.UTMCAMPAIGN,
    i.UTMMEDIUM,
    i.ENSINOMEDIOEJA,
    i.SERIE,
    i.[CAMPUS/POLO],
    i.TREINEIRO,
    assunto,
    PSREQENEM.ANO ANO_REALIZACAO_ENEM,
    Entr.DATAENVIOARQUIVO,
    i.TREINEIRO as TREINEIRO_INSC,
    h.assunto,
    PSREQENEM.ANO ANO_REALIZACAO_ENEM,
    Entr.DATAENVIOARQUIVO,
    i.TREINEIRO as TREINEIRO_INSC ,
    PSLEAD.LINKORIGEM,
    [Qual foi o principal motivo para você decidir sair da instituição onde estuda atualmente?]  ,  
    [Por ordem de prioridade, cite as instituições que você está considerando para cursar Medicina.],  
    [Se tivesse que comparar a FAM com outras faculdades de Med, quais instituições vc colocaria no mesmo grupo?],  
    [Considerando quem será resp pelo pg da sua graduação, qual é aproximadamente a renda mensal total disponível?],  
    [Quantas pessoas dependem atualmente dessa renda familiar?]  ,
    [Qual faixa de mensalidade você considera viável para sua família investir em uma faculdade de Medicina?],  
    [Quais são os principais fatores que influenciam sua escolha de uma faculdade de Medicina?], 
    [Qual é a importância da possibilidade de fin estudantil (púb ou pri) na sua decisão de escolher uma instituição de Medicina?],
    [Como você deseja ingressar no curso?]
    from [dbo].TB_GI_FAM_INSCRICOES_2025 i

    left join (

    select distinct * from (

    select DISTINCT o.*, left(o.Pergunta,2) as ordem,

    row_number()  over(partition by CPF, Aluno,Inicio_atendimento,fim_atendimento,Telefone_1,Telefone_1 order by left(o.Pergunta,2) desc ) ordem2 from TB_GI_FAM_OCR_ATENDIMENTOS o
    where o.assunto in (

    'FAM - ATIVO WHATSAPP: SEM INTERESSE: CONSEGUIU BOLSA EM OUTRA IES',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: CURSO INDISPONIVEL',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: DESEMPREGO',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: FORA DA LOCALIZACAO',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: INDISPONIBILIDADE DE HORARIO',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: INSCREVEU-SE POR ENGANO',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: INTERESSE EM INGRESSAR NO PROXIMO SEMESTRE',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: JA CANCELOU A MATRICULA',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: MATRICULADO EM OUTRA IES',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: MOTIVOS FINANCEIROS',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: MOTIVOS PESSOAIS NAO ESPECIFICADOS',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: NAO CONCORDA COM A REANALISE',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: PESQUISANDO OUTRAS IES',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: PRAZO DA ANALISE CURRICULAR',
    'FAM - ATIVO WHATSAPP: SEM INTERESSE: VALOR DA MENSALIDADE',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: CONSEGUIU BOLSA EM OUTRA IES',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: CURSO INDISPONIVEL',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: DESEMPREGO',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: FORA DA LOCALIZACAO',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: INDISPONIBILIDADE DE HORARIO',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: INTERESSE EM INGRESSAR NO PROXIMO SEMESTRE',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: JA CANCELOU A MATRICULA',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: MOTIVOS FINANCEIROS',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: MOTIVOS PESSOAIS NAO ESPECIFICADOS',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: NAO CONCORDA COM A REANALISE',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: PESQUISANDO OUTRAS IES',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: PRAZO DA ANALISE CURRICULAR',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: SE INSCREVEU POR ENGANO',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: VALOR DA MENSALIDADE',
    'FAM ATIVO - CANDIDATO: 03_SEM INTERESSE: MATRICULADO EM OUTRA IES'
    )
    and o.Fim_atendimento >= '2024-07-01'
    and o.CPF is not null
    and o.cpf <> ' '
    ) t


        
    where t.ordem2 = 1
    order by  t.CPF,t.Fim_atendimento, t.ordem desc offset 0 rows
    ) h
    on h.CPF collate SQL_Latin1_General_CP1_CI_AS = i.CPF and isnull(h.Telefone_1,h.Telefone_2)  = i.TELEFONE collate SQL_Latin1_General_CP1_CI_AS
        left join DBPSFAM..PSREQUISITOS WITH (NOLOCK)
        on PSREQUISITOS.CODPSINSCRICAO = i.NUMERO_INSCRICAO
        left join DBPSFAM..PSREQENEM WITH (NOLOCK)
        on PSREQENEM.CODPSREQUISITOS = PSREQUISITOS.CODPSREQUISITOS 
        left join VW_GI_DOCUMENTOS_ENTREGUES Entr WITH (NOLOCK)
        on 
        Entr.codpsinscricao = i.numero_inscricao 
        and 
        i.FORMA_INGRESSO collate Latin1_General_CI_AS = Entr.DESCRICAO
        left join dbpsfam..PSLEAD
        on pslead.CODPSINSCRICAO = i.numero_inscricao
        left join dbpsfam..PSINSCRICAO
        on psinscricao.CODPSINSCRICAO = i.NUMERO_INSCRICAO

    --where numero_inscricao = '226780'
    """,conn)

    conn.close()

    sp_crefisa.salvar_dataframe(inscricoes , '/02 - Marketing/07 - FAM Inscrições', 'FAM_Inscricoes.xlsx')

    sp_fam.salvar_dataframe(inscricoes , '/1 - Central de Atividades/1 - Periodico/2 - Marketing - agpanda/7 - FAM Inscrições', 'FAM_Inscricoes.xlsx')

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