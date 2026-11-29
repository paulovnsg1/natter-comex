"""
Configurações centrais do projeto.

Todos os scripts importam daqui (`from config import ...`), então qualquer
ajuste de caminho, URL, ano ou produto é feito num lugar só.
"""

import os
from datetime import date
from pathlib import Path
from dotenv import load_dotenv
import logging

# Lê o arquivo .env da raiz do projeto e coloca suas variáveis
# (chaves da AWS, DATABASE_URL etc.) no ambiente do Python.
load_dotenv()

# Formato padrão das mensagens de log de todos os scripts:
# "2026-11-28 10:01:45 INFO Baixado: EXP_2010_MUN.csv"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

# ---------- Período ----------
# O ano atual é calculado, então o pipeline se ajusta sozinho na virada do ano.
ANO_INICIAL = 2010
ANO_ATUAL = date.today().year

# ---------- Destinos (S3 e PostgreSQL) ----------
# os.getenv(nome, padrão): usa o valor padrão se a variável não existir.
# os.environ[nome]: obrigatório; sem a variável no .env, o script para com KeyError.
BUCKET = os.getenv("S3_BUCKET", "natter-estagio")
PREFIXO = os.environ["S3_PREFIX"]          # ex: paulo_comex
DATABASE_URL = os.environ["DATABASE_URL"]

# ---------- Caminhos locais ----------
# RAIZ = pasta do projeto, descoberta a partir deste arquivo (src/config.py → ..).
# Assim os caminhos funcionam em qualquer computador, de qualquer pasta.
RAIZ = Path(__file__).resolve().parent.parent
DATA_DIR = RAIZ / "data" / "raw"                                  # arquivos baixados
CERT_INTERMEDIARIO = RAIZ / "certs" / "mdic_intermediario.pem"    # certificado que o MDIC não envia
CA_BUNDLE = RAIZ / "data" / "ca_bundle.pem"                       # raízes + intermediário (gerado no download)

# ---------- Fonte: Comex Stat (MDIC) ----------
URL_MUN = "https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/mun"   # arquivos anuais por município
URL_TAB = "https://balanca.mdic.gov.br/balanca/bd/tabelas"            # tabelas de correlação (dados mestres)
TABELAS_MESTRES = ["NCM_SH.csv", "PAIS.csv", "UF_MUN.csv", "UF.csv"]

# ---------- Produtos analisados ----------
# SH4 (4 primeiros dígitos do NCM) -> (produto, categoria).
# Critério: apenas SH4 compostos integralmente pelo produto, até a primeira etapa de processamento agroindustrial
# Os códigos são texto para preservar zeros à esquerda.
SH4_SELECIONADOS = {
    "1201": ("soja", "grão"),
    "1507": ("soja", "óleo"),
    "2304": ("soja", "farelo"),
    "1005": ("milho", "grão"),
    "5201": ("algodão", "pluma"),
    "5202": ("algodão", "desperdícios"),
    "5203": ("algodão", "cardado/penteado"),
}
