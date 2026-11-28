import logging

import boto3
from botocore.exceptions import ClientError
from config import BUCKET, PREFIXO, DATA_DIR

log = logging.getLogger(__name__)
s3 = boto3.client("s3")  # credenciais lidas do .env (carregado pelo config)


def ja_existe_igual(key: str, tamanho: int) -> bool:
    try:
        meta = s3.head_object(Bucket=BUCKET, Key=key)
        return meta["ContentLength"] == tamanho
    except ClientError as e:
        codigo = e.response["Error"]["Code"]
        if codigo in ("404", "403", "NoSuchKey"):
            return False
        raise


def main():
    for arquivo in sorted(DATA_DIR.rglob("*.csv")):
        pasta = arquivo.parent.name  # exportacoes / importacoes / dados_mestres
        if pasta in ("exportacoes", "importacoes"):
            ano = arquivo.stem.split("_")[1]
            key = f"{PREFIXO}/{pasta}/ano={ano}/{arquivo.name}"
        else:
            key = f"{PREFIXO}/{pasta}/{arquivo.name}"

        if ja_existe_igual(key, arquivo.stat().st_size):
            log.info(f"Já existe, pulando: s3://{BUCKET}/{key}")
            continue
        s3.upload_file(str(arquivo), BUCKET, key)
        log.info(f"Enviado: s3://{BUCKET}/{key}")
        
        log.info("Upload concluído.")


if __name__ == "__main__":
    main()