"""
Etapa 2: ingestão no Data Lake (S3).

Envia os arquivos de data/raw/ para s3://<bucket>/<prefixo>/, sem alterá-los:
- exportacoes/ano=2023/EXP_2023_MUN.csv
- importacoes/ano=2023/IMP_2023_MUN.csv
- dados_mestres/NCM_SH.csv ...

A pasta "ano=2023" segue o padrão Hive (coluna=valor), que o DuckDB entende.

Uso: python src/upload_s3.py
"""

import logging

import boto3
from botocore.exceptions import ClientError
from config import BUCKET, PREFIXO, DATA_DIR

log = logging.getLogger(__name__)
s3 = boto3.client("s3")  # credenciais lidas do .env (carregado pelo config)


def ja_existe_igual(key: str, tamanho: int) -> bool:
    """Indica se o arquivo já está no S3 com o mesmo tamanho (nesse caso, não reenvia).

    head_object consulta os dados do arquivo no S3 sem baixá-lo.
    404 = não existe. 403 também é tratado como "não existe": sem permissão de
    listar o bucket, a AWS responde 403 para arquivos inexistentes.
    Qualquer outro erro (credencial inválida, rede) é repassado.
    """
    try:
        meta = s3.head_object(Bucket=BUCKET, Key=key)
        return meta["ContentLength"] == tamanho
    except ClientError as e:
        codigo = e.response["Error"]["Code"]
        if codigo in ("404", "403", "NoSuchKey"):
            return False
        raise


def main():
    # rglob percorre data/raw/ e todas as subpastas atrás de arquivos .csv
    for arquivo in sorted(DATA_DIR.rglob("*.csv")):
        pasta = arquivo.parent.name  # exportacoes / importacoes / dados_mestres

        # Monta a "key" (o caminho do arquivo dentro do bucket)
        if pasta in ("exportacoes", "importacoes"):
            ano = arquivo.stem.split("_")[1]  # "EXP_2023_MUN" -> "2023"
            key = f"{PREFIXO}/{pasta}/ano={ano}/{arquivo.name}"
        else:
            key = f"{PREFIXO}/{pasta}/{arquivo.name}"

        # Reexecução: arquivo idêntico (mesmo tamanho) já enviado é ignorado
        if ja_existe_igual(key, arquivo.stat().st_size):
            log.info(f"Já existe, pulando: s3://{BUCKET}/{key}")
            continue
        s3.upload_file(str(arquivo), BUCKET, key)
        log.info(f"Enviado: s3://{BUCKET}/{key}")

    log.info("Upload concluído.")


if __name__ == "__main__":
    main()
