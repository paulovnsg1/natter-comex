import logging
import time
from pathlib import Path

import certifi
import requests
from config import (
    ANO_INICIAL, ANO_ATUAL, DATA_DIR, URL_MUN, URL_TAB, TABELAS_MESTRES,
    CERT_INTERMEDIARIO, CA_BUNDLE,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)


def criar_bundle_ca() -> Path:
    """Junta as raízes confiáveis (certifi) com o intermediário que o servidor do MDIC não envia."""
    CA_BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    raizes = Path(certifi.where()).read_text()
    intermediario = CERT_INTERMEDIARIO.read_text()
    CA_BUNDLE.write_text(raizes + "\n" + intermediario)
    return CA_BUNDLE


def baixar(url: str, destino: Path, forcar: bool = False, tentativas: int = 3) -> bool:
    """Baixa em streaming. Retorna False se o arquivo não existe (404)."""
    if destino.exists() and not forcar:
        log.info(f"Já existe, pulando: {destino.name}")
        return True
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".part")
    for i in range(1, tentativas + 1):
        try:
            with requests.get(url, stream=True, timeout=300, verify=CA_BUNDLE) as r:
                if r.status_code == 404:
                    log.warning(f"Não encontrado (404): {url}")
                    return False
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)
            tmp.replace(destino)
            log.info(f"Baixado: {destino.name}")
            return True
        except requests.exceptions.SSLError as e:
            raise RuntimeError(f"Erro de certificado em {url}. Verifique certs/: {e}") from e
        except requests.RequestException as e:
            log.warning(f"Tentativa {i}/{tentativas} falhou para {url}: {e}")
            time.sleep(5 * i)
    tmp.unlink(missing_ok=True)
    raise RuntimeError(f"Falha ao baixar {url} após {tentativas} tentativas")


def main():
    criar_bundle_ca()
    for ano in range(ANO_INICIAL, ANO_ATUAL + 1):
        # anos recentes são sempre baixados de novo: o ano corrente é atualizado todo mês e o anterior pode receber revisões
        forcar = ano >= ANO_ATUAL - 1
        for tipo, pasta in [("EXP", "exportacoes"), ("IMP", "importacoes")]:
            nome = f"{tipo}_{ano}_MUN.csv"
            ok = baixar(f"{URL_MUN}/{nome}", DATA_DIR / pasta / nome, forcar=forcar)
            # 404 só é aceitável no ano corrente (ex.: janeiro, antes da 1ª publicação)
            if not ok and ano != ANO_ATUAL:
                raise RuntimeError(f"Arquivo obrigatório não encontrado: {nome}")

    for nome in TABELAS_MESTRES:
        ok = baixar(f"{URL_TAB}/{nome}", DATA_DIR / "dados_mestres" / nome, forcar=True)
        if not ok:
            raise RuntimeError(f"Tabela mestre não encontrada: {nome}")

    log.info("Download concluído.")


if __name__ == "__main__":
    main()