"""
Etapa 1: captura dos dados do Comex Stat.

Baixa, para data/raw/:
- exportacoes/ e importacoes/: um arquivo por ano (EXP_2010_MUN.csv ...), de 2010 ao ano atual;
- dados_mestres/: tabelas que traduzem os códigos (produtos, países, municípios, UFs).

Uso: python src/download.py
"""

import logging
import time
from pathlib import Path

import certifi
import requests
from config import (
    ANO_INICIAL, ANO_ATUAL, DATA_DIR, URL_MUN, URL_TAB, TABELAS_MESTRES,
    CERT_INTERMEDIARIO, CA_BUNDLE,
)

log = logging.getLogger(__name__)


def criar_bundle_ca() -> Path:
    """Junta as raízes confiáveis (certifi) com o intermediário que o servidor do MDIC não envia.

    O servidor balanca.mdic.gov.br apresenta só o próprio certificado, sem o
    intermediário "AC SERPRO AR46 OV TLS CA 2025". O navegador completa essa
    cadeia sozinho; o Python não. Em vez de desligar a verificação
    (verify=False, inseguro), criamos um arquivo com as raízes públicas + o
    intermediário salvo em certs/, e o requests passa a confiar na cadeia completa.
    """
    CA_BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    raizes = Path(certifi.where()).read_text()
    intermediario = CERT_INTERMEDIARIO.read_text()
    CA_BUNDLE.write_text(raizes + "\n" + intermediario)
    return CA_BUNDLE


def baixar(url: str, destino: Path, forcar: bool = False, tentativas: int = 3) -> bool:
    """Baixa um arquivo em streaming. Retorna False se o arquivo não existe (404).

    - forcar=False: se o arquivo já existe em disco, não baixa de novo.
    - Grava primeiro em um arquivo .part e só renomeia ao terminar, para que
      uma queda no meio não corrompa o arquivo bom que já existia.
    - Tenta até `tentativas` vezes, esperando um pouco mais a cada falha.
    """
    if destino.exists() and not forcar:
        log.info(f"Já existe, pulando: {destino.name}")
        return True
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".part")
    for i in range(1, tentativas + 1):
        try:
            # stream=True: o conteúdo chega aos poucos, sem carregar o arquivo todo na memória.
            # verify=CA_BUNDLE: valida o certificado do servidor com a cadeia completa.
            with requests.get(url, stream=True, timeout=300, verify=CA_BUNDLE) as r:
                if r.status_code == 404:
                    log.warning(f"Não encontrado (404): {url}")
                    return False
                r.raise_for_status()  # qualquer outro erro HTTP vira exceção (e nova tentativa)
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024 * 1024):  # blocos de 1 MB
                        f.write(chunk)
            tmp.replace(destino)  # download completo: o .part vira o arquivo final
            log.info(f"Baixado: {destino.name}")
            return True
        except requests.exceptions.SSLError as e:
            # Erro de certificado não se resolve tentando de novo: para na hora.
            raise RuntimeError(f"Erro de certificado em {url}. Verifique certs/: {e}") from e
        except requests.RequestException as e:
            # Falha de rede ou do servidor: espera 5s, depois 10s, e tenta de novo.
            log.warning(f"Tentativa {i}/{tentativas} falhou para {url}: {e}")
            time.sleep(5 * i)
    # Todas as tentativas falharam: remove o arquivo parcial e interrompe.
    tmp.unlink(missing_ok=True)
    raise RuntimeError(f"Falha ao baixar {url} após {tentativas} tentativas")


def main():
    criar_bundle_ca()

    # ---------- Exportações e importações, ano a ano ----------
    for ano in range(ANO_INICIAL, ANO_ATUAL + 1):
        # anos recentes são sempre baixados de novo: o ano corrente é atualizado todo mês e o anterior pode receber revisões
        forcar = ano >= ANO_ATUAL - 1
        for tipo, pasta in [("EXP", "exportacoes"), ("IMP", "importacoes")]:
            nome = f"{tipo}_{ano}_MUN.csv"
            ok = baixar(f"{URL_MUN}/{nome}", DATA_DIR / pasta / nome, forcar=forcar)
            # 404 só é aceitável no ano corrente (ex.: janeiro, antes da 1ª publicação)
            if not ok and ano != ANO_ATUAL:
                raise RuntimeError(f"Arquivo obrigatório não encontrado: {nome}")

    # ---------- Dados mestres (sempre atualizados) ----------
    for nome in TABELAS_MESTRES:
        ok = baixar(f"{URL_TAB}/{nome}", DATA_DIR / "dados_mestres" / nome, forcar=True)
        if not ok:
            raise RuntimeError(f"Tabela mestre não encontrada: {nome}")

    log.info("Download concluído.")


# Executa main() só quando o arquivo é rodado diretamente (python src/download.py),
# e não quando é importado por outro script.
if __name__ == "__main__":
    main()
