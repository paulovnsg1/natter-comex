import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])
pd.set_option("display.width", 200)

consultas = {
    "Exportação por produto e ano (US$ bi)": """
        SELECT f.ano, n.produto, ROUND(SUM(f.vl_fob) / 1e9, 2) AS fob_bi
        FROM fato_exportacoes f JOIN dim_ncm n USING (co_sh4)
        GROUP BY 1, 2 ORDER BY 2, 1""",
    "Top 5 destinos por produto (% do FOB exportado, período todo)": """
        SELECT produto, no_pais, pct FROM (
            SELECT n.produto, p.no_pais,
                   ROUND(100.0 * SUM(f.vl_fob) / SUM(SUM(f.vl_fob)) OVER (PARTITION BY n.produto), 1) AS pct,
                   ROW_NUMBER() OVER (PARTITION BY n.produto ORDER BY SUM(f.vl_fob) DESC) AS r
            FROM fato_exportacoes f JOIN dim_ncm n USING (co_sh4) JOIN dim_paises p USING (co_pais)
            GROUP BY 1, 2) t
        WHERE r <= 5 ORDER BY produto, pct DESC""",
    "Top 5 UFs exportadoras por produto (%)": """
        SELECT produto, sg_uf, pct FROM (
            SELECT n.produto, m.sg_uf,
                   ROUND(100.0 * SUM(f.vl_fob) / SUM(SUM(f.vl_fob)) OVER (PARTITION BY n.produto), 1) AS pct,
                   ROW_NUMBER() OVER (PARTITION BY n.produto ORDER BY SUM(f.vl_fob) DESC) AS r
            FROM fato_exportacoes f JOIN dim_ncm n USING (co_sh4) JOIN dim_municipios m USING (co_mun)
            GROUP BY 1, 2) t
        WHERE r <= 5 ORDER BY produto, pct DESC""",
    "Top 10 municípios exportadores (US$ bi, período todo)": """
        SELECT m.no_mun || ' - ' || m.sg_uf AS municipio, ROUND(SUM(f.vl_fob) / 1e9, 1) AS fob_bi
        FROM fato_exportacoes f JOIN dim_municipios m USING (co_mun)
        GROUP BY 1 ORDER BY 2 DESC LIMIT 10""",
    "Preço médio exportado (US$/t) por produto e ano": """
        SELECT f.ano, n.produto, ROUND(SUM(f.vl_fob)::numeric / NULLIF(SUM(f.kg_liquido), 0) * 1000) AS us_t
        FROM fato_exportacoes f JOIN dim_ncm n USING (co_sh4)
        GROUP BY 1, 2 ORDER BY 2, 1""",
    "Exportação × importação por produto (US$ bi, período todo)": """
        SELECT n.produto, 'exp' AS fluxo, ROUND(SUM(f.vl_fob) / 1e9, 1) AS fob_bi
        FROM fato_exportacoes f JOIN dim_ncm n USING (co_sh4) GROUP BY 1
        UNION ALL
        SELECT n.produto, 'imp', ROUND(SUM(f.vl_fob) / 1e9, 1)
        FROM fato_importacoes f JOIN dim_ncm n USING (co_sh4) GROUP BY 1
        ORDER BY 1, 2""",
}

for titulo, sql in consultas.items():
    print(f"\n=== {titulo} ===")
    print(pd.read_sql(sql, engine).to_string(index=False))