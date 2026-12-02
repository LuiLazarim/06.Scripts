# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from typing import List
import sys
from io import StringIO
from pathlib import Path

# Valor padrão para falhas de lookup ou condições não atendidas
STATUS_ERRO = 'Não localizado'

def _validar_colunas(df: pd.DataFrame, colunas: List[str]) -> None:
    """
    Levanta KeyError se alguma coluna estiver faltando, prevenindo falhas em tempo de execução.
    """
    # Identifica colunas requeridas que não estão presentes no DataFrame
    faltantes = set(colunas) - set(df.columns)
    
    # Interrompe o processo se houver colunas faltantes
    if faltantes:
        raise KeyError(f"Colunas obrigatórias ausentes no DataFrame: {faltantes}")

class ProcessadoresAcademico:
    """
    Classe utilitária para processamento vetorizado de dados acadêmicos.
    """
    
    # --- Constantes de Regra de Negócio ---
    # Dicionário de mapeamento para normalização de cursos de Licenciatura
    # Chave: Código Original -> Valor: Código Normalizado
    _NORMALIZACAO_LIC = {
        'EDF': 'EDF_L', 'E49': 'E49_L', 'E49_LIC': 'E49_L', 'EDF_LIC': 'EDF_L',
        'CBIO': 'CBIO_L', 'QUI': 'QUI_L'
    }

    # Dicionário de mapeamento para normalização de cursos de Bacharelado
    _NORMALIZACAO_BACH = {
        'EDF': 'EDF_B', 'E49': 'E49_B', 'EDF_BACH': 'EDF_B',
        'CBIO': 'CBIO_B', 'QUI': 'QUI_B'
    }

    # Mapeamento do primeiro dígito do CODPERLET para a descrição da modalidade
    _MODALIDADE_MAP = {
        '2': 'Presencial', 'E': 'EaD', 'P': 'Pós-graduação', 
        'S': 'Semi-digital', 'M': 'Semi-digital'
    }

    @classmethod
    def normalizar_codigos_curso(
        cls,
        df: pd.DataFrame, 
        col_codigo: str = 'CODCURSO', 
        col_descricao: str = 'DESCRICAO'
    ) -> pd.Series:
        
        """
        Normaliza os códigos de curso baseando-se na descrição (Licenciatura vs Bacharelado).
        
        Args:
            df: DataFrame contendo os dados.
            col_codigo: Nome da coluna com o código do curso.
            col_descricao: Nome da coluna com a descrição (tipo) do curso.
            
        Returns:
            pd.Series: Nova série com os códigos normalizados.
        """
        
        _validar_colunas(df, [col_codigo, col_descricao])
        
        codcurso_norm = df[col_codigo].copy()
        
        # --- Processamento Licenciatura ---
        mask_lic = df[col_descricao] == 'Licenciatura'
        codcurso_norm.loc[mask_lic] = df.loc[mask_lic, col_codigo].map(cls._NORMALIZACAO_LIC).fillna(df.loc[mask_lic, col_codigo])
        
        # --- Processamento Bacharelado ---
        mask_bach = df[col_descricao] == 'Bacharelado'
        codcurso_norm.loc[mask_bach] = df.loc[mask_bach, col_codigo].map(cls._NORMALIZACAO_BACH).fillna(df.loc[mask_bach, col_codigo])
        
        return codcurso_norm

    @classmethod
    def classificar_oferta(
        cls,
        df: pd.DataFrame, 
        lista_situacao_oferta: List[str],
        col_situacao: str = 'W_SITUACAO_HISTORICA'
    ) -> pd.Series:
        
        """
        Classifica se o registro possui oferta baseada em uma lista de situações válidas.
        
        Args:
            df: DataFrame alvo.
            lista_situacao_oferta: Lista de strings com status considerados "Com Oferta".
            col_situacao: Coluna a ser verificada.
            
        Returns:
            pd.Series: 'Com Oferta' ou 'Sem Oferta'.
        """
        
        _validar_colunas(df, [col_situacao])
        
        return pd.Series(
            np.where(
                df[col_situacao].isin(lista_situacao_oferta),
                'Com Oferta',
                'Sem Oferta'
            ),
            index=df.index
        )

    @classmethod
    def gerar_sku(
        cls,
        df: pd.DataFrame,
        col_unidade: str = 'W_UNIDADE',
        col_modalidade: str = 'W_MODALIDADE',
        col_turno: str = 'TURNO',
        col_periodo: str = 'W_PERIODO_LETIVO',
        col_codigo: str = 'CODCURSO'
    ) -> pd.Series:
        """
        Gera o código SKU (Stock Keeping Unit) usando lógica condicional complexa.
        Utiliza np.select para performance superior a múltiplos np.where ou apply.
        
        Args:
            df: DataFrame alvo.
            [col_*]: Nomes das colunas necessárias para composição do SKU.
            
        Returns:
            pd.Series: SKU gerado.
        """
        # Lista de colunas requeridas para validação em lote
        cols_req = [col_unidade, col_modalidade, col_turno, col_periodo, col_codigo]
        _validar_colunas(df, cols_req)
        
        # Normalização prévia dos dados para evitar erros de concatenação ou case sensitivity
        # fillna('') evita propagação de NaN na concatenação de strings
        unidade = df[col_unidade].fillna('').str.upper()
        modalidade = df[col_modalidade].fillna('')
        turno = df[col_turno].fillna('')
        periodo = df[col_periodo].fillna('')
        codcurso = df[col_codigo].fillna('')

        # Definição das condições (Regras de Negócio)
        condicoes = [
            # Regra 1: Presencial nas unidades CORE (Paulista/Mooca)
            (modalidade == 'Presencial') & (unidade.isin(['PAULISTA', 'MOOCA'])),
            
            # Regra 2: Modalidades Híbridas pelo marco regulatório
            (modalidade.isin(['Semi-Presencial','Semi-digital'])) & (unidade.isin(['PAULISTA', 'MOOCA'])),
            
            # Regra 3: Modalidades Digitais/Híbridas
            modalidade.isin(['EaD', 'Pós-Graduação'])
        ]

        # Definição dos resultados correspondentes a cada condição
        escolhas = [
            # Formato SKU Presencial: COD-UNIDADE-TURNO-PERIODO
            codcurso + '-' + unidade + '-' + turno + '-' + periodo,

            # Formato SKU Semi-digital: COD-UNIDADE-PERIODO
            codcurso + '-' + unidade + '-' + turno + '-' + periodo,
            
            # Formato SKU Digital: COD-EaD-PERIODO
            codcurso + '-EaD-' + periodo
        ]

        # np.select avalia as condições em ordem. Se nenhuma for atendida, usa o default.
        return pd.Series(
            np.select(condicoes, escolhas, default=STATUS_ERRO),
            index=df.index
        )

class ClassificadoresAcademicos:
    """
    Classe utilitária para classificação de dados acadêmicos.
    
    Arquitetura:
        - Stateless: Não armazena estado da instância.
        - Vetorizada: Utiliza operações nativas do Numpy/Pandas para alta performance em grandes datasets.
    """

    @classmethod
    def classificar_tipo_aluno(
        cls, 
        df: pd.DataFrame,
        col_semestre: str = 'SEMESTRE',
        col_ult_semestre: str = 'W_ULTIMO_SEMESTRE',
        col_matricula: str = 'TIPO_MATRICULA',
        col_status: str = 'STATUS',
        col_cat_status: str = 'W_CATEGORIA_STATUS'
    ) -> pd.Series:
        """
        Categoriza o ciclo de vida do aluno (Veterano, Calouro, etc.).
        
        Estratégia:
            Utiliza np.select para aplicar regras condicionais vetorizadas 
            (muito mais rápido que .apply ou iterações).
        """
        # 1. Validação de Schema
        cols_req = [col_semestre, col_ult_semestre, col_matricula, col_status, col_cat_status]
        _validar_colunas(df, cols_req)

        # 2. Sanitização (Handling de NaNs)
        semestre = df[col_semestre].fillna(0)
        ult_semestre = df[col_ult_semestre].fillna(0)
        matricula = df[col_matricula].fillna('')
        status = df[col_status].fillna('')
        cat_status = df[col_cat_status].fillna('')

        # 3. Definição das Regras de Negócio (Ordem de prioridade importa no np.select)
        condicoes = [
            # Prioridade 1: Pendência acadêmica explícita
            (matricula.isin(['DP/ADAP', 'DP', 'ADAP'])) | (status == 'Concluinte DP/ADAP'),
            # Prioridade 2: Quebra de vínculo ou inatividade
            (matricula == 'Trancamento') | (cat_status == 'Evadido'),
            # Prioridade 3: Ciclo final (Semestre atual >= Ultimo semestre da grade)
            (semestre == ult_semestre) & (~matricula.isin(['Matrícula', 'Retomada de Vínculo'])),
            # Prioridade 4: Início de ciclo (1º semestre ou matrícula inicial)
            (semestre == 1) | (matricula.isin(['Matrícula', 'Retomada de Vínculo', 'Transferência Externa'])),
            # Prioridade 5: Fluxo padrão
            (semestre > 1) | (matricula == 'Rematrícula')
        ]

        escolhas = ['DP/ADAP', 'Evadido', 'Formando', 'Ingresso', 'Veterano']

        return pd.Series(
            np.select(condicoes, escolhas, default=STATUS_ERRO),
            index=df.index
        )

    @classmethod
    def classificar_tipo_ingresso(
        cls, 
        df: pd.DataFrame,
        col_semestre: str = 'SEMESTRE',
        col_ult_semestre: str = 'W_ULTIMO_SEMESTRE',
        col_matricula: str = 'TIPO_MATRICULA',
        col_status: str = 'STATUS',
        col_cat_status: str = 'W_CATEGORIA_STATUS',
        col_tipo_aluno: str = 'W_TIPO_ALUNO',
        col_forma_ingresso: str = 'FORMA_INGRESSO',
        col_curso: str = 'CODCURSO'
    ) -> pd.Series:
        """
        Detalhamento granular da forma de ingresso ("Storytelling" da entrada).
        Complexidade alta: combina múltiplas variáveis para inferir a origem do aluno.
        """
        cols_req = [
            col_semestre, col_ult_semestre, col_matricula, col_status, 
            col_cat_status, col_tipo_aluno, col_forma_ingresso, col_curso
        ]
        _validar_colunas(df, cols_req)

        # Extração e Sanitização
        semestre = df[col_semestre].fillna(0)
        ult_semestre = df[col_ult_semestre].fillna(0)
        matricula = df[col_matricula].fillna('')
        status = df[col_status].fillna('')
        cat_status = df[col_cat_status].fillna('')
        tipo_aluno = df[col_tipo_aluno].fillna('')
        forma_entrada = df[col_forma_ingresso].fillna('')
        curso = df[col_curso].astype(str).fillna('') 

        # --- Máscaras Booleanas Auxiliares (Legibilidade e Reuso) ---
        
        # Regra base: Matrícula ativa após o primeiro semestre
        mask_regra_6_base = (matricula == 'Matrícula') & (semestre > 1)
        
        # Portador de Diploma vs Transferido
        mask_portador_diploma = mask_regra_6_base & (forma_entrada == 'Portador de Diploma') & (curso != '018')
        mask_transferido = mask_regra_6_base & (~mask_portador_diploma)

        # Regras de conclusão
        mask_regra_8_base = (semestre == ult_semestre)
        mask_dpu = status == 'Inapto para Colação de Grau'
        mask_formando = mask_regra_8_base & (~mask_dpu)

        # Bolsistas vs Pagantes
        mask_regra_10_base = (semestre > 1)
        mask_prouni = mask_regra_10_base & (forma_entrada.str.upper().isin(['PROUNI']))
        mask_veterano_regra10 = mask_regra_10_base & (~mask_prouni)

        # Lista de Condições (A ordem define a precedência)
        condicoes = [
            (matricula.isin(['DP/ADAP', 'DP', 'ADAP'])) | (status == 'Concluinte DP/ADAP'),
            (matricula == 'Trancamento') | (cat_status == 'Evadido'),
            (cat_status == 'Pendente'),
            (cat_status == 'Ingressante') & (tipo_aluno.isin(['Veterano', 'Formando'])),
            (cat_status == 'Ingressante') & (tipo_aluno == 'Ingresso'),
            mask_portador_diploma,
            mask_transferido,
            (matricula == 'Retomada de Vínculo'),
            mask_dpu,
            mask_formando,
            (semestre == 1),
            mask_prouni,
            mask_veterano_regra10
        ]

        escolhas = [
            'DP/ADAP', 'Evadido', 'Pendência de pagamento', 'Pendência de rematricula',
            'Pendência de matricula', 'Portador de diploma', 'Transferido',
            'Retomada de vínculo', 'DPU', 'Formando', 'Calouro', 'Prouni', 'Veterano'
        ]

        return pd.Series(
            np.select(condicoes, escolhas, default=STATUS_ERRO),
            index=df.index
        )

    @classmethod
    def classificar_status_matricula(
        cls, 
        df: pd.DataFrame,
        col_status: str = 'STATUS',
        col_matricula: str = 'TIPO_MATRICULA'
    ) -> pd.Series:
        """
        Normaliza os status granulares do ERP em macro-categorias analíticas (De-Para).
        """
        _validar_colunas(df, [col_status, col_matricula])

        # Dicionário de Agrupamento
        grupos = {
            'Concluido': ['Apto para Colação de Grau','Concluído - Pós','Formado','Concluído','Aprovado','Reprovado',
                          'Concluinte DP/ADAP','Concluinte DP','Inapto para Colação de Grau','Em análise - Colação de Grau'],
            'Evadido': ['Cancelado','Evadido', 'Desvinculado'],
            'Matriculado': ['Matriculado','Cursando'],
            'Pendente': ['Inapto para rematrícula','Inapto - Concluinte DP/ADAP'],
            'Ingressante': ['Apto para Matrícula', 'Apto para rematrícula','Pré Matriculado','Pré Matriculado (Menores)', 
                            'Concluinte_Contratação DP/ADAP', 'Inapto para Contratação DPADAP', 'Concluinte_Contratação DPADAP'],
            'Movimentacao': ['Transf. de Curso','Transf. de Modalidade','Transf. de Turno','Transf. de Campus/Unidade',
                             'Transf. de Matriz','Transf. Interna'],
            'Servico': ['Requerimento - Uso Interno', 'Req Uso Interno- Solic. Portal', 'Req Uso Interno - Solic Portal', 
                         'Transf. de Período Letivo','Transf. de Contexto','Matriculado - ADAP'],
            'Outros': ['Matrícula Trancada','Suspensão disciplinar', 'Não efetivou matrícula','Reprovado Pós - com DP',
                       'Não efetivado - TCurso calouro', 'Cancelado - Não Formação', 'Não Formação de Turma','Não formação de Turma',
                       'Bloqueio temp - Resp. ofício', 'Cancelado - Expulsão','Falecido','Desvinculado - Expulsão',
                       'Candidato (Prazo Expirado)','Cancelado - Não Formação Turma']
        }

        status = df[col_status].fillna('')
        matricula = df[col_matricula].fillna('')

        # Aplicação das regras de agrupamento
        condicoes = [
            status.isin(grupos['Concluido']),
            status.isin(grupos['Evadido']),
            status.isin(grupos['Matriculado']),
            status.isin(grupos['Pendente']),
            status.isin(grupos['Movimentacao']),
            status.isin(grupos['Ingressante']),
            status.isin(grupos['Servico']),
            status.isin(grupos['Outros'])
        ]

        escolhas = [
            'Concluido', 'Evadido', 'Matriculado', 'Pendente', 
            'Movimentação', 'Ingressante', 'Serviço', 'Outros'
        ]

        return pd.Series(
            np.select(condicoes, escolhas, default=STATUS_ERRO),
            index=df.index
        )


class ClassificadoresFinanceiro:
    """
    Classificador de itens financeiros de alta performance.
    
    Otimização:
        Utiliza um hash map pré-computado (O(1)) em vez de iterar sobre listas (O(N*M)).
    """

    # 1. Definição humana das regras (Categoria -> Lista de Descrições)
    _REGRAS_RAW = {
        'ACORDO': [
            'Acordos', 'Acordo', 'Acordos - Ao pagar primeira Parcela', 'Antec. Financ. Bradesco',
            'EAD - Acordos', 'Parcela Compensado', 'Acordo Judicial', 'EAD - Acordo', 'SEMI - Acordo',
            'Acordo Pós-Graduação', 'Rec. Dif. e/ou Aditam. FIES não efetuado',
            'EAD - UC - Unidade Curricular', 'Acordos Extra Judicial', 'SEMI - Acordos',
            'Acordo - FIES (FNDE)', 'Acordo - FIES (Aluno)', 'Antec. Financ. Santander',
            'Aditamento FIES não efetuado'
        ],
        'MENSALIDADE': [
            'Antecipação de Matricula', 'EAD - Antecipação de Matrícula',
            'EAD - Antecipação de Mensalidade', 'EAD - Mensalidade', 'Mensalidade',
            'Mensalidade Medicina', 'Pós Graduação', 'SEMI - Antecipação de Matrícula',
            'SEMI - Mensalidade', 'SEMI - Antecipação de Mensalidade',
            'Antecipação de Mensalidade', 'Antecipação de Matrícula Pós Graduação',
            'EAD - Antecipação de Matricula', 'SEMI - Antecipação de Matricula',
            'Antecipação de Matricula Pós-Graduação', 'Mensalidade Pós-Graduação',
            'Antecipação de Parcelas', 'Antecipação Mensalidade Fevereiro/21',
            'SEMIPRES - Antecipação de Matrícula', 'SEMIPRES - Mensalidade', 'SEMIPRES - Antecipação de Mensalidade'
        ],
        'PENDENCIA DISCIPLINAR': [
            'Antecipação Matrícula DP/ADAP', 'SEMI - Antecipação Matrícula Adaptação',
            'EAD - Antecipação Matrícula DP/ADAP', 'PÓS - Antecipação Matrícula DP/ADAP',
            'SEMI - Antecipação Matrícula DP/ADAP', 'Antecipação Matrícula DP',
            'Parcela Compensado - ECOMMERCE', 'Antecipação de matrícula DP / ADAP - disciplina on',
            'Antecipação Matricula Adaptação', 'SEMI - Antecipação Matrícula DP',
            'PÓS - Antecipação Matrícula DP', 'PÓS - Pendencia Acadêmica',
            'Antecipação de matrícula DP / ADAP - disciplina online',
            'PÓS - Antecipação Matrícula Adaptação'
        ],
        'TAXAS': [
            'Dependência de Disciplina', 'Taxas Educacionais', 'Carteira Estudantil \x96 2ª via',
            'Colação de Grau Extraordinária (antes ou após a da',
            'EAD - Antecipação Matrícula Adaptação', 'EAD - Antecipação Matrícula DP',
            'Transferência de Modalidade/Unidade', 'Aproveitamento de Estudos', 'Declaração',
            'Troca de Turno', 'Troca de Curso e ou CORE', 'Colação de Grau Extraordinária',
            'Transferência de Campus/Turno/Curso', 'Mudança de Curso e ou CORE',
            'Certidão de Colação de Grau - 2ª via', 'Diploma 2º via',
            'Transferência de Pólo - EAD', 'Conteúdo Programatico',
            'Carteira Estudantil - 2ª via', 'Carteria Estudantil - 2º via', 'Diploma 2º Via',
            'Certificado de Conclusão Pós-Graduação - 2ª via', 'Transferência de Curso - Pós',
            'EAD - UC Unidade Curricular', 'Transferência de Campus/Turno',
            'Colação de Grau Extraordinária (antes ou após a data da Col)',
            'Certidão de Colação de Grau - 2ª via ', 'Carteira Estudantil – 2ª via',
            'Mudança de Curso', 'Transferência (Campus/Turno/Curso/Modalidade)'
        ]
    }

    # 2. Flattening (Inversão do dicionário)
    _MAPA_FLAT = {
        desc: categoria
        for categoria, lista_descricoes in _REGRAS_RAW.items()
        for desc in lista_descricoes
    }

    @classmethod
    def classificar_categoria_pagamento(
        cls, 
        df: pd.DataFrame,
        col_nome_pagamento: str = 'DESCRICAO_PAGAMENTO'
    ) -> pd.Series:
        """
        Aplica a classificação de pagamentos.
        
        Performance:
            Usa .map() do Pandas que é altamente otimizado para lookups chave-valor,
            substituindo loops ou aplicação de regex lentas.
        """
        _validar_colunas(df, [col_nome_pagamento])
        
        return df[col_nome_pagamento].map(cls._MAPA_FLAT).fillna(STATUS_ERRO)
    

class DiagnosticoDataframe:
    """
    Classe utilitária para auditar DataFrames e identificar falhas de processamento
    (linhas marcadas com STATUS_ERRO).
    """

    @classmethod
    def gerar_relatorio_erros(cls, df: pd.DataFrame, valor_erro: str = STATUS_ERRO) -> str:
        """
        Escaneia o DataFrame em busca de 'valor_erro', gera um relatório detalhado
        e retorna como string.
        """
        # Captura o output do print para uma string (buffer)
        buffer = StringIO()
        original_stdout = sys.stdout
        sys.stdout = buffer

        try:
            # Filtra apenas colunas que possuem o erro
            cols_com_erro = [col for col in df.columns if df[col].astype(str).str.contains(valor_erro).any()]
            
            print("=" * 80)
            print(f"RELATÓRIO DE DIAGNÓSTICO DE DADOS | ALVO: '{valor_erro}'")
            print("=" * 80)

            if not cols_com_erro:
                print("\n[SUCESSO] Nenhuma inconsistência encontrada no DataFrame.")
            else:
                total_erros = 0
                for col in cols_com_erro:
                    # Filtra o DF para pegar apenas as linhas com erro nesta coluna
                    df_erro = df[df[col] == valor_erro]
                    qtd = len(df_erro)
                    total_erros += qtd

                    print(f"\n>>> COLUNA ALVO: {col}")
                    print(f">>> QUANTIDADE DE FALHAS: {qtd}")
                    print("-" * 80)
                    print("AMOSTRA DAS LINHAS COM ERRO (Primeiros 5 registros):")
                    
                    # Mostra os índices e o conteúdo da linha para contexto (o que gerou o erro)
                    # Exibe como dicionário para facilitar leitura linha a linha
                    for idx, row in df_erro.head(5).iterrows():
                        print(f"ID {idx}: {row.to_dict()}")
                    
                    print("-" * 80)
                
                print(f"\n[RESUMO] Total geral de células com erro: {total_erros}")

        except Exception as e:
            print(f"[CRITICAL ERROR] Falha ao gerar diagnóstico: {str(e)}")
        
        finally:
            # Restaura o stdout original e retorna o conteúdo capturado
            sys.stdout = original_stdout
            return buffer.getvalue()

    @classmethod
    def salvar_relatorio_erro(cls, conteudo_relatorio: str, diretorio: str, nome_arquivo: str, append_info: str = None) -> None:
        """
        Grava o relatório em TXT.
        """
        try:
            path_dir = Path(diretorio)
            path_dir.mkdir(parents=True, exist_ok=True) # Garante que a pasta existe
            filepath = path_dir / nome_arquivo

            # Escrita principal
            with open(filepath, "w", encoding='utf-8') as f:
                f.write(conteudo_relatorio)
            
            # Append opcional (ex: timestamp final)
            if append_info:
                with open(filepath, "a", encoding='utf-8') as f:
                    f.write("\n" + append_info)
            
            print(f"Relatório salvo com sucesso em: {filepath}")

        except Exception as e:
            print(f"Erro ao salvar arquivo: {e}")