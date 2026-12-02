# -*- coding: utf-8 -*-
"""
Módulo de utilitários para operações de combinação e análise de subconjuntos.
"""

import pandas as pd
import numpy as np
from IPython.display import display
from itertools import combinations
from typing import Union, List, Tuple, Dict, Any, Set
import math
from collections import defaultdict
import win32com.client.gencache
import os
from IPython.display import display
import matplotlib.pyplot as plt
import seaborn as sns

class Utilidades:
    """
    Classe que agrupa funções utilitárias.

    Esta classe é projetada para agrupar métodos relacionados a cálculos
    e manipulações de dados, como a busca por combinações de soma.
    """

    def __init__(self):
        """
        Inicializa a classe Utilities.
        Mantido para suportar a estrutura de Orientação a Objetos solicitada.
        """
        pass

    @staticmethod
    def analisador_de_combinacoes (
        lista_valores: List[Union[int, float]], 
        valor_alvo: Union[int, float], 
        combinacao_max: int,
        precisao_float: float = 1e-9
    ) -> Dict[str, Any]:
        """
        Encontra todas as combinações *únicas* de valores na lista que somam
        um valor alvo, com um tamanho máximo de combinação.

        Esta versão é otimizada para:
        1. Robustez: Usa 'math.isclose' para comparações de ponto flutuante.
        2. Unicidade: Garante que apenas combinações únicas (independente
           da ordem original ou de duplicatas na entrada) sejam retornadas.
        3. Estrutura: Retorna um dicionário com os resultados e estatísticas.

        Args:
            lista_valores (List[Union[int, float]]): 
                A lista de onde os valores serão selecionados.
            valor_alvo (Union[int, float]): 
                O valor alvo da soma.
            combinacao_max (int): 
                O tamanho máximo (inclusive) das combinações a serem consideradas.
            precisao_float (float, opcional): 
                Tolerância relativa para comparação de floats (padrão: 1e-9).

        Returns:
            Dict[str, Any]: Um dicionário contendo:
                - 'combinacoes' (List[Tuple]): Lista de tuplas únicas encontradas.
                - 'estatisticas' (Dict[str, Any]): Dicionário com:
                    - 'total_encontrado' (int): Total de combinações únicas.
                    - 'por_tamanho' (Dict[int, int]): Contagem de 
                                                      combinações por tamanho.
        
        Raises:
            TypeError: Se os tipos dos argumentos de entrada forem inválidos.
            ValueError: Se 'combinacao_max' não for um inteiro positivo.

        Exemplo de Uso:
        >>> # Instanciando a classe
        >>> utils = Utilities()
        >>>
        >>> # Exemplo 1: Encontrando combinações
        >>> valores = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        >>> alvo = 10
        >>> max_comb = 3
        >>> resultado1 = utils.encontrar_combinacoes_soma(valores, alvo, max_comb)
        >>> print(resultado1['combinacoes'])
        # [(1, 9), (2, 8), (3, 7), (4, 6), (1, 2, 7), (1, 3, 6), (1, 4, 5), (2, 3, 5)] 
        # (a ordem das tuplas pode variar)
        >>> print(resultado1['estatisticas'])
        # {'total_encontrado': 8, 'por_tamanho': {2: 4, 3: 4}}
        >>>
        >>> # Exemplo 2: Robustez com entradas duplicadas e floats
        >>> valores_dup = [-1.0, 5.5, 4.5, 5.5]
        >>> alvo_dup = 10.0
        >>> max_comb_dup = 2
        >>> resultado2 = utils.encontrar_combinacoes_soma(valores_dup, alvo_dup, max_comb_dup)
        >>> print(resultado2['combinacoes'])
        # [(4.5, 5.5)] 
        # (A combinação (5.5, 5.5) não soma 10, e (4.5, 5.5) é encontrada
        # duas vezes, mas retornada apenas uma vez graças à ordenação e ao set)
        >>> print(resultado2['estatisticas'])
        # {'total_encontrado': 1, 'por_tamanho': {2: 1}}
        """
        
        # --- Validação de Tipos e Valores ---
        if not isinstance(lista_valores, list):
            raise TypeError("O argumento 'lista_valores' deve ser uma lista.")
        
        # Validação robusta de todos os itens da lista
        if not all(isinstance(v, (int, float)) for v in lista_valores):
             raise TypeError("Todos os itens em 'lista_valores' devem ser numéricos (int ou float).")
        
        if not isinstance(valor_alvo, (int, float)):
            raise TypeError("O argumento 'valor_alvo' deve ser numérico (int ou float).")
            
        if not isinstance(combinacao_max, int) or combinacao_max <= 0:
            raise ValueError("O argumento 'combinacao_max' deve ser um inteiro positivo.")
        
        # --- Otimização de Limite ---
        # Não adianta procurar combinações maiores que o tamanho da lista
        n = len(lista_valores)
        if combinacao_max > n:
            combinacao_max = n

        # --- Estruturas de Dados ---
        # Usar um Set (conjunto) é a forma mais eficiente de garantir
        # que apenas combinações únicas sejam armazenadas.
        combinacoes_encontradas_set: Set[Tuple] = set()
        
        # defaultdict é mais eficiente para criar contadores
        stats_por_tamanho: Dict[int, int] = defaultdict(int)

        # --- Processamento ---
        # Itera de 1 (combinação de 1 item) até 'combinacao_max' (inclusive)
        for r in range(1, combinacao_max + 1):
            
            # 'itertools.combinations' é a forma mais otimizada (em C)
            # para gerar as combinações de tamanho 'r'.
            # A complexidade ainda é alta (O(N^r)), mas a geração é rápida.
            for combinacao in combinations(lista_valores, r):
                
                # --- Robustez com Floats ---
                # NUNCA use 'sum(combinacao) == valor_alvo' com floats.
                # 'math.isclose' é a forma correta de comparar floats
                # dentro de uma tolerância (precisao_float).
                if math.isclose(sum(combinacao), valor_alvo, rel_tol=precisao_float):
                    
                    # --- Garantia de Unicidade ---
                    # Ordena a tupla da combinação.
                    # Isso garante que (1, 4) e (4, 1) sejam tratados
                    # como a mesma combinação, e que duplicatas na entrada
                    # (ex: [1, 4, 1, 4]) resultem em apenas uma saída (1, 4).
                    combinacao_ordenada = tuple(sorted(combinacao))
                    
                    # Adicionar ao set é O(1) em média.
                    # Verificamos a unicidade *antes* de incrementar as estatísticas.
                    if combinacao_ordenada not in combinacoes_encontradas_set:
                        combinacoes_encontradas_set.add(combinacao_ordenada)
                        stats_por_tamanho[r] += 1
        
        # Converte o set de volta para uma lista para a saída final
        lista_final_combinacoes = list(combinacoes_encontradas_set)
        
        # --- Estruturação da Resposta ---
        # Monta o dicionário de resposta estruturado conforme solicitado.
        resultado_final = {
            "combinacoes": lista_final_combinacoes,
            "estatisticas": {
                "total_encontrado": len(lista_final_combinacoes),
                # Converte defaultdict para um dict padrão para uma saída mais limpa
                "por_tamanho": dict(stats_por_tamanho)
            }
        }
        
        return resultado_final

    @staticmethod
    def analisador_estatistico_codigos(lista_de_codigos: list):
        """
        Gera um relatório estatístico focado em estrutura e padrões
        para listas de strings que são códigos, IDs ou SKUs.
        
        Argumentos:ç
        lista_de_codigos (list): Uma lista de strings (códigos) para analisar.
        """
        
        if not lista_de_codigos:
            print("A lista de códigos está vazia. Nada a analisar.")
            return

        print("--- Relatório de Padrões: CÓDIGOS/IDs ---")
        
        try:
            # Usar Pandas Series é a forma mais direta de fazer análises
            # vetoriais de string
            s = pd.Series(lista_de_codigos)
            
            # 1. Estatísticas Básicas
            print("\n[Estatísticas Básicas]")
            print(f"Total de itens: {len(s)}")
            print(f"Itens únicos: {s.nunique()}")
            print(f"Total de duplicados (ocorrências > 1): {s.duplicated().sum()}")

            # 2. Análise Estrutural (Comprimento)
            print("\n[Análise Estrutural (Distribuição de Comprimento)]")
            # .to_string() garante uma formatação limpa na saída
            print(s.str.len().value_counts().to_string())

            # 3. Análise Estrutural (Tipo de Caractere)
            print("\n[Análise Estrutural (Tipo de Caractere)]")
            print(f" - Apenas Numéricos: {s.str.isnumeric().sum()}")
            print(f" - Apenas Alfabéticos: {s.str.isalpha().sum()}")
            print(f" - Alfanuméricos (Num + Alpha): {(s.str.isalnum() & ~s.str.isalpha() & ~s.str.isnumeric()).sum()}")
            print(f" - Contém símbolos (não alfanuméricos): {s.str.isalnum().eq(False).sum()}")


            # 4. Frequência dos Itens
            print("\n[Itens Mais Frequentes (Top 10)]")
            print(s.value_counts().head(10).to_string())

            # 5. Análise de Padrões (Afixos)
            # Ajuste 'n_prefix' e 'n_suffix' conforme o padrão que você busca
            n_prefix = 3
            print(f"\n[Padrões: Top 10 Prefixos (primeiros {n_prefix} chars)]")
            print(s.str.slice(0, n_prefix).value_counts().head(10).to_string())
            
            n_suffix = 2
            print(f"\n[Padrões: Top 10 Sufixos (últimos {n_suffix} chars)]")
            print(s.str.slice(-n_suffix).value_counts().head(10).to_string())
            
        except Exception as e:
            print(f"Erro ao analisar códigos: {e}")
        
        print("\n-------------------------------------------")

    @staticmethod
    def perfil_colunas(df: pd.DataFrame) -> pd.DataFrame:
        """
        Gera um perfil descritivo completo de todas as colunas de um DataFrame.
        Retorna uma única tabela consolidada e imprime estatísticas gerais do dataset.
        """
        linhas, colunas = df.shape
        
        # Informações estatísticas gerais (Extras)
        total_celulas = linhas * colunas
        total_nulos = df.isnull().sum().sum()
        pct_nulos = (total_nulos / total_celulas * 100) if total_celulas > 0 else 0
        memoria_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)
        
        print("-" * 50)
        print("📊 RESUMO GERAL DO DATAFRAME")
        print("-" * 50)
        print(f"Linhas: {linhas}")
        print(f"Colunas: {colunas}")
        print(f"Total de Células: {total_celulas}")
        print(f"Valores Nulos (Total): {total_nulos} ({pct_nulos:.2f}%)")
        print(f"Uso de Memória Estimado: {memoria_mb:.2f} MB")
        print("-" * 50 + "\n")

        if df.empty:
            return pd.DataFrame()

        # 1. Metadados Básicos e Volumetria de Nulos
        summary = pd.DataFrame(df.dtypes, columns=['Dtype'])
        summary['Count'] = df.count()
        summary['Nulls'] = df.isnull().sum()
        summary['Null_%'] = (summary['Nulls'] / len(df)) * 100
        summary['N_Unique'] = df.nunique()
        summary['Unique_%'] = (summary['N_Unique'] / len(df)) * 100
        
        # 2. Uso de Memória (em KB para facilitar)
        summary['Memory_KB'] = df.memory_usage(deep=True)[summary.index] / 1024

        # 3. Estatísticas Descritivas (Numéricas e Categóricas)
        # include='all' força o pandas a misturar métricas (mean, top, freq)
        stats = df.describe(include='all').transpose()
        
        # Removemos a contagem do describe pois já calculamos acima com mais precisão
        if 'count' in stats.columns:
            stats = stats.drop(columns=['count'])

        # 4. Cálculo de Skewness (Assimetria) apenas para numéricos
        # Útil para decidir imputação ou transformação logarítmica
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        skewness = df[numeric_cols].skew().to_frame(name='Skewness')

        # 5. Consolidação (Merge final)
        final_profile = summary.join(stats, how='left').join(skewness, how='left')

        # Reordenando para leitura lógica: Metadados -> Nulos -> Estatísticas
        cols_order = [
            'Dtype', 'Count', 'Nulls', 'Null_%', 'N_Unique', 'Unique_%', 'Memory_KB', 
            'min', '25%', '50%', '75%', 'max', 'mean', 'std', 'Skewness', 
            'top', 'freq'
        ]
        
        # Filtra apenas as colunas que existem no resultado (evita erro se não houver categóricas/numéricas)
        existing_cols = [c for c in cols_order if c in final_profile.columns]
        
        return final_profile[existing_cols].sort_values(by='Null_%', ascending=False)
    
    @staticmethod
    def perfil_coluna_unica(df: pd.DataFrame, coluna: str):
        """
        Gera um quadro estatístico descritivo de uma única coluna, 
        incluindo um boxplot e um histograma para análise visual.
        
        Args:
            df (pd.DataFrame): O DataFrame de origem.
            coluna (str): O nome da coluna a ser analisada.
        """
        
        if coluna not in df.columns:
            print(f"Erro: A coluna '{coluna}' não foi encontrada no DataFrame.")
            return
            
        serie = df[coluna]
        
        if not pd.api.types.is_numeric_dtype(serie):
            print(f"A coluna '{coluna}' não é numérica. Resumo de frequências:")
            display(serie.value_counts().to_frame(name='Frequência'))
            return

        # Construção do Quadro Estatístico
        estatisticas = serie.describe().to_frame()
        estatisticas.loc['assimetria (skew)'] = serie.skew()
        estatisticas.loc['achatamento (kurt)'] = serie.kurt()
        estatisticas.loc['total nulos'] = serie.isnull().sum()
        estatisticas.loc['nulos (%)'] = (serie.isnull().sum() / len(serie)) * 100
        
        print(f"--- Perfil Estatístico da Coluna: {coluna} ---")
        
        # Renomeando a coluna para ficar limpo
        estatisticas.columns = ['Métricas']
        display(estatisticas.round(4))

        # --- Geração dos Gráficos ---
        # Removemos os nulos apenas para a visualização não quebrar
        dados_limpos = serie.dropna()

        # Cria uma figura com 1 linha e 2 colunas
        fig, eixos = plt.subplots(1, 2, figsize=(12, 5))
        
        # 1. Boxplot (Eixo 0)
        sns.boxplot(x=dados_limpos, ax=eixos[0], color='lightseagreen')
        eixos[0].set_title(f'Boxplot: {coluna}')
        eixos[0].set_xlabel('Valores')
        
        # 2. Histograma com KDE (Eixo 1)
        sns.histplot(dados_limpos, kde=True, ax=eixos[1], color='tomato')
        eixos[1].set_title(f'Histograma: {coluna}')
        eixos[1].set_xlabel('Valores')
        eixos[1].set_ylabel('Frequência')
        
        # Ajusta o layout para não ficar encavalado e exibe
        plt.tight_layout()
        plt.show()
    
    @staticmethod
    def atualizar_excel_com_macro(caminho_arquivo, nome_macro):
        # O Excel é exigente e prefere caminhos absolutos
        caminho_absoluto = os.path.abspath(caminho_arquivo)
        
        # Invoca o "fantasma" do Excel
        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = False  # Mude para True se quiser ver a tela abrindo e fechando

        try:
            excel.DisplayAlerts = False
            # Abre o arquivo
            wb = excel.Workbooks.Open(caminho_absoluto)
            
            # Constrói o comando da macro e executa
            # O formato exigido pelo Excel é: 'NomeDoArquivo.xlsm'!NomeDaMacro
            nome_arquivo_excel = os.path.basename(caminho_absoluto)
            comando_macro = f"'{nome_arquivo_excel}'!{nome_macro}"
            
            excel.Application.Run(comando_macro)
            
            # Salva o arquivo com as novas atualizações
            wb.Save()
            wb.Close(SaveChanges=True)
            excel.DisplayAlerts = True
            print("Sucesso: Arquivo atualizado e macro executada.")
            
        except Exception as e:
            raise RuntimeError(f"Erro no Excel/Macro: {e}")
            
        finally:
            # Fundamental para não deixar instâncias invisíveis do Excel comendo sua memória RAM
            excel.Quit()