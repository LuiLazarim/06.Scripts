import ssl
import msal
import requests
from requests.adapters import HTTPAdapter
import base64
import os

try:
    import truststore
except ImportError:
    truststore = None


class _TruststoreAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        if truststore is not None:
            kwargs['ssl_context'] = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        return super().init_poolmanager(*args, **kwargs)

class ConectorOutlook:
    """
    Classe para envio de e-mails via Microsoft Graph API.
    Requer permissão 'Mail.Send' (Application) no Azure AD.
    """
    def __init__(self, client_id, client_secret, tenant_id):
        # --- CONFIGURAÇÕES DE CREDENCIAIS (HARDCODED) ---
        
        # IDs e Secrets da aplicação registrada no Azure AD
        self.CLIENT_ID = client_id
        self.CLIENT_SECRET = client_secret
        self.TENANT_ID = tenant_id
        
        self.session = requests.Session()
        self.session.mount('https://', _TruststoreAdapter())

        self.base_url = 'https://graph.microsoft.com/v1.0'
        self.token = self._get_auth_token()
        self.headers = {
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'application/json'
        }

    def _get_auth_token(self):
        authority = f'https://login.microsoftonline.com/{self.TENANT_ID}'
        app = msal.ConfidentialClientApplication(
            self.CLIENT_ID,
            authority=authority,
            client_credential=self.CLIENT_SECRET,
            http_client=self.session,
        )
        result = app.acquire_token_for_client(scopes=['https://graph.microsoft.com/.default'])
        
        if 'access_token' in result:
            return result['access_token']
        raise Exception(f"❌ Erro de Autenticação Outlook: {result.get('error_description')}")

    def enviar_email(self, remetente, destinatarios, assunto, corpo_html, anexos=None, cc_list=None):
        """
        Envia e-mail impersonando o usuário 'remetente'.
        
        Args:
            remetente (str): E-mail de quem está enviando (ex: 'informacoesgerenciais@vemprafam.com.br').
                             O App Registration precisa ter permissão para usar este e-mail.
            destinatarios (list): Lista de e-mails strings.
            assunto (str): Título do e-mail.
            corpo_html (str): String contendo o HTML puro.
            anexos (list, optional): Lista de caminhos absolutos dos arquivos. 
                                     Ex: ['C:/dados/relatorio.pdf', './planilha.xlsx']
            cc_list (list, optional): Lista de e-mails em cópia.
        """
        if isinstance(destinatarios, str): destinatarios = [destinatarios]
        if cc_list and isinstance(cc_list, str): cc_list = [cc_list]
        if anexos and isinstance(anexos, str): anexos = [anexos]

        # 1. Estrutura Base
        email_msg = {
            "message": {
                "subject": assunto,
                "body": {
                    "contentType": "HTML",
                    "content": corpo_html
                },
                "toRecipients": [{"emailAddress": {"address": e}} for e in destinatarios],
                "attachments": []
            },
            "saveToSentItems": "true"
        }

        # 2. Processamento de CC
        if cc_list:
            email_msg["message"]["ccRecipients"] = [{"emailAddress": {"address": e}} for e in cc_list]

        # 3. Processamento de Anexos (Híbrido: Caminho, Bytes, Normal ou Inline)
        if anexos:
            for item in anexos:
                conteudo_b64 = None
                nome_arquivo = "anexo_sem_nome"
                is_inline = False
                content_id = None

                # CASO A: Caminho de arquivo no disco (String) -> Sempre Anexo Normal
                if isinstance(item, str):
                    if os.path.exists(item):
                        with open(item, 'rb') as f:
                            conteudo_b64 = base64.b64encode(f.read()).decode('utf-8')
                        nome_arquivo = os.path.basename(item)
                
                # CASO B: Dicionário em memória -> Pode ser Anexo Normal ou Imagem Inline
                elif isinstance(item, dict) and 'nome' in item and 'conteudo' in item:
                    conteudo_b64 = base64.b64encode(item['conteudo']).decode('utf-8')
                    nome_arquivo = item['nome']
                    is_inline = item.get('is_inline', False) # Default é False
                    content_id = item.get('content_id', 'imagem_id_generico')

                # Montagem final do payload do anexo
                if conteudo_b64:
                    attachment_payload = {
                        "@odata.type": "#microsoft.graph.fileAttachment",
                        "name": nome_arquivo,
                        "contentBytes": conteudo_b64,
                        "isInline": is_inline
                    }
                    
                    # Só adiciona o Content-ID se realmente for uma imagem para o corpo do texto
                    if is_inline:
                        attachment_payload["contentId"] = content_id

                    email_msg["message"]["attachments"].append(attachment_payload)

        # 4. Envio
        url = f'{self.base_url}/users/{remetente}/sendMail'
        resp = self.session.post(url, headers=self.headers, json=email_msg)

        if resp.status_code == 202:
            print(f"✅ E-mail enviado com sucesso (Com {len(anexos) if anexos else 0} anexos).")
            return True
        else:
            print(f"❌ Erro ao enviar: {resp.status_code} - {resp.text}")
            return False

# ==============================================================================
#  EXEMPLO DE USO (Integre no seu script principal)
# ==============================================================================
# from outlook_connector import ConectorOutlook

# html_content = """
# <h1>Relatório Diário</h1>
# <p>Segue abaixo os dados atualizados.</p>
# <b>Equipe de Dados FAM</b>
# """

# outlook = ConectorOutlook()
# outlook.enviar_email(
#     remetente='seu_email_corporativo@faculdadedasamericas.sharepoint.com', # Quem envia
#     destinatarios=['gestor@fam.br', 'louis@fam.br'],
#     assunto='Relatório Automático - Python',
#     corpo_html=html_content
# )