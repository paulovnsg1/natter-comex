"""
Etapa 4: painel em Streamlit que consulta o PostgreSQL.

O Streamlit executa este arquivo de cima para baixo a cada interação
(mudar um filtro roda tudo de novo). Por isso:
- a conexão e os resultados das consultas ficam em cache;
- cada gráfico é uma consulta já agregada no banco (poucas linhas voltam ao app).

Uso: streamlit run app/streamlit_app.py
"""

import os

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()  # lê DATABASE_URL do .env
st.set_page_config(page_title="Comex | Soja, Milho e Algodão", layout="wide")

# Junta exportações e importações numa tabela só (com a coluna "fluxo"),
# liga ao produto e aplica os filtros. Todas as consultas partem daqui.
# WITH cria "tabelas temporárias" (CTEs) que só existem durante a consulta.
# :produtos, :ano_ini e :ano_fim são parâmetros: os valores dos filtros entram
# separados do SQL, o que evita SQL injection.
# "= ANY(:produtos)" funciona como um IN que recebe a lista inteira.
BASE = """
WITH base AS (
    SELECT 'Exportação' AS fluxo, ano, co_sh4, co_pais, co_mun, kg_liquido, vl_fob
    FROM fato_exportacoes
    UNION ALL
    SELECT 'Importação' AS fluxo, ano, co_sh4, co_pais, co_mun, kg_liquido, vl_fob
    FROM fato_importacoes
),
filtrado AS (
    SELECT b.*, n.produto
    FROM base b
    JOIN dim_ncm n USING (co_sh4)
    WHERE n.produto = ANY(:produtos)
      AND b.ano BETWEEN :ano_ini AND :ano_fim
)
"""


@st.cache_resource
def engine():
    """Conexão com o banco, criada uma única vez e reaproveitada."""
    return create_engine(os.environ["DATABASE_URL"])


@st.cache_data(ttl=3600)
def consultar(sql: str, params: dict | None = None) -> pd.DataFrame:
    """Executa uma consulta e guarda o resultado por 1 hora para cada combinação de SQL + filtros."""
    with engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


# ---------- Verificação: há dados no banco? ----------
# Se o ETL ainda não rodou, mostra um aviso em vez de quebrar.
limites = consultar("SELECT MIN(ano) AS ini, MAX(ano) AS fim FROM fato_exportacoes")
if limites.empty or pd.isna(limites.ini[0]):
    st.warning("Nenhum dado encontrado. Execute o pipeline (download → upload_s3 → etl) antes de abrir o dashboard.")
    st.stop()  # interrompe a execução do script aqui
ano_min, ano_max = int(limites.ini[0]), int(limites.fim[0])

# ---------- Filtros ----------
# Produtos e anos vêm do próprio banco: o painel se ajusta sozinho quando chegarem dados novos.
st.sidebar.header("Filtros")
todos = consultar("SELECT DISTINCT produto FROM dim_ncm WHERE produto IS NOT NULL ORDER BY produto").produto.tolist()
produtos = st.sidebar.multiselect("Produto", todos, default=todos)
anos = st.sidebar.slider("Período", ano_min, ano_max, (ano_min, ano_max))
fluxo = st.sidebar.radio("Fluxo (indicadores e rankings)", ["Exportação", "Importação"])

if not produtos:
    st.info("Selecione ao menos um produto.")
    st.stop()

# Valores dos filtros, passados como parâmetros para todas as consultas
params = {"produtos": produtos, "ano_ini": anos[0], "ano_fim": anos[1], "fluxo": fluxo}

st.title("Comércio exterior: soja, milho e algodão")
st.caption(f"Fonte: Comex Stat/MDIC. Dados de {ano_min} a {ano_max}; o último ano pode estar incompleto.")

# ---------- Indicadores ----------
# ::bigint converte a soma (NUMERIC no PostgreSQL) para inteiro.
totais = consultar(BASE + """
    SELECT fluxo,
           SUM(vl_fob)::bigint     AS fob,
           SUM(kg_liquido)::bigint AS kg
    FROM filtrado
    GROUP BY fluxo
""", params).set_index("fluxo")

# .get(fluxo, 0): usa 0 se não houver dados para aquele fluxo
fob = int(totais.fob.get(fluxo, 0))
kg = int(totais.kg.get(fluxo, 0))
saldo = int(totais.fob.get("Exportação", 0)) - int(totais.fob.get("Importação", 0))

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"FOB {fluxo.lower()} (US$ bi)", f"{fob / 1e9:,.2f}")
c2.metric("Peso líquido (mi t)", f"{kg / 1e9:,.2f}")                      # 1 mi t = 1e9 kg
c3.metric("Preço médio (US$/t)", f"{fob / (kg / 1000):,.0f}" if kg else "-")  # kg / 1000 = toneladas
c4.metric("Saldo comercial (US$ bi)", f"{saldo / 1e9:,.2f}")

# ---------- Evolução anual: exportação × importação ----------
anual = consultar(BASE + """
    SELECT ano, fluxo, SUM(vl_fob)::bigint AS vl_fob
    FROM filtrado
    GROUP BY ano, fluxo
    ORDER BY ano
""", params)
st.plotly_chart(
    px.line(anual, x="ano", y="vl_fob", color="fluxo", markers=True,
            title="Evolução anual do FOB: exportação × importação",
            labels={"vl_fob": "Valor FOB (US$)", "ano": "Ano", "fluxo": "Fluxo"}),
    width="stretch",
)

# ---------- Rankings (fluxo escolhido) ----------
col1, col2 = st.columns(2)

top_paises = consultar(BASE + """
    SELECT p.no_pais AS pais, SUM(f.vl_fob)::bigint AS vl_fob
    FROM filtrado f
    JOIN dim_paises p USING (co_pais)
    WHERE f.fluxo = :fluxo
    GROUP BY p.no_pais
    ORDER BY vl_fob DESC
    LIMIT 10
""", params)
fig = px.bar(top_paises, x="vl_fob", y="pais", orientation="h", title=f"Top 10 países ({fluxo.lower()})",
             labels={"vl_fob": "Valor FOB (US$)", "pais": ""})
fig.update_yaxes(categoryorder="total ascending")  # maior valor no topo do gráfico
col1.plotly_chart(fig, width="stretch")

# Município: o do declarante (empresa), não o local de produção; por isso portos aparecem no topo.
top_mun = consultar(BASE + """
    SELECT m.no_mun || ' - ' || m.sg_uf AS municipio, SUM(f.vl_fob)::bigint AS vl_fob
    FROM filtrado f
    JOIN dim_municipios m USING (co_mun)
    WHERE f.fluxo = :fluxo
    GROUP BY municipio
    ORDER BY vl_fob DESC
    LIMIT 10
""", params)
fig = px.bar(top_mun, x="vl_fob", y="municipio", orientation="h", title=f"Top 10 municípios ({fluxo.lower()})",
             labels={"vl_fob": "Valor FOB (US$)", "municipio": ""})
fig.update_yaxes(categoryorder="total ascending")
col2.plotly_chart(fig, width="stretch")

# ---------- Por produto e preço médio (fluxo escolhido) ----------
col3, col4 = st.columns(2)

# preco_t = FOB / peso, em US$ por tonelada (* 1000 converte de kg para t).
# NULLIF(..., 0) devolve vazio quando o peso é zero, evitando divisão por zero.
por_produto = consultar(BASE + """
    SELECT ano, produto,
           SUM(vl_fob)::bigint AS vl_fob,
           (SUM(vl_fob)::numeric / NULLIF(SUM(kg_liquido), 0) * 1000)::float AS preco_t
    FROM filtrado
    WHERE fluxo = :fluxo
    GROUP BY ano, produto
    ORDER BY ano
""", params)
col3.plotly_chart(
    px.bar(por_produto, x="ano", y="vl_fob", color="produto", title=f"{fluxo} por produto",
           labels={"vl_fob": "Valor FOB (US$)", "ano": "Ano", "produto": "Produto"}),
    width="stretch",
)
col4.plotly_chart(
    px.line(por_produto, x="ano", y="preco_t", color="produto", markers=True,
            title=f"Preço médio por tonelada ({fluxo.lower()})",
            labels={"preco_t": "US$ por tonelada", "ano": "Ano", "produto": "Produto"}),
    width="stretch",
)
