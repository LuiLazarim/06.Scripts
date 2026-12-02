# -*- coding: utf-8 -*-
"""
Created on Fri Jun 13 11:37:38 2025

@author: fam.052757
"""

import requests

class CorreiosAPI:
    """
    Classe para consultar informações dos Correios.
    Por enquanto, focada na consulta de CEP via ViaCEP.
    Futuras implementações podem incluir rastreamento, etc.
    """

    BASE_URL_VIACEP = "https://viacep.com.br/ws/"

    def consultar_cep(self, cep: str) -> dict:
        """
        Consulta informações de endereço a partir de um CEP.

        Args:
            cep (str): O CEP a ser consultado (apenas números).

        Returns:
            dict: Um dicionário com as informações do endereço ou
                  um dicionário de erro caso o CEP seja inválido ou
                  ocorra outro problema.
        """
        if not isinstance(cep, str) or not cep.isdigit() or len(cep) != 8:
            return {"erro": "CEP inválido. Deve conter 8 dígitos numéricos."}

        url = f"{self.BASE_URL_VIACEP}{cep}/json/"
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()  # Levanta HTTPError para códigos de status ruins (4xx ou 5xx)
            data = response.json()
            if "erro" in data and data["erro"]:
                return {"erro": "CEP não encontrado."}
            return data
        except requests.exceptions.Timeout:
            return {"erro": "Tempo de conexão esgotado com a API ViaCEP."}
        except requests.exceptions.RequestException as e:
            return {"erro": f"Erro na requisição à API ViaCEP: {e}"}
        except ValueError:
            return {"erro": "Resposta da API ViaCEP não é um JSON válido."}

    # Adicione métodos para outras consultas aqui, se o Correios disponibilizar APIs oficiais.
    # Ex: def rastrear_encomenda(self, codigo_rastreio: str) -> dict:
    #     """
    #     Método para rastrear uma encomenda.
    #     Nota: Os Correios não possuem uma API pública oficial fácil para rastreamento.
    #     Isso geralmente requer scraping ou APIs pagas/parceiras.
    #     """
    #     return {"status": "Implementação futura ou via parceiro."}