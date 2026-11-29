"""
Modelo relacional (esquema estrela) do PostgreSQL, descrito com o ORM do SQLAlchemy.

Cada classe vira uma tabela; cada atributo, uma coluna.
- Dimensões (cadastros): dim_ncm, dim_paises, dim_municipios
- Fatos (operações com valores): fato_exportacoes, fato_importacoes

As tabelas são criadas pelo etl.py com Base.metadata.create_all().
"""

from sqlalchemy import String, SmallInteger, Integer, BigInteger, Text, ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Classe-mãe de todas as tabelas. Base.metadata reúne o esquema completo."""
    pass


# ======================= DIMENSÕES =======================
# Mapped[tipo]        -> coluna obrigatória (NOT NULL)
# Mapped[tipo | None] -> coluna que aceita vazio (NULL)
# String(n) nos códigos funciona como validação de tamanho; Text nas descrições, que podem ser longas.

class DimNcm(Base):
    """Produtos na granularidade SH4 (uma linha por SH4, sem repetição)."""
    __tablename__ = "dim_ncm"
    co_sh4: Mapped[str] = mapped_column(String(4), primary_key=True)  # texto: preserva zeros ("0207")
    no_sh4: Mapped[str] = mapped_column(Text)
    co_sh2: Mapped[str] = mapped_column(String(2))                    # capítulo (2 dígitos)
    no_sh2: Mapped[str] = mapped_column(Text)
    produto: Mapped[str | None] = mapped_column(String(20))    # soja/milho/algodão
    categoria: Mapped[str | None] = mapped_column(String(30))  # grão, óleo, pluma... (vazio nos SH4 não analisados)


class DimPais(Base):
    """Países de destino (exportação) ou origem (importação)."""
    __tablename__ = "dim_paises"
    co_pais: Mapped[int] = mapped_column(Integer, primary_key=True)
    no_pais: Mapped[str] = mapped_column(Text)
    sigla_iso3: Mapped[str | None] = mapped_column(String(3))  # ex.: CHN, USA


class DimMunicipio(Base):
    """Municípios das empresas declarantes (numeração do Comex Stat, não do IBGE)."""
    __tablename__ = "dim_municipios"
    co_mun: Mapped[int] = mapped_column(Integer, primary_key=True)
    no_mun: Mapped[str] = mapped_column(Text)
    sg_uf: Mapped[str] = mapped_column(String(2))


# ======================= FATOS =======================

class FatoMixin:
    """Colunas comuns às duas tabelas de fatos (escritas uma vez só).

    - ForeignKey: o código precisa existir na dimensão correspondente.
    - BigInteger em peso e valor: a fonte traz inteiros; FLOAT acumularia erros de arredondamento.
    - Chave primária composta: a combinação ano + mês + SH4 + país + município é única
      em cada fluxo (verificado em analises/explorar.py) e impede carga em dobro.
    """
    ano: Mapped[int] = mapped_column(SmallInteger)
    mes: Mapped[int] = mapped_column(SmallInteger)
    co_sh4: Mapped[str] = mapped_column(ForeignKey("dim_ncm.co_sh4"))
    co_pais: Mapped[int] = mapped_column(ForeignKey("dim_paises.co_pais"))
    co_mun: Mapped[int] = mapped_column(ForeignKey("dim_municipios.co_mun"))
    kg_liquido: Mapped[int] = mapped_column(BigInteger)  # peso líquido em kg
    vl_fob: Mapped[int] = mapped_column(BigInteger)      # valor FOB em US$
    __table_args__ = (PrimaryKeyConstraint("ano", "mes", "co_sh4", "co_pais", "co_mun"),)


# As duas tabelas herdam as colunas do FatoMixin; só muda o nome.
class FatoExportacao(FatoMixin, Base):
    __tablename__ = "fato_exportacoes"


class FatoImportacao(FatoMixin, Base):
    __tablename__ = "fato_importacoes"
