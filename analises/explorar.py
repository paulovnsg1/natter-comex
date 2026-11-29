"""
Exploração dos dados brutos, feita antes de escrever o ETL.

Lê os arquivos locais de data/raw/ com o DuckDB e responde:
- quais são as colunas de cada arquivo;
- se todo município e país dos fatos existe nos cadastros (órfãos);
- se há chaves repetidas dentro de cada fluxo;
- se o NCM_SH.csv (que tem uma linha malformada) é lido corretamente;
- se os 7 SH4 escolhidos existem e têm as descrições esperadas.

Resultados obtidos: zero órfãos e zero duplicatas por fluxo.

Uso: python analises/explorar.py (a partir da raiz, depois do download.py)
"""

import duckdb

# Formatos descobertos: tudo separado por ';', tabelas mestres em Latin-1.
OPCOES_MESTRE = "delim=';', header=true, encoding='latin-1'"
OPCOES_FATO = "delim=';', header=true"

# Cada variável guarda o trecho read_csv(...) de um arquivo, para reaproveitar nas consultas.
mun = f"read_csv('data/raw/dados_mestres/UF_MUN.csv', {OPCOES_MESTRE})"
pais = f"read_csv('data/raw/dados_mestres/PAIS.csv', {OPCOES_MESTRE})"
# NCM_SH: aspas fora do padrão CSV numa linha -> formato explícito + strict_mode=false;
# all_varchar mantém os códigos como texto (sem perder zeros à esquerda).
ncm = f"""read_csv('data/raw/dados_mestres/NCM_SH.csv', {OPCOES_MESTRE},
    quote='"', escape='"', new_line='\\r\\n', strict_mode=false, all_varchar=true)"""
# Fatos: todos os anos (*.csv) de exportação e importação, com a coluna "fluxo" para separá-los.
fatos = f"""(
    SELECT 'EXP' AS fluxo, * FROM read_csv('data/raw/exportacoes/*.csv', {OPCOES_FATO})
    UNION ALL
    SELECT 'IMP' AS fluxo, * FROM read_csv('data/raw/importacoes/*.csv', {OPCOES_FATO})
)"""

# ---------- Estrutura: colunas e 3 linhas de cada arquivo ----------
print("Colunas UF_MUN:")
print(duckdb.sql(f"SELECT * FROM {mun} LIMIT 3"))

print("Colunas PAIS:")
print(duckdb.sql(f"SELECT * FROM {pais} LIMIT 3"))

print("Colunas FATOS:")
print(duckdb.sql(f"SELECT * FROM {fatos} LIMIT 3"))

# ---------- Órfãos ----------
# ANTI JOIN devolve as linhas da esquerda SEM par na direita:
# municípios/países que aparecem nos fatos mas não existem no cadastro.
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

# ---------- Duplicatas ----------
# Agrupa pela chave (com o fluxo) e mostra as combinações que aparecem mais de uma vez.
# Sem o "fluxo" no agrupamento, uma exportação e uma importação com a mesma chave
# pareciam duplicatas (falso alarme).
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

# Uma chave que parecia duplicada: na verdade é uma linha EXP e uma IMP.
print("Exemplo: as linhas completas de uma chave que apareceu duplicada:")
print(duckdb.sql(f"""
    SELECT *
    FROM {fatos}
    WHERE CO_ANO = 2013 AND CO_MES = '07' AND SH4 = '7103'
      AND CO_PAIS = '351' AND CO_MUN = 3127701
"""))

# ---------- Tabela de produtos (NCM_SH) ----------
print("Colunas NCM_SH:")
print(duckdb.sql(f"SELECT * FROM {ncm} LIMIT 3"))

# A linha do OSB (SH6 441012) tem aspas internas; confere se as colunas ficaram no lugar.
print("Linha problemática (SH6 441012):")
print(duckdb.sql(f"SELECT CO_SH6, CO_SH4, CO_SH2, NO_SH4_POR FROM {ncm} WHERE CO_SH6 = '441012'"))

# Confirma que os 7 SH4 escolhidos existem e mostra a descrição oficial de cada um.
print("SH4 selecionados:")
print(duckdb.sql(f"""
    SELECT DISTINCT CO_SH4, NO_SH4_POR
    FROM {ncm}
    WHERE CO_SH4 IN ('1201','1507','2304','1005','5201','5202','5203')
    ORDER BY CO_SH4
"""))
