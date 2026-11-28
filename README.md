# Vem Ser Natter 2026: Comex Stat Pipeline (Soja, Milho e Algodão)

[Português](#português) | [English](#english)

---

## Português

Pipeline que captura exportações e importações por município do Comex Stat
(2010 até o ano mais recente), armazena os arquivos brutos em um Data Lake S3,
trata os dados com DuckDB, carrega em um PostgreSQL local e disponibiliza um
dashboard em Streamlit.

```
Comex Stat → Python → S3 (bruto) → DuckDB (tratamento) → PostgreSQL → Streamlit
```

### Pré-requisitos

- Python 3.11+
- Docker e Docker Compose
- Credenciais AWS fornecidas pela Natter

### Instalação

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
source .venv/Scripts/activate    # Windows (Git Bash)
pip install -r requirements.txt
cp .env.example .env             # preencha as credenciais AWS
```

### Execução

Todos os comandos devem ser executados a partir da raiz do projeto.

| Ordem | Comando | O que faz |
|---|---|---|
| 0 | `docker compose up -d` | Sobe o PostgreSQL |
| 1 | `python src/download.py` | Baixa os arquivos de comércio exterior e os dados mestres |
| 2 | `python src/upload_s3.py` | Envia os arquivos brutos ao S3 |
| 3 | `python src/etl.py` | Trata no DuckDB e carrega no PostgreSQL |
| 4 | `streamlit run app/streamlit_app.py` | Abre o dashboard |

### Estrutura no S3

### Captura dos dados

- **Fonte:** [Base de dados bruta do Comex Stat](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta), arquivos por município (SH4) e tabelas `NCM_SH`, `PAIS`, `UF_MUN` e `UF`.
- **Reexecução:** anos já baixados são ignorados, exceto o ano corrente e o anterior, que podem ser atualizados pelo MDIC.
- **Arquivos ausentes:** um 404 só é aceito para o ano corrente. Nos demais casos, o script é interrompido.
- **Certificado TLS:** o servidor do MDIC não envia o certificado intermediário (`AC SERPRO AR46 OV TLS CA 2025`). Em vez de desativar a verificação, ele foi incluído em `certs/`.

### Decisões de modelagem

#### Produtos selecionados

Foram incluídos apenas SH4 compostos integralmente pelo produto, até a primeira
etapa de processamento agroindustrial.

| SH4 | Produto | Categoria |
|---|---|---|
| 1201 | Soja | Grão |
| 1507 | Soja | Óleo |
| 2304 | Soja | Farelo |
| 1005 | Milho | Grão |
| 5201 | Algodão | Pluma |
| 5202 | Algodão | Desperdícios |
| 5203 | Algodão | Cardado/penteado |

Fios e tecidos de algodão (5204–5212) foram excluídos por pertencerem à cadeia
têxtil.

#### Modelo relacional

- **Fatos:** `fato_exportacoes`, `fato_importacoes`
- **Dimensões:** `dim_ncm` (granularidade SH4), `dim_paises`, `dim_municipios`

#### Reexecução

Dimensões atualizadas via upsert. Fatos apagados e recarregados por período.

---

## English

Pipeline that captures Brazilian exports and imports by municipality from Comex
Stat (2010 to the most recent year), stores the raw files in an S3 Data Lake,
processes them with DuckDB, loads them into a local PostgreSQL database and serves
a Streamlit dashboard.

```
Comex Stat → Python → S3 (raw) → DuckDB (processing) → PostgreSQL → Streamlit
```

### Requirements

- Python 3.11+
- Docker and Docker Compose
- AWS credentials provided by Natter

### Installation

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
source .venv/Scripts/activate    # Windows (Git Bash)
pip install -r requirements.txt
cp .env.example .env             # fill in the AWS credentials
```

### Running

All commands must be run from the project root.

| Step | Command | Description |
|---|---|---|
| 0 | `docker compose up -d` | Starts PostgreSQL |
| 1 | `python src/download.py` | Downloads trade files and master data |
| 2 | `python src/upload_s3.py` | Uploads raw files to S3 |
| 3 | `python src/etl.py` | Processes with DuckDB and loads into PostgreSQL |
| 4 | `streamlit run app/streamlit_app.py` | Starts the dashboard |

### S3 layout

### Data capture

- **Source:** [Comex Stat raw database](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta), municipality files (HS4) and the `NCM_SH`, `PAIS`, `UF_MUN` and `UF` tables.
- **Re-runs:** already downloaded years are skipped, except the current and previous years, which MDIC may update.
- **Missing files:** a 404 is accepted only for the current year. In any other case, the script stops.
- **TLS certificate:** the MDIC server does not send its intermediate certificate (`AC SERPRO AR46 OV TLS CA 2025`). Instead of disabling verification, it was added to `certs/`.

### Modeling decisions

#### Selected products

Only HS4 codes made entirely of the product were included, up to the first stage of
agro-industrial processing.

| HS4 | Product | Category |
|---|---|---|
| 1201 | Soybean | Grain |
| 1507 | Soybean | Oil |
| 2304 | Soybean | Meal |
| 1005 | Corn | Grain |
| 5201 | Cotton | Lint |
| 5202 | Cotton | Waste |
| 5203 | Cotton | Carded/combed |

Cotton yarns and fabrics (5204–5212) were excluded as part of the textile chain.

#### Relational model

- **Facts:** `fato_exportacoes`, `fato_importacoes`
- **Dimensions:** `dim_ncm` (HS4 granularity), `dim_paises`, `dim_municipios`

#### Re-runs

Dimensions updated via upsert. Fact tables deleted and reloaded by period.
