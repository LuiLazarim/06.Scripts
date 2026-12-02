import msal
import requests
import io
import pandas as pd
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env (credentials)
load_dotenv()

class ConectorOneDrive:
    """
    Classe responsável pela manipulação de arquivos no OneDrive (Business/Enterprise)
    utilizando a Microsoft Graph API via Client Credentials (App-only).
    """
    def __init__(self, client_id, client_secret, tenant_id, email):
        """
        Inicializa o conector, autentica e mapeia o ID do Drive do usuário.
        """
        self.CLIENT_ID = client_id
        self.CLIENT_SECRET = client_secret
        self.TENANT_ID = tenant_id
        
        # Define o e-mail do usuário dono do OneDrive alvo
        self.CLIENT_EMAIL = email 
        
        # Endereço base da API Microsoft Graph v1.0
        self.base_url = 'https://graph.microsoft.com/v1.0'
        
        # Obtém o token de acesso e configura os headers de autenticação
        self.token = self._get_auth_token()
        self.headers = {'Authorization': f'Bearer {self.token}'}
        
        # Identifica o ID único do Drive associado ao e-mail informado
        self.drive_id = self._get_drive_id()

    def _get_auth_token(self):
        """
        Realiza a autenticação OAuth2 via MSAL para obter o Bearer Token.
        """
        # Monta a URL de autoridade do locatário (Tenant)
        authority = f'https://login.microsoftonline.com/{self.TENANT_ID}'
        
        # Instancia a aplicação cliente confidencial (App-only)
        app = msal.ConfidentialClientApplication(
            self.CLIENT_ID, authority=authority, client_credential=self.CLIENT_SECRET
        )
        
        # Solicita o token de acesso para o escopo padrão da Graph API
        result = app.acquire_token_for_client(scopes=['https://graph.microsoft.com/.default'])
        
        # Retorna o token se houver sucesso ou levanta exceção em caso de erro
        if 'access_token' in result:
            return result['access_token']
        raise Exception(f"❌ Erro de Autenticação: {result.get('error_description')}")

    def _get_drive_id(self):
        """
        Busca o ID do OneDrive diretamente via e-mail do usuário (UPN).
        """
        # Endpoint para acessar o drive de um usuário específico
        drive_url = f'{self.base_url}/users/{self.CLIENT_EMAIL}/drive'
        drive_resp = requests.get(drive_url, headers=self.headers).json()
        
        # Retorna o ID se o drive for localizado
        if 'id' in drive_resp:
            return drive_resp['id']
        else:
            # Erro comum: falta de permissão 'Files.ReadWrite.All' ou e-mail inválido
            raise Exception(f"❌ Não achamos o OneDrive desse cidadão. Verifique o e-mail ou as permissões do App no Azure. Erro: {drive_resp}")

    def salvar_dataframe(self, df, pasta_onedrive, nome_arquivo, index=False):
        """
        Converte um DataFrame para CSV ou XLSX e realiza o upload para o OneDrive.
        """
        # Verifica se a pasta de destino existe antes de iniciar o processamento
        if pasta_onedrive and pasta_onedrive.strip() not in ['', '/']:
            check_url = f'{self.base_url}/drives/{self.drive_id}/root:/{pasta_onedrive}'
            resp_check = requests.get(check_url, headers=self.headers)
            
            if resp_check.status_code == 404:
                print(f"❌ Erro: A pasta '{pasta_onedrive}' não existe. O upload foi abortado.")
                return False
            elif resp_check.status_code != 200:
                print(f"❌ Erro ao verificar pasta: {resp_check.status_code} - {resp_check.text}")
                return False

        # Cria um buffer em memória para evitar escrita em disco local
        buffer = io.BytesIO()
        content_type = 'application/octet-stream'

        try:
            # Seleciona o motor de conversão baseado na extensão do arquivo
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

        # Prepara o conteúdo binário para o upload
        buffer.seek(0)
        file_content = buffer.getvalue()

        # Limpa o path e define a URL de upload via PUT (Simple Upload - até 4MB)
        caminho_limpo = f"{pasta_onedrive}/{nome_arquivo}".replace('//', '/').lstrip('/')
        upload_url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        # Atualiza o header com o MIME type correto
        headers_up = self.headers.copy()
        headers_up['Content-Type'] = content_type
        
        # Executa a requisição de upload
        resp = requests.put(upload_url, headers=headers_up, data=file_content)
        
        # Valida se o arquivo foi criado (201) ou substituído (200)
        if resp.status_code not in [200, 201]:
            print(f"❌ Falha no Upload: {resp.status_code} - {resp.text}")

    def ler_dataframe(self, pasta_onedrive, nome_arquivo, dtype=None):
        """
        Baixa o conteúdo de um arquivo do OneDrive e carrega em um DataFrame pandas.
        """
        # Define o path do arquivo e URL de download do conteúdo
        caminho_limpo = f"{pasta_onedrive}/{nome_arquivo}".replace('//', '/').lstrip('/')
        url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        # Realiza o download binário
        resp = requests.get(url, headers=self.headers)
        if resp.status_code == 200:
            content = io.BytesIO(resp.content)
            # Carrega no pandas conforme a extensão
            if nome_arquivo.endswith('.xlsx'):
                return pd.read_excel(content, dtype=dtype)
            return pd.read_csv(content, sep=';', decimal=',', dtype=dtype)
        return None
    
    def salvar_arquivo_texto(self, conteudo_string, pasta_onedrive, nome_arquivo):
        """
        Realiza o upload de strings (ex: HTML, logs) diretamente para o OneDrive.
        """
        # Verificação básica de existência da pasta
        if pasta_onedrive and pasta_onedrive.strip() not in ['', '/']:
            check_url = f'{self.base_url}/drives/{self.drive_id}/root:/{pasta_onedrive}'
            resp_check = requests.get(check_url, headers=self.headers)
            if resp_check.status_code != 200:
                print(f"❌ Erro: Pasta '{pasta_onedrive}' não encontrada.")
                return False

        # Converte string para bytes em UTF-8
        file_content = conteudo_string.encode('utf-8')
        caminho_limpo = f"{pasta_onedrive}/{nome_arquivo}".replace('//', '/').lstrip('/')
        upload_url = f'{self.base_url}/drives/{self.drive_id}/root:/{caminho_limpo}:/content'
        
        # Define header para conteúdo de texto/HTML
        headers_up = self.headers.copy()
        headers_up['Content-Type'] = 'text/html' 
        
        # Envia os dados via PUT
        resp = requests.put(upload_url, headers=headers_up, data=file_content)
        
        if resp.status_code in [200, 201]:
            print(f"✅ Arquivo {nome_arquivo} salvo com sucesso.")
        else:
            print(f"❌ Falha no Upload: {resp.status_code} - {resp.text}")

# ==============================================================================
#  EXEMPLO DE USO
# ==============================================================================
# od = ConectorOneDrive(
#     client_id='SEU_CLIENT_ID',
#     client_secret='SEU_SECRET',
#     tenant_id='SEU_TENANT',
#     user_principal_name='email.do.usuario@suaempresa.com.br'
# )