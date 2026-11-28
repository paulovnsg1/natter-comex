import os
from datetime import date
from pathlib import Path
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

ANO_INICIAL = 2010
ANO_ATUAL = date.today().year

BUCKET = os.getenv("S3_BUCKET", "natter-estagio")
PREFIXO = os.environ["S3_PREFIX"]          # ex: paulo_comex
DATABASE_URL = os.environ["DATABASE_URL"]

RAIZ = Path(__file__).resolve().parent.parent
DATA_DIR = RAIZ / "data" / "raw"
CERT_INTERMEDIARIO = RAIZ / "certs" / "mdic_intermediario.pem"
CA_BUNDLE = RAIZ / "data" / "ca_bundle.pem"

URL_MUN = "https://balanca.mdic.gov.br/balanca/bd/comexstat-bd/mun"
URL_TAB = "https://balanca.mdic.gov.br/balanca/bd/tabelas"
TABELAS_MESTRES = ["NCM_SH.csv", "PAIS.csv", "UF_MUN.csv", "UF.csv"]

# SH4 selecionados -> (produto, categoria)
SH4_SELECIONADOS = {
    "1201": ("soja", "grão"),
    "1507": ("soja", "óleo"),
    "2304": ("soja", "farelo"),
    "1005": ("milho", "grão"),
    "5201": ("algodão", "pluma"),
    "5202": ("algodão", "desperdícios"),
    "5203": ("algodão", "cardado/penteado"),
}