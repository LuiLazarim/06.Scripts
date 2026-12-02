import requests
from _utils.sharepoint_connector import ConectorSharePoint
import os
import pandas as pd
from datetime import datetime

def rodar_teste():
    print("Iniciando teste de conexão com SharePoint (Adobe/Crefisa)...")
    
    try:
        # 1. Instancia o conector (Aqui ele já testa Token e Site ID)
        sp_crefisa = ConectorSharePoint(
            client_id=os.getenv('CLIENT_ID_CREFISA'),
            client_secret=os.getenv('CLIENT_SECRET_CREFISA'),
            tenant_id=os.getenv('TENANT_ID_CREFISA'),
            host=os.getenv('SHAREPOINT_HOST_CREFISA'),
            site_path=os.getenv('SITE_PATH_CREFISA')
        )
        print(f"DEBUG: Site ID: {sp_crefisa.site_id}")
        print(f"DEBUG: Drive ID: {sp_crefisa.drive_id}")
        print("Autenticação e Drive ID resolvidos com sucesso!")

        # 2. Criar um DataFrame de teste
        data_atual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        df_teste = pd.DataFrame({
            'ID': [1, 2],
            'Status': ['Conectado', 'Validado'],
            'Data_Teste': [data_atual, data_atual]
        })

        nome_arquivo = "validacao_conexao_graph6.xlsx"

        # 3. Teste de UPLOAD (Remova o 'Documents/')
        print(f"Tentando enviar arquivo '{nome_arquivo}'...")
        sp_crefisa.salvar_dataframe(
            df=df_teste, 
            pasta_sharepoint='Teste2', # Deixe apenas a pasta que está dentro de Documents
            nome_arquivo=nome_arquivo
        )

        # 4. Teste de DOWNLOAD
        print("Tentando ler o arquivo de volta...")
        df_lido = sp_crefisa.ler_dataframe(
            pasta_sharepoint='Teste2', 
            nome_arquivo=nome_arquivo
        )
        if df_lido is not None:
            print("Leitura realizada com sucesso! Conteúdo:")
            print(df_lido)
            caminho_final = "Teste2/validacao_conexao_graph.xlsx"
            url_check = f"https://graph.microsoft.com/v1.0/drives/{sp_crefisa.drive_id}/root:/{caminho_final}"
            info = requests.get(url_check, headers=sp_crefisa.headers).json()
            print(f"\nO ARQUIVO ESTÁ AQUI: {info.get('webUrl')}")
        else:
            print("O upload parece ter funcionado, mas a leitura retornou vazio.")

    except Exception as e:
        print(f"\nFALHA NO TESTE:")
        print(f"Detalhe do erro: {e}")

if __name__ == "__main__":
    rodar_teste()