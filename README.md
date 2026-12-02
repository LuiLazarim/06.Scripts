# 06.Scripts — Rotinas de Dados, ETL e Automação (Gestão da Informação)

Repositório de desenvolvimento, backup versionado e execução local das rotinas de extração, transformação e distribuição de relatórios (SQL Server, SharePoint FAM/Crefisa, Outlook Graph API e Excel/Macros).

---

## Estrutura do Projeto

```text
06.Scripts/
├── .vscode/                 # Configuração do VS Code apontando p/ Conda `processamentoDados`
├── assets/                  # Recursos auxiliares (ex.: Power Query `dcalendario.pq`)
├── bats/                    # Executores .bat prontos para execução e Agendador de Tarefas
│   ├── executar_rotina.bat  # Launcher universal (por código ou caminho)
│   └── rotinas/             # 1 arquivo .bat por rotina Python ativa
├── docs/                    # Catálogo de fluxos, mapa de procedures e snippets SQL
├── logs/                    # Logs locais das execuções via .bat (ignorado pelo Git)
├── planilhas_e_modelos/     # Planilhas manuais, fechamentos, macros e arquivos auxiliares
│   ├── macros_automatizadas/
│   ├── fechamentos_e_manuais/
│   └── auxiliares/
├── python/
│   ├── rotinas/             # Scripts ativos (espelho plug-and-play da rede Z:\)
│   │   ├── _utils/          # Conectores (SharePoint, Outlook, OneDrive) e processadores
│   │   ├── .env             # Credenciais locais (NÃO versionado — protegido no .gitignore)
│   │   ├── .env.example     # Modelo das variáveis de ambiente necessárias
│   │   ├── ass_inf_gerencialpng.png
│   │   ├── C01_Financeiro/ ... C05_Compras/
│   │   └── FGI01_Matriculas/ ... FGI10_Administrativo/
│   └── tests/               # Scripts de validação de conectividade (SharePoint / OneDrive)
├── scripts/                 # Utilitários do workspace (`runner.py`, `gerar_bats.py`)
├── sql/                     # Queries, Procedures, Views e Functions alinhadas aos domínios
│   ├── 00_Objetos_Banco/    # Procedures, Views e Functions do SQL Server
│   ├── C01_Financeiro/ ... C05_Compras/
│   ├── FGI01_Matriculas/ ... FGI09_Permanencia/
│   └── _Rotinas_e_AdHoc/
└── requirements.txt         # Dependências Python do ambiente `processamentoDados`
```

---

## Configuração do Ambiente Local

1. **Ambiente Python (fora do OneDrive):**
   O projeto utiliza o ambiente Conda local `processamentoDados` (`%USERPROFILE%\.conda\envs\processamentoDados`).
   Para recriar o ambiente em outra máquina:
   ```powershell
   conda create -n processamentoDados python=3.13 -y
   conda activate processamentoDados
   pip install -r requirements.txt
   ```

2. **Variáveis de ambiente (`.env`):**
   Copie `python/rotinas/.env.example` para `python/rotinas/.env` e preencha as credenciais de banco, SharePoint e e-mail. O arquivo `.env` está no `.gitignore` e **nunca** é commitado.

---

## Como Executar ou Agendar Localmente (`.bat`)

### Via terminal ou duplo clique (launcher universal)
```cmd
:: Listar todas as rotinas disponíveis e seus códigos
bats\executar_rotina.bat --list

:: Executar uma rotina pelo código
bats\executar_rotina.bat C0207

:: Testar resolução sem executar (dry-run)
bats\executar_rotina.bat C0207 --dry-run
```

### Via Agendador de Tarefas do Windows
Cada rotina ativa possui um `.bat` dedicado em `bats\rotinas\<Dominio>\<NomeDaRotina>.bat`.
Basta apontar a ação do Agendador de Tarefas diretamente para o `.bat` correspondente. A saída completa é gravada automaticamente em `logs\` com data e hora, preservando o código de saída (`ERRORLEVEL`).

### Ao criar uma nova rotina `.py`
Sempre que adicionar ou remover um script em `python/rotinas/`, rode:
```powershell
python scripts/gerar_bats.py
```
Isso regenera automaticamente todos os `.bat` em `bats/rotinas/`.

---

## Publicação em Produção (`Z:\` / Power Automate)

- Os nomes dos arquivos `.py` e a estrutura `python/rotinas/_utils` + `.env` foram mantidos **100% compatíveis** com a pasta da rede corporativa (`Z:\Informações Gerenciais\02-Restrito\Script\rotinas\`).
- Após desenvolver e testar uma melhoria aqui:
  1. Faça commit no Git (`git add .` → `git commit -m "feat(C0207): descrição da melhoria"`).
  2. Copie o arquivo `.py` atualizado para a pasta correspondente em `Z:\`.

---

## Convenções de Domínios e Códigos

| Prefixo | Domínio |
|---|---|
| `C01` | Financeiro |
| `C02` | Marketing |
| `C03` | Comercial |
| `C04` | Toscana (Cobrança / Captação) |
| `C05` | Compras |
| `FGI01` | Informações Matriculares |
| `FGI02` | Canvas |
| `FGI03` | DP / ADAP |
| `FGI05` | Informações Financeiras |
| `FGI06` | Requerimentos |
| `FGI07` | Enturmação |
| `FGI08` | Suprimentos |
| `FGI09` | Gestão de Permanência |
| `FGI10` | Administrativo |
