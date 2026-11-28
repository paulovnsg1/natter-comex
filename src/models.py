from sqlalchemy import String, SmallInteger, Integer, BigInteger, Text, ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DimNcm(Base):
    __tablename__ = "dim_ncm"
    co_sh4: Mapped[str] = mapped_column(String(4), primary_key=True)
    no_sh4: Mapped[str] = mapped_column(Text)
    co_sh2: Mapped[str] = mapped_column(String(2))
    no_sh2: Mapped[str] = mapped_column(Text)
    produto: Mapped[str | None] = mapped_column(String(20))    # soja/milho/algodão
    categoria: Mapped[str | None] = mapped_column(String(30))


class DimPais(Base):
    __tablename__ = "dim_paises"
    co_pais: Mapped[int] = mapped_column(Integer, primary_key=True)
    no_pais: Mapped[str] = mapped_column(Text)
    sigla_iso3: Mapped[str | None] = mapped_column(String(3))


class DimMunicipio(Base):
    __tablename__ = "dim_municipios"
    co_mun: Mapped[int] = mapped_column(Integer, primary_key=True)
    no_mun: Mapped[str] = mapped_column(Text)
    sg_uf: Mapped[str] = mapped_column(String(2))


class FatoMixin:
    ano: Mapped[int] = mapped_column(SmallInteger)
    mes: Mapped[int] = mapped_column(SmallInteger)
    co_sh4: Mapped[str] = mapped_column(ForeignKey("dim_ncm.co_sh4"))
    co_pais: Mapped[int] = mapped_column(ForeignKey("dim_paises.co_pais"))
    co_mun: Mapped[int] = mapped_column(ForeignKey("dim_municipios.co_mun"))
    kg_liquido: Mapped[int] = mapped_column(BigInteger)
    vl_fob: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (PrimaryKeyConstraint("ano", "mes", "co_sh4", "co_pais", "co_mun"),)


class FatoExportacao(FatoMixin, Base):
    __tablename__ = "fato_exportacoes"


class FatoImportacao(FatoMixin, Base):
    __tablename__ = "fato_importacoes"