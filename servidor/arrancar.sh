#!/bin/sh
# Arranque del servidor en producción: aplica las migraciones pendientes y
# levanta gunicorn. Hoy hay una sola instancia, así que migrar al arrancar es
# seguro; si un día hay varias, la migración debe pasar a un paso aparte.
set -e

python manage.py migrate --noinput
# Tabla de la caché donde se cuentan los intentos de inicio de sesión.
python manage.py createcachetable
python manage.py preparar_grupos

# Dos procesos alcanzan para una iglesia y caben en poca memoria (el hosting
# cobra por memoria usada). El hosting nos dice el puerto en $PORT.
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${GUNICORN_WORKERS:-2}" \
    --timeout 60 \
    --access-logfile -
