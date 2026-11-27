# Vem Ser Natter 2026: Comex Stat Pipeline (Soybean, Corn and Cotton)

[English](#english) | [Português](#português)

---

## English

Data pipeline that captures Brazilian export and import data by municipality
from Comex Stat (2010 to the most recent year), stores the raw files in an S3
Data Lake, processes them with DuckDB, loads them into a local PostgreSQL
database and serves a Streamlit dashboard.

### Architecture

```
Comex Stat → Python (download) → S3 (raw) → DuckDB (processing) → PostgreSQL → Streamlit
```

### Requirements

- Python 3.11+
- Docker and Docker Compose
- AWS credentials provided by Natter

### Running

| Step | Command | Description |
| 1 | `python src/01_download.py` | Downloads municipal CSVs and master tables |
| 2 | `python src/02_upload_s3.py` | Uploads raw files to S3 |
| 3 | `python src/03_etl.py` | Processes with DuckDB and loads into PostgreSQL |
| 4 | `streamlit run app/streamlit_app.py` | Starts the dashboard |

### S3 layout
()

### Modeling decisions
()

#### Selected codes
(SH4 → product → rationale table)

#### Relational model
(fato_exportacoes, fato_importacoes, dim_ncm, dim_paises, dim_municipios)

#### Re-runs (idempotency)
(upsert strategy for dimensions, delete-and-reload for fact tables)

## Português

Pipeline de dados que captura as exportações e importações por município do
Comex Stat (2010 até o ano mais recente), armazena os arquivos brutos em um
Data Lake S3, trata os dados com DuckDB, carrega em um PostgreSQL local e
disponibiliza um dashboard em Streamlit.

Foram incluídos apenas SH4 compostos integralmente pelo produto, até a primeira etapa de processamento agroindustrial. Para soja, isso abrange o complexo soja (grão, farelo e óleo). Para algodão, fios e tecidos (5204–5212) foram excluídos por pertencerem à cadeia têxtil e, em parte (5206, 5210–5212), conterem mistura com outras fibras, o que impediria atribuir o valor integralmente ao algodão.

### Arquitetura
```
Comex Stat → Python (download) → S3 (bruto) → DuckDB (tratamento) → PostgreSQL → Streamlit
```

### Pré-requisitos

- Python 3.11+
- Docker e Docker Compose
- Credenciais AWS fornecidas pela Natter

### Execução

| Ordem | Comando | O que faz |
| 1 | `python src/01_download.py` | Baixa os CSVs municipais e as tabelas mestres |
| 2 | `python src/02_upload_s3.py` | Envia os arquivos brutos ao S3 |
| 3 | `python src/03_etl.py` | Trata no DuckDB e carrega no PostgreSQL |
| 4 | `streamlit run app/streamlit_app.py` | Abre o dashboard |

### Estrutura no S3
()

### Decisões de modelagem
()

#### Códigos selecionados
(tabela SH4 → produto → justificativa)

#### Modelo relacional
(fato_exportacoes, fato_importacoes, dim_ncm, dim_paises, dim_municipios)

#### Reexecução (idempotência)
(upsert nas dimensões, apaga e recarrega nas fatos)
