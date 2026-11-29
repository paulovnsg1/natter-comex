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
- PostgreSQL 16 (via Docker ou instalação local)
- Credenciais AWS fornecidas pela Natter

### Dependências

Instaladas com `pip install -r requirements.txt`:

| Biblioteca | Uso |
|---|---|
| `requests` e `certifi` | Download dos arquivos com verificação TLS |
| `boto3` | Envio ao S3 |
| `duckdb` | Leitura do S3 e tratamento |
| `sqlalchemy` e `psycopg2-binary` | Criação das tabelas, carga e consultas no PostgreSQL |
| `pandas` | Transferência dos dados entre DuckDB e PostgreSQL |
| `streamlit` e `plotly` | Dashboard e gráficos |
| `python-dotenv` | Leitura das variáveis do `.env` |

### Instalação

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
source .venv/Scripts/activate    # Windows (Git Bash)
pip install -r requirements.txt
cp .env.example .env
```

### Configuração

**AWS:** preencha no `.env`:

| Variável | Descrição |
|---|---|
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | Credenciais fornecidas pela Natter |
| `AWS_DEFAULT_REGION` | Região do bucket |
| `S3_BUCKET` | `natter-estagio` |
| `S3_PREFIX` | Prefixo individual (ex.: `paulo_comex`) |

**PostgreSQL:** escolha uma opção:

- **Docker:** `docker compose up -d` (cria o usuário `natter` e o banco `comex`).
- **Instalação local:** crie o usuário e o banco:
  ```sql
  CREATE USER natter WITH PASSWORD 'natter';
  CREATE DATABASE comex OWNER natter;
  ```

Nos dois casos, a conexão é definida por `DATABASE_URL` no `.env`. As tabelas
são criadas automaticamente pelo ETL.

### Execução

Todos os comandos devem ser executados a partir da raiz do projeto.

| Ordem | Comando | O que faz |
|---|---|---|
| 1 | `python src/download.py` | Baixa os arquivos de comércio exterior e os dados mestres |
| 2 | `python src/upload_s3.py` | Envia os arquivos brutos ao S3 |
| 3 | `python src/etl.py` | Trata no DuckDB, valida e carrega no PostgreSQL |
| 4 | `streamlit run app/streamlit_app.py` | Abre o dashboard |

### Estrutura no S3

```
natter-estagio/
└── paulo_comex/
    ├── exportacoes/ano=2010/EXP_2010_MUN.csv ...
    ├── importacoes/ano=2010/IMP_2010_MUN.csv ...
    └── dados_mestres/
```

### Captura dos dados

- **Fonte:** [Base de dados bruta do Comex Stat](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta), arquivos por município (SH4) e tabelas `NCM_SH`, `PAIS`, `UF_MUN` e `UF`.
- **Reexecução:** anos já baixados são ignorados, exceto o ano corrente e o anterior, que podem ser atualizados pelo MDIC. No S3, arquivos já enviados com o mesmo tamanho não são reenviados.
- **Arquivos ausentes:** um 404 só é aceito para o ano corrente. Nos demais casos, o script é interrompido.
- **Certificado TLS:** o servidor do MDIC não envia o certificado intermediário (`AC SERPRO AR46 OV TLS CA 2025`). Em vez de desativar a verificação, ele foi incluído em `certs/`.
- **Validação:** `analises/explorar.py` confirma que não há municípios ou países sem cadastro nem chaves duplicadas. As tabelas mestres estão em Latin-1, e o `NCM_SH.csv` contém aspas fora do padrão CSV, tratadas com leitura não estrita.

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

- **Fatos:** `fato_exportacoes`, `fato_importacoes` (chave: ano, mês, SH4, país e município)
- **Dimensões:** `dim_ncm` (granularidade SH4), `dim_paises`, `dim_municipios`

Valores e pesos são `BIGINT`, pois a fonte os fornece como inteiros.

#### Reexecução

Dimensões atualizadas via upsert. Fatos apagados e recarregados integralmente,
dentro de uma única transação. Ao final, o ETL confere se linhas e FOB no
PostgreSQL batem com o processado no DuckDB.

#### Dashboard

Cada gráfico corresponde a uma consulta agregada no PostgreSQL, com os filtros
passados como parâmetros.

### Principais leituras

- **A soja domina a pauta:** responde por 82% do FOB exportado dos três produtos entre 2010 e 2026. O valor anual passou de US$ 17 bi (2010) para US$ 67 bi (2023).
- **O valor oscila com o preço, não só com o volume:** em 2024, o FOB da soja caiu 20%, mas o volume caiu apenas 2,5% (de 127 para 124 mi t). A queda veio do preço (de US$ 531/t para US$ 437/t). O pico de preços de 2022 aparece nos três produtos.
- **Dependência da China:** a China compra 58% do FOB de soja. Algodão e milho têm destinos mais diversificados (o maior comprador de milho, o Irã, tem 15%).
- **Mato Grosso lidera:** é o maior exportador nos três produtos, com cerca de metade do milho e do algodão.
- **O país é exportador líquido:** as importações somam cerca de 1% do valor exportado.

**Limitações:** o município é o da empresa declarante, não o local de produção.
Por isso, portos (Paranaguá, Rio Grande, Santos) e sedes de empresas (São Paulo)
aparecem entre os maiores exportadores. O último ano está incompleto.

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
- PostgreSQL 16 (via Docker or local installation)
- AWS credentials provided by Natter

### Installation

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
source .venv/Scripts/activate    # Windows (Git Bash)
pip install -r requirements.txt
cp .env.example .env
```

### Configuration

**AWS:** fill in `.env`:

| Variable | Description |
|---|---|
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | Credentials provided by Natter |
| `AWS_DEFAULT_REGION` | Bucket region |
| `S3_BUCKET` | `natter-estagio` |
| `S3_PREFIX` | Individual prefix (e.g. `paulo_comex`) |

**PostgreSQL:** choose one option:

- **Docker:** `docker compose up -d` (creates the `natter` user and the `comex` database).
- **Local installation:** create the user and database:
  ```sql
  CREATE USER natter WITH PASSWORD 'natter';
  CREATE DATABASE comex OWNER natter;
  ```

In both cases, the connection is set by `DATABASE_URL` in `.env`. Tables are
created automatically by the ETL.

### Running

All commands must be run from the project root.

| Step | Command | Description |
|---|---|---|
| 1 | `python src/download.py` | Downloads trade files and master data |
| 2 | `python src/upload_s3.py` | Uploads raw files to S3 |
| 3 | `python src/etl.py` | Processes with DuckDB, validates and loads into PostgreSQL |
| 4 | `streamlit run app/streamlit_app.py` | Starts the dashboard |

### S3 layout

```
natter-estagio/
└── paulo_comex/
    ├── exportacoes/ano=2010/EXP_2010_MUN.csv ...
    ├── importacoes/ano=2010/IMP_2010_MUN.csv ...
    └── dados_mestres/
```

### Data capture

- **Source:** [Comex Stat raw database](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta), municipality files (HS4) and the `NCM_SH`, `PAIS`, `UF_MUN` and `UF` tables.
- **Re-runs:** already downloaded years are skipped, except the current and previous years, which MDIC may update. Files already in S3 with the same size are not re-uploaded.
- **Missing files:** a 404 is accepted only for the current year. In any other case, the script stops.
- **TLS certificate:** the MDIC server does not send its intermediate certificate (`AC SERPRO AR46 OV TLS CA 2025`). Instead of disabling verification, it was added to `certs/`.
- **Validation:** `analises/explorar.py` confirms there are no municipalities or countries missing from the master tables and no duplicate keys. Master tables are Latin-1 encoded, and `NCM_SH.csv` has non-standard quotes, handled with non-strict parsing.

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

- **Facts:** `fato_exportacoes`, `fato_importacoes` (key: year, month, HS4, country and municipality)
- **Dimensions:** `dim_ncm` (HS4 granularity), `dim_paises`, `dim_municipios`

Values and weights are `BIGINT`, since the source provides them as integers.

#### Re-runs

Dimensions updated via upsert. Fact tables fully deleted and reloaded within a
single transaction. At the end, the ETL checks that row counts and FOB totals in
PostgreSQL match what was processed in DuckDB.

#### Dashboard

Each chart is backed by one aggregated PostgreSQL query, with filters passed as
parameters.

### Key findings

- **Soybean dominates:** 82% of the exported FOB value of the three products between 2010 and 2026. The annual value grew from US$ 17 bn (2010) to US$ 67 bn (2023).
- **Value follows price, not only volume:** in 2024, soybean FOB fell 20%, but volume fell only 2.5% (from 127 to 124 Mt). The drop came from price (from US$ 531/t to US$ 437/t). The 2022 price peak shows in all three products.
- **Dependence on China:** China buys 58% of soybean FOB. Cotton and corn have more diversified destinations (the largest corn buyer, Iran, has 15%).
- **Mato Grosso leads:** it is the largest exporter of all three products, with about half of corn and cotton.
- **Net exporter:** imports amount to about 1% of the exported value.

**Limitations:** the municipality is that of the declaring company, not the place of
production. That is why ports (Paranaguá, Rio Grande, Santos) and company
headquarters (São Paulo) appear among the largest exporters. The last year is
incomplete.
