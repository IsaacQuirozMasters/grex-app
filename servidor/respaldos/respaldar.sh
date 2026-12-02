#!/bin/sh
# Saca una copia de la base, comprueba que está completa, la cifra y la sube.
#
# Variables (en el servicio de respaldos de Railway):
#   DATABASE_URL            la base, igual que el servidor: ${{Postgres.DATABASE_URL}}
#   RESPALDO_LLAVE_PUBLICA  llave pública de age (empieza con «age1…»)
#   R2_ENDPOINT             https://<id de cuenta>.r2.cloudflarestorage.com
#   R2_BUCKET               nombre del bucket, por ejemplo grex-respaldos
#   R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   token de R2 con permiso solo de escritura en ese bucket
#
# La copia lleva datos sensibles (D-012): nunca se guarda sin cifrar fuera
# de este contenedor, y la llave privada no vive en Railway.
set -eu
# Si pg_dump falla a la mitad, que falle todo y no se suba una copia rota.
set -o pipefail

: "${DATABASE_URL:?Falta DATABASE_URL}"
: "${RESPALDO_LLAVE_PUBLICA:?Falta RESPALDO_LLAVE_PUBLICA}"
: "${R2_ENDPOINT:?Falta R2_ENDPOINT}"
: "${R2_BUCKET:?Falta R2_BUCKET}"
: "${R2_ACCESS_KEY_ID:?Falta R2_ACCESS_KEY_ID}"
: "${R2_SECRET_ACCESS_KEY:?Falta R2_SECRET_ACCESS_KEY}"

fecha=$(date -u +%Y-%m-%dT%H%MZ)
copia=/tmp/grex-$fecha.sql
cifrada=$copia.gz.age

pg_dump --no-owner --no-privileges --dbname="$DATABASE_URL" --file="$copia"

# pg_dump escribe esta línea al final solo si terminó bien.
if ! tail -n 5 "$copia" | grep -q "PostgreSQL database dump complete"; then
    echo "La copia quedó incompleta; no se sube." >&2
    exit 1
fi

gzip -c "$copia" | age --recipient "$RESPALDO_LLAVE_PUBLICA" > "$cifrada"
rm -f "$copia"

# rclone se configura por variables, sin archivo de configuración.
export RCLONE_CONFIG_R2_TYPE=s3
export RCLONE_CONFIG_R2_PROVIDER="${R2_PROVEEDOR:-Cloudflare}"
export RCLONE_CONFIG_R2_ENDPOINT="$R2_ENDPOINT"
export RCLONE_CONFIG_R2_ACCESS_KEY_ID="$R2_ACCESS_KEY_ID"
export RCLONE_CONFIG_R2_SECRET_ACCESS_KEY="$R2_SECRET_ACCESS_KEY"
# El token solo puede escribir en el bucket, no revisar si existe.
export RCLONE_CONFIG_R2_NO_CHECK_BUCKET=true

rclone copyto "$cifrada" "r2:$R2_BUCKET/postgres/$(basename "$cifrada")"
echo "Respaldo subido: postgres/$(basename "$cifrada") ($(wc -c < "$cifrada") bytes)"
rm -f "$cifrada"
