#!/bin/sh
# Bootstrap idempotente do Lakekeeper: aceita termos e cria o warehouse Iceberg no RustFS.
set -eu
URL="${LAKEKEEPER_URL:-http://lakekeeper:8181}"

code=$(curl -s -o /tmp/boot -w '%{http_code}' -X POST "$URL/management/v1/bootstrap" \
  -H 'Content-Type: application/json' -d '{"accept-terms-of-use": true}')
echo "bootstrap: $code $(cat /tmp/boot)"

# Sem STS e sem remote signing: Trino, pyiceberg e Airbyte usam as próprias credenciais S3
# (o remote signing do Lakekeeper recusa operações em prefixos de namespace feitas pelo Airbyte).
PROFILE='{
    "type": "s3",
    "bucket": "'"$LAKEHOUSE_BUCKET"'",
    "key-prefix": "warehouse",
    "endpoint": "'"$LAKEKEEPER_STORAGE_ENDPOINT"'",
    "region": "'"$S3_REGION"'",
    "path-style-access": true,
    "flavor": "s3-compat",
    "sts-enabled": false,
    "remote-signing-enabled": false
  }'
CREDENTIAL='{
    "type": "s3",
    "credential-type": "access-key",
    "aws-access-key-id": "'"$S3_ACCESS_KEY"'",
    "aws-secret-access-key": "'"$S3_SECRET_KEY"'"
  }'

WH_ID=$(curl -sf "$URL/management/v1/warehouse" | tr '{' '\n' | grep "\"name\":\"$LAKEHOUSE_WAREHOUSE\"" | sed -n 's/.*"id":"\([^"]*\)".*/\1/p' | head -1)
if [ -n "$WH_ID" ]; then
  # idempotente: reaplica o storage profile (endpoint, remote signing) no warehouse existente
  code=$(curl -s -o /tmp/st -w '%{http_code}' -X POST "$URL/management/v1/warehouse/$WH_ID/storage" \
    -H 'Content-Type: application/json' \
    -d "{\"storage-profile\": $PROFILE, \"storage-credential\": $CREDENTIAL}")
  case "$code" in
    200|204) echo "warehouse '$LAKEHOUSE_WAREHOUSE' já existe ($WH_ID): storage profile reaplicado" ;;
    *)       echo "falha ao atualizar storage ($code):"; cat /tmp/st; exit 1 ;;
  esac
  exit 0
fi

code=$(curl -s -o /tmp/wh -w '%{http_code}' -X POST "$URL/management/v1/warehouse" \
  -H 'Content-Type: application/json' \
  -d "{\"warehouse-name\": \"$LAKEHOUSE_WAREHOUSE\", \"storage-profile\": $PROFILE, \"storage-credential\": $CREDENTIAL}")
case "$code" in
  200|201) echo "warehouse '$LAKEHOUSE_WAREHOUSE' criado" ;;
  409)     echo "warehouse '$LAKEHOUSE_WAREHOUSE' já existe" ;;
  *)       echo "falha ao criar warehouse ($code):"; cat /tmp/wh; exit 1 ;;
esac

# Os namespaces (landing, source_aligned, consumer_aligned) são criados pelos
# próprios escritores: ingestor de eventos/Airbyte (landing) e dbt (demais).
