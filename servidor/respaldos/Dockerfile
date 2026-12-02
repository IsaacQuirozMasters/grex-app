# Respaldo diario de la base de Grex (D-025). Corre como trabajo programado
# (cron) en Railway: saca la copia, la cifra y la sube a Cloudflare R2.
#
# La versión de PostgreSQL debe ser la misma que la del servidor de la base
# (en Railway: SELECT version();). pg_dump más viejo que el servidor no funciona.
ARG PG_VERSION=17
FROM postgres:${PG_VERSION}-alpine

# age cifra la copia con la llave pública; rclone la sube a R2.
RUN apk add --no-cache age rclone

COPY respaldar.sh /respaldar.sh
CMD ["sh", "/respaldar.sh"]
