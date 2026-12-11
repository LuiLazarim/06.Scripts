import ssl
import msal
import requests
from requests.adapters import HTTPAdapter
import io
import pandas as pd
from dotenv import load_dotenv
load_dotenv()

try:
    import truststore
except ImportError:
    truststore = None


class _TruststoreAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        if truststore is not None:
            kwargs['ssl_context'] = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        return super().init_poolmanager(*args, **kwargs)

class ConectorSharePoint:
    """
    Classe responsável pela autenticação e manipulação de arquivos no SharePoint 
    utilizando a Microsoft Graph API.
    """
    def __init__(self, client_id, client_secret, tenant_id, host, site_path):
        # --- CONFIGURAÇÕES DE CREDENCIAIS (HARDCODED) ---
        
        # IDs e Secrets da aplicação registrada no Azure AD
        self.CLIENT_ID = client_id
        self.CLIENT_SECRET = client_secret
        self.TENANT_ID = tenant_id
        
        # --- ENDEREÇAMENTO DO SHAREPOINT ---
        # Define o host do tenant e o caminho relativo do site alvo
        self.SHAREPOINT_HOST = host
        self.SITE_PATH = site_path
        
        # --- INICIALIZAÇÃO DE CONEXÃO ---
        # Sessão HTTP usando os certificados nativos do Windows (via truststore)
        self.session = requests.Session()
        self.session.mount('https://', _TruststoreAdapter())

        # URL base da Microsoft Graph API v1.0
        self.base_url = 'https://graph.microsoft.com/v1.0'
        
        # Obtém o token de autenticação (Bearer Token)
        self.token = self._get_auth_token()
        
        # Define o header padrão para as requisições subsequentes
        self.headers = {'Authorization': f'Bearer {self.token}'}
        
        # Resolve o ID da biblioteca de documentos (Drive ID) para operações de arquivo
        self.drive_id = self._get_drive_id()

    def _get_auth_token(self):
        """
        Realiza a autenticação via MSAL (Microsoft Authentication Library).
        
        Returns:
            str: Token de acesso (access_token) válido.
        
        Raises:
            Exception: Se houver falha na aquisição do token.
        """
        # Monta a URL de autoridade com o Tenant ID
        authority = f'https://login.microsoftonline.com/{self.TENANT_ID}'
        
        # Instancia a aplicação cliente confidencial do MSAL
        app = msal.ConfidentialClientApplication(
            self.CLIENT_ID,
            authority=authority,
            client_credential=self.CLIENT_SECRET,
            http_client=self.session,
        )
        
        # Solicita o token para o escopo padrão do Microsoft Graph
        result = app.acquire_token_for_client(scopes=['https://graph.microsoft.com/.default'])
        
        # Verifica se o token foi retornado com sucesso
        if 'access_token' in result:
            return result['access_token']
        
        # Caso contrário, levanta exceção com a descrição do erro
        raise Exception(f"❌ Erro de Autenticação: {result.get('error_description')}")

    def _get_drive_id(self):
        """
        Descobre dinamicamente o ID da biblioteca de documentos (Drive) do site.
        
        O processo ocorre em duas etapas:
        1. Obter o ID do Site (Site ID) através do host e path.
        2. Obter o ID do Drive padrão (biblioteca principal) do site.

        Returns:
            str: ID do drive (biblioteca) encontrado.
        """
        # --- ETAPA 1: Obter ID do Site ---
        # Monta a URL para buscar metadados do site
        site_url = f'{self.base_url}/sites/{self.SHAREPOINT_HOST}:{self.SITE_PATH}'
        
        # Realiza a requisição GET para a Graph API
        site_resp = self.session.get(site_url, headers=self.headers).json()
        
        # Valida se o site foi encontrado
        if 'id' not in site_resp:
            raise Exception(f"❌ Site não encontrado. Verifique o SITE_PATH. Erro: {site_resp}")
            
        self.site_id = site_resp['id']
        
        # --- ETAPA 2: Obter ID da Biblioteca (Drive) ---
        # Busca diretamente a biblioteca de documentos padrão associada ao Site ID
        # O endpoint /drive (no singular) sempre aponta para o que o usuário vê no navegador.
        drive_resp = self.session.get(f'{self.base_url}/sites/{self.site_id}/drive', headers=self.headers).json()
        
        # Verifica se o drive foi retornado com sucesso
        if 'id' in drive_resp:
            return drive_resp['id']
        else:
            # Erro crítico se nenhum drive padrão existir no site
            raise Exception("❌ Não foi possível encontrar a biblioteca de documentos padrão (Drive) do site.")

    def salvar_dataframe(self, df, pasta_sharepoint, nome_arquivo, index=False):
        """
        Salva DataFrame no SharePoint.
        - Silencioso em caso de sucesso.
        - FALHA se a pasta de destino não existir (não cria pastas).
        """
        # --- 1. Validação: A pasta existe? ---
        # Se não for raiz, verifica se o caminho existe antes de tentar enviar
        # A Graph API cria pastas automaticamente no upload, então precisamos bloquear isso manualmente.
        if pasta_sharepoint and pasta_sharepoint.strip() not in ['', '/']:
            # Endpoint para checar apenas metadados da pasta (sem /content)
            check_url = f'{self.base_url}/drives/{self.drive_id}/root:/{pasta_sharepoint}'
            resp_check = self.session.get(check_url, headers=self.headers)
            
            if resp_check.status_code == 404:
                print(f"❌ Erro: A pasta '{pasta_sharepoint}' não existe. O upload foi abortado para evitar criação de diretórios.")
                return False
            elif resp_check.status_code != 200:
                print(f"❌ Erro ao verificar pasta: {resp_check.status_code} - {resp_check.text}")
                return False

        # --- 2. Preparação do Buffer ---
        buffer = io.BytesIO()
        content_type = 'application/octet-stream'

        try:
            if nome_arquivo.lower().endswith('.csv'):
                df.to_csv(buffer, sep=';', decimal=',', encoding='utf-8', index=index)
                content_type = 'text/csv'
            elif nome_arquivo.lower().endswith('.xlsx'):
                with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                    df.to_excel(writer, index=index)
                content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            else:
                raise ValueError("Formato não suportado (.csv ou .xlsx)")
        except Exception as e:
            print(f"❌ Erro ao processar DataFrame: {e}")
            return False

        buffer.seek(0)
        file_content = buffer.getvalue()

        # --- 3. Upload ---
        caminho_limpo = f"{pasta_sharepoint}/{nome_arquivo}".replace('//', '/')
        if caminho_limpo.startswith('/'): caminho_limpo = caminho_limpo[1:] # Remove barra inicial se houver
        
        upload_url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        headers_up = self.headers.copy()
        headers_up['Content-Type'] = content_type
        
        resp = self.session.put(upload_url, headers=headers_up, data=file_content)
        
        # Só printa se der erro
        if resp.status_code not in [200, 201]:
            print(f"❌ Falha no Upload: {resp.status_code} - {resp.text}")

    def ler_dataframe(self, pasta_sharepoint, nome_arquivo, dtype=None):
        """Lê um arquivo do SharePoint e retorna um DataFrame."""
        caminho_limpo = f"{pasta_sharepoint}/{nome_arquivo}".replace('//', '/').lstrip('/')
        url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        resp = self.session.get(url, headers=self.headers)
        if resp.status_code == 200:
            content = io.BytesIO(resp.content)
            if nome_arquivo.endswith('.xlsx'):
                # Agora o dtype é passado corretamente para o pandas
                return pd.read_excel(content, dtype=dtype)
            # Para CSV, também habilitamos o suporte ao dtype
            return pd.read_csv(content, sep=';', decimal=',', dtype=dtype)
        return None
    
    def salvar_arquivo_texto(self, conteudo_string, pasta_sharepoint, nome_arquivo):
        """
        Salva uma string (HTML, TXT, etc) diretamente no SharePoint.
        """
        # Validação de pasta (reutilizando sua lógica)
        if pasta_sharepoint and pasta_sharepoint.strip() not in ['', '/']:
            check_url = f'{self.base_url}/drives/{self.drive_id}/root:/{pasta_sharepoint}'
            resp_check = self.session.get(check_url, headers=self.headers)
            if resp_check.status_code != 200:
                print(f"❌ Erro: Pasta '{pasta_sharepoint}' não encontrada.")
                return False

        # Preparação do conteúdo
        file_content = conteudo_string.encode('utf-8')
        
        caminho_limpo = f"{pasta_sharepoint}/{nome_arquivo}".replace('//', '/').lstrip('/')
        upload_url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        headers_up = self.headers.copy()
        headers_up['Content-Type'] = 'text/html' # Define como HTML
        
        resp = self.session.put(upload_url, headers=headers_up, data=file_content)
        
        if resp.status_code in [200, 201]:
            print(f"✅ Arquivo {nome_arquivo} salvo com sucesso.")
        else:
            print(f"❌ Falha no Upload: {resp.status_code} - {resp.text}")

    def upload_buffer(self, buffer, pasta_sharepoint, nome_arquivo):
        """
        Realiza o upload direto de um buffer (BytesIO) sem processamento adicional.
        """
        # Validação de pasta (reutilizando sua lógica)
        if pasta_sharepoint and pasta_sharepoint.strip() not in ['', '/']:
            check_url = f'{self.base_url}/drives/{self.drive_id}/root:/{pasta_sharepoint}'
            resp_check = self.session.get(check_url, headers=self.headers)
            if resp_check.status_code != 200:
                print(f"❌ Erro: Pasta '{pasta_sharepoint}' não encontrada.")
                return False

        buffer.seek(0)
        file_content = buffer.read()
        
        caminho_limpo = f"{pasta_sharepoint}/{nome_arquivo}".replace('//', '/').lstrip('/')
        upload_url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        # Determina o Content-Type básico
        content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' if nome_arquivo.endswith('.xlsx') else 'application/octet-stream'
        
        headers_up = self.headers.copy()
        headers_up['Content-Type'] = content_type
        
        resp = self.session.put(upload_url, headers=headers_up, data=file_content)
        
        if resp.status_code in [200, 201]:
            print(f"✅ Arquivo {nome_arquivo} enviado com sucesso via buffer.")
        else:
            print(f"❌ Falha no Upload: {resp.status_code} - {resp.text}")

    def download_file(self, pasta_sharepoint, nome_arquivo, caminho_local):
        """
        Transfere um ficheiro do SharePoint e guarda-o localmente no disco.
        """
        caminho_limpo = f"{pasta_sharepoint}/{nome_arquivo}".replace('//', '/').lstrip('/')
        url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        resp = self.session.get(url, headers=self.headers)
        
        if resp.status_code == 200:
            with open(caminho_local, 'wb') as f:
                f.write(resp.content)
            return True
        else:
            print(f"❌ Falha na transferência: {resp.status_code} - {resp.text}")
            return False

# ==============================================================================
#  EXEMPLO DE USO DO MODELO (Copie e adapte no seu código principal)
# ==============================================================================

# 1. Instancie a classe (Conecta e autentica automaticamente)
# sp = ConectorSharePoint()

# ---------------------------------------------------------
# EXEMPLO 1: Salvando CSV
# ---------------------------------------------------------
# sp.salvar_dataframe(
#     df=df_teste, 
#     pasta_sharepoint='/',
#     nome_arquivo='teste.csv'
# )
# Nota: Já aplica sep=';' e decimal=',' automaticamente.

# ---------------------------------------------------------
# EXEMPLO 2: Salvando Excel
# ---------------------------------------------------------
# sp.salvar_dataframe(
#     df=df_teste,
#     pasta_sharepoint='/',
#     nome_arquivo='teste.xlsx'
# )

# ==============================================================================