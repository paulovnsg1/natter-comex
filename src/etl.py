import os
import logging
import duckdb
from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from config import BUCKET, PREFIXO, DATABASE_URL, SH4_SELECIONADOS
from models import Base, DimNcm, DimPais, DimMunicipio, FatoExportacao, FatoImportacao

S3 = f"s3://{BUCKET}/{PREFIXO}"

log = logging.getLogger(__name__)


def conectar_duckdb():
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute(f"""
        CREATE SECRET s3_natter (
            TYPE s3,
            KEY_ID '{os.environ["AWS_ACCESS_KEY_ID"]}',
            SECRET '{os.environ["AWS_SECRET_ACCESS_KEY"]}',
            REGION '{os.environ["AWS_DEFAULT_REGION"]}'
        )
    """)
    return con


OPCOES_MESTRE = "encoding='latin-1'"
OPCOES_NCM = """encoding='latin-1', quote='"', escape='"', new_line='\\r\\n', strict_mode=false"""

def ler_csv(caminho, opcoes=""):
    # all_varchar evita que o DuckDB "adivinhe" tipos e perca zeros à esquerda
    extra = f", {opcoes}" if opcoes else ""
    return f"read_csv('{caminho}', delim=';', header=true, all_varchar=true{extra})"


def extrair_dimensoes(con):
    # SH: uma linha por SH6 no arquivo -> DISTINCT para granularidade SH4
    ncm = con.execute(f"""
        SELECT DISTINCT
            lpad(CO_SH4, 4, '0') AS co_sh4, NO_SH4_POR AS no_sh4,
            lpad(CO_SH2, 2, '0') AS co_sh2, NO_SH2_POR AS no_sh2
        FROM {ler_csv(S3 + '/dados_mestres/NCM_SH.csv', OPCOES_NCM)}
    """).df()
    ncm["produto"] = ncm["co_sh4"].map(lambda c: SH4_SELECIONADOS.get(c, (None, None))[0])
    ncm["categoria"] = ncm["co_sh4"].map(lambda c: SH4_SELECIONADOS.get(c, (None, None))[1])

    paises = con.execute(f"""
        SELECT CAST(CO_PAIS AS INTEGER) AS co_pais, NO_PAIS AS no_pais, CO_PAIS_ISOA3 AS sigla_iso3
        FROM {ler_csv(S3 + '/dados_mestres/PAIS.csv', OPCOES_MESTRE)}
    """).df()

    municipios = con.execute(f"""
        SELECT CAST(CO_MUN_GEO AS INTEGER) AS co_mun, NO_MUN_MIN AS no_mun, SG_UF AS sg_uf
        FROM {ler_csv(S3 + '/dados_mestres/UF_MUN.csv', OPCOES_MESTRE)}
    """).df()
    return ncm, paises, municipios

 # A exploração não encontrou chaves duplicadas por fluxo; o SUM/GROUP BY é defensivo e garante a unicidade exigida pela chave primária mesmo se a fonte mudar.
def extrair_fato(con, pasta):
    lista = ", ".join(f"'{c}'" for c in SH4_SELECIONADOS)
    return con.execute(f"""
        SELECT
            CAST(CO_ANO AS SMALLINT)  AS ano,
            CAST(CO_MES AS SMALLINT)  AS mes,
            lpad(SH4, 4, '0')         AS co_sh4,
            CAST(CO_PAIS AS INTEGER)  AS co_pais,
            CAST(CO_MUN AS INTEGER)   AS co_mun,
            CAST(SUM(CAST(KG_LIQUIDO AS BIGINT)) AS BIGINT) AS kg_liquido,
            CAST(SUM(CAST(VL_FOB AS BIGINT)) AS BIGINT)     AS vl_fob
        FROM {ler_csv(S3 + f'/{pasta}/*/*.csv')}
        WHERE lpad(SH4, 4, '0') IN ({lista})
        GROUP BY ALL
    """).df()


def upsert(conn, modelo, df, chave):
    registros = df.to_dict("records")
    if not registros:
        return
    stmt = insert(modelo).values(registros)
    cols = {c: stmt.excluded[c] for c in df.columns if c not in chave}
    conn.execute(stmt.on_conflict_do_update(index_elements=chave, set_=cols))


def main():
    con = conectar_duckdb()
    ncm, paises, municipios = extrair_dimensoes(con)
    exp = extrair_fato(con, "exportacoes")
    imp = extrair_fato(con, "importacoes")

    # Validação: códigos na fato sem correspondência na dimensão interrompem a carga
    for nome, df in [("exportacoes", exp), ("importacoes", imp)]:
        mun_orfaos = set(df.co_mun) - set(municipios.co_mun)
        pais_orfaos = set(df.co_pais) - set(paises.co_pais)
        if mun_orfaos or pais_orfaos:
            raise ValueError(f"{nome}: municípios órfãos {mun_orfaos}, países órfãos {pais_orfaos}")
    if not ncm.co_sh4.is_unique:
        raise ValueError("dim_ncm com SH4 repetido: descrições divergentes no NCM_SH")

    engine = create_engine(DATABASE_URL)
    Base.metadata.create_all(engine)

    # Uma transação só: se algo falhar, nada fica pela metade
    with engine.begin() as conn:
        upsert(conn, DimNcm, ncm, ["co_sh4"])
        upsert(conn, DimPais, paises, ["co_pais"])
        upsert(conn, DimMunicipio, municipios, ["co_mun"])

        # Fatos: estratégia "apaga e recarrega" -> reexecução sempre gera o mesmo estado
        conn.execute(delete(FatoExportacao))
        conn.execute(delete(FatoImportacao))
        exp.to_sql("fato_exportacoes", conn, if_exists="append", index=False,
                   method="multi", chunksize=5000)
        imp.to_sql("fato_importacoes", conn, if_exists="append", index=False,
                   method="multi", chunksize=5000)

    # Validação: as somas têm que bater entre DuckDB e Postgres
    with engine.connect() as conn:
        for modelo, df in [(FatoExportacao, exp), (FatoImportacao, imp)]:
            fob_pg = int(conn.execute(select(func.sum(modelo.vl_fob))).scalar() or 0)
            fob_duckdb = int(df.vl_fob.sum())
            linhas_pg = conn.execute(select(func.count()).select_from(modelo)).scalar()
            if fob_pg != fob_duckdb or linhas_pg != len(df):
                raise ValueError(f"{modelo.__tablename__}: divergência entre DuckDB e Postgres")
            log.info(f"{modelo.__tablename__}: {linhas_pg} linhas, FOB US$ {fob_pg:,} conferido")


if __name__ == "__main__":
    main()