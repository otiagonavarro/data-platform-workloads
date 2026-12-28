#!/bin/sh
# Cria o bucket do lakehouse no RustFS via API S3 (curl com assinatura SigV4).
set -eu
code=$(curl -s -o /tmp/resp -w '%{http_code}' -X PUT \
  --aws-sigv4 "aws:amz:$S3_REGION:s3" --user "$S3_ACCESS_KEY:$S3_SECRET_KEY" \
  "$S3_ENDPOINT/$LAKEHOUSE_BUCKET")
case "$code" in
  200)     echo "bucket '$LAKEHOUSE_BUCKET' criado" ;;
  409)     echo "bucket '$LAKEHOUSE_BUCKET' já existe" ;;
  *)       echo "falha ao criar bucket ($code):"; cat /tmp/resp; exit 1 ;;
esac
