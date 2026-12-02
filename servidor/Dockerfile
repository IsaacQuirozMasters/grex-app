# Imagen del servidor de Grex para producción.
# La misma imagen corre en Railway, Render, Fly.io o un VPS con Docker, para
# poder cambiar de hosting sin tocar el código (D-023).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBUG=False \
    FORZAR_HTTPS=True

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Los archivos del panel se juntan al construir la imagen. collectstatic no
# toca la base ni usa la clave real, así que basta una clave de relleno.
RUN SECRET_KEY=solo-para-collectstatic python manage.py collectstatic --noinput

# No correr como root dentro del contenedor.
RUN useradd --create-home grex && chown -R grex /app
USER grex

CMD ["sh", "arrancar.sh"]
