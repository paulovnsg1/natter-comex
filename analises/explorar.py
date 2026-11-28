import duckdb

OPCOES_MESTRE = "delim=';', header=true, encoding='latin-1'"
OPCOES_FATO = "delim=';', header=true"

mun = f"read_csv('data/raw/dados_mestres/UF_MUN.csv', {OPCOES_MESTRE})"
pais = f"read_csv('data/raw/dados_mestres/PAIS.csv', {OPCOES_MESTRE})"
ncm = f"""read_csv('data/raw/dados_mestres/NCM_SH.csv', {OPCOES_MESTRE},
    quote='"', escape='"', new_line='\\r\\n', strict_mode=false, all_varchar=true)"""
fatos = f"""(
    SELECT 'EXP' AS fluxo, * FROM read_csv('data/raw/exportacoes/*.csv', {OPCOES_FATO})
    UNION ALL
    SELECT 'IMP' AS fluxo, * FROM read_csv('data/raw/importacoes/*.csv', {OPCOES_FATO})
)"""

print("Colunas UF_MUN:")
print(duckdb.sql(f"SELECT * FROM {mun} LIMIT 3"))

print("Colunas PAIS:")
print(duckdb.sql(f"SELECT * FROM {pais} LIMIT 3"))

print("Colunas FATOS:")
print(duckdb.sql(f"SELECT * FROM {fatos} LIMIT 3"))

print("Municípios órfãos por UF:")
print(duckdb.sql(f"""
    SELECT e.SG_UF_MUN, COUNT(DISTINCT e.CO_MUN) AS qtd_orfaos
    FROM {fatos} e
    ANTI JOIN {mun} m ON e.CO_MUN = m.CO_MUN_GEO
    GROUP BY e.SG_UF_MUN
    ORDER BY qtd_orfaos DESC
"""))

print("Países órfãos:")
print(duckdb.sql(f"""
    SELECT DISTINCT e.CO_PAIS
    FROM {fatos} e
    ANTI JOIN {pais} p ON CAST(e.CO_PAIS AS INTEGER) = CAST(p.CO_PAIS AS INTEGER)
"""))

print("Duplicatas por fluxo e ano:")
print(duckdb.sql(f"""
    SELECT fluxo, CO_ANO, COUNT(*) AS chaves_duplicadas
    FROM (
        SELECT fluxo, CO_ANO, CO_MES, SH4, CO_PAIS, CO_MUN
        FROM {fatos}
        GROUP BY ALL
        HAVING COUNT(*) > 1
    )
    GROUP BY ALL
    ORDER BY fluxo, CO_ANO
"""))

print("Exemplo: as linhas completas de uma chave que apareceu duplicada:")
print(duckdb.sql(f"""
    SELECT *
    FROM {fatos}
    WHERE CO_ANO = 2013 AND CO_MES = '07' AND SH4 = '7103'
      AND CO_PAIS = '351' AND CO_MUN = 3127701
"""))

print("Colunas NCM_SH:")
print(duckdb.sql(f"SELECT * FROM {ncm} LIMIT 3"))

print("Linha problemática (SH6 441012):")
print(duckdb.sql(f"SELECT CO_SH6, CO_SH4, CO_SH2, NO_SH4_POR FROM {ncm} WHERE CO_SH6 = '441012'"))

print("SH4 selecionados:")
print(duckdb.sql(f"""
    SELECT DISTINCT CO_SH4, NO_SH4_POR
    FROM {ncm}
    WHERE CO_SH4 IN ('1201','1507','2304','1005','5201','5202','5203')
    ORDER BY CO_SH4
"""))