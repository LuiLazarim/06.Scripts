import os
import pandas as pd
from dotenv import load_dotenv
from _utils.onedrive_connector import ConectorOneDrive

load_dotenv()

df_teste = pd.DataFrame({
    'ID': [1, 2, 3],
    'Sistema': ['Graph API', 'Azure AD', 'OneDrive'],
    'Status': ['Online', 'Liberado', 'Recebido']
})

print("Autenticando no Azure...")

od = ConectorOneDrive(
    client_id=os.getenv('CLIENT_ID_FAM'),
    client_secret=os.getenv('CLIENT_SECRET_FAM'),
    tenant_id=os.getenv('TENANT_ID_FAM'),
    email=os.getenv('CLIENT_EMAIL')
)

print("Enviando arquivo para a raiz do OneDrive...")
od.salvar_dataframe(
    df=df_teste,
    pasta_onedrive='/',
    nome_arquivo='teste_permissao_raiz.csv'
)