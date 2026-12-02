"""
Configuración del servidor de Grex, la app de organización para iglesias.

Todo lo que cambia entre tu computadora y el servidor (claves, base de datos,
modo de depuración) se lee de variables de entorno. Así el mismo código
funciona en los dos lugares y ninguna clave queda guardada en el repositorio.
Copia `.env.example` a `.env` y ajústalo; `manage.py` lo carga solo.
"""

import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent


def _cargar_env(ruta):
    """Carga un archivo .env sencillo (CLAVE=valor) sin dependencias extra.

    Las variables que ya existen en el entorno tienen prioridad, para que en
    el servidor mande la configuración real y no el archivo.
    """
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


_cargar_env(BASE_DIR / ".env")


def _bool(nombre, por_defecto=False):
    return os.environ.get(nombre, str(por_defecto)).lower() in {"1", "true", "si", "sí", "yes"}


# --- Seguridad -------------------------------------------------------------

SECRET_KEY = os.environ.get("SECRET_KEY", "solo-para-desarrollo-cambiala-en-el-servidor")
DEBUG = _bool("DEBUG", False)
# 10.0.2.2 es la computadora vista desde el emulador de Android.
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1,10.0.2.2").split(",") if h.strip()]


# --- Aplicaciones ----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Terceros
    "rest_framework",
    "rest_framework.authtoken",
    "simple_history",  # bitácora de cambios (quién cambió qué y cuándo)
    # Propias
    "nucleo",
    "iglesias",
    "cuentas",
    "ministerios",
    "calendario",
    "tareas",
    "anuncios",
    "notificaciones",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Sirve los archivos del panel (CSS y JS del admin) sin necesidad de nginx.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Guarda en la bitácora qué usuario hizo cada cambio.
    "simple_history.middleware.HistoryRequestMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# --- Base de datos ---------------------------------------------------------
# En el servidor: DATABASE_URL=postgres://usuario:clave@host:5432/base
# Sin DATABASE_URL se usa SQLite, solo para probar rápido en tu computadora.

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Usuario propio desde el inicio: cambiarlo después es muy difícil en Django.
AUTH_USER_MODEL = "cuentas.Usuario"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]


# --- Idioma y hora ---------------------------------------------------------

LANGUAGE_CODE = "es-mx"
TIME_ZONE = os.environ.get("TIME_ZONE", "America/Cancun")
USE_I18N = True
USE_TZ = True


# --- Archivos --------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
# Aquí se guardan los flyers de los anuncios. En el servidor debe apuntar a un
# disco persistente (en Railway, el volumen montado en /datos/media): el disco
# del contenedor se borra en cada despliegue y con él se perderían los flyers.
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Comprimidos, pero sin manifiesto: con manifiesto las pruebas fallarían
    # al no haber corrido collectstatic.
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}


# --- API -------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        # La app de Android manda un token en cada petición.
        "rest_framework.authentication.TokenAuthentication",
        # La sesión permite probar la API desde el navegador estando en el admin.
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Por defecto todo requiere un miembro aprobado; lo público se abre a mano.
    "DEFAULT_PERMISSION_CLASSES": ["nucleo.permisos.EsMiembroAprobado"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
    # Límite para las rutas sin sesión (registro, inicio de sesión, agenda de
    # oyentes), para que nadie pueda probar códigos o contraseñas sin parar.
    "DEFAULT_THROTTLE_RATES": {"anon": os.environ.get("LIMITE_ANONIMOS", "30/min")},
    # Cuántos proxies hay delante del servidor (en Railway, 1). Con esto DRF
    # toma la IP que agregó el proxy y no la que diga el cliente: sin ello,
    # cualquiera puede inventar un X-Forwarded-For distinto en cada intento y
    # saltarse el límite. En tu computadora no hay proxy: se deja vacío.
    "NUM_PROXIES": int(os.environ["NUM_PROXIES"]) if os.environ.get("NUM_PROXIES") else None,
}

# El límite de intentos cuenta en la caché. La caché por defecto vive en la
# memoria de cada proceso, y gunicorn corre varios: cada uno contaría por su
# lado y el límite no frenaría a nadie. En la base la comparten todos los
# procesos sin pagar otro servicio. La tabla la crea `createcachetable`
# (arrancar.sh). En tu computadora (DEBUG=True) hay un solo proceso y basta la
# memoria, así no hace falta crear la tabla.
if DEBUG:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
else:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "cache_grex"}}


# --- Aviso de privacidad ---------------------------------------------------
# Lo exige la LFPDPPP (art. 15): quién es el responsable y cómo contactarlo.
# Se configura por entorno para no tener el domicilio en el repositorio.
# Si cambias el texto del aviso, cambia también la versión: cada cuenta guarda
# la versión que aceptó, como constancia del consentimiento (D-012, D-024).
AVISO_PRIVACIDAD = {
    "version": "2026-12-02",
    "responsable": os.environ.get("PRIVACIDAD_RESPONSABLE", "Isaac Quiroz Madrigal"),
    "domicilio": os.environ.get("PRIVACIDAD_DOMICILIO", ""),
    "correo": os.environ.get("PRIVACIDAD_CORREO", ""),
}


# --- Notificaciones --------------------------------------------------------
# "consola": solo las escribe en el registro (para desarrollo).
# "fcm": las envía con Firebase Cloud Messaging (ver notificaciones/servicio.py).

NOTIFICACIONES_BACKEND = os.environ.get("NOTIFICACIONES_BACKEND", "consola")
FCM_CREDENCIALES = os.environ.get("FCM_CREDENCIALES", "")  # ruta al JSON de la cuenta de servicio


# --- Registro --------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    # Los errores 500 (django.request) llegan aquí. Sin esto, con DEBUG=False
    # Django no escribe el error en ningún lado y no hay cómo saber qué falló.
    "root": {"handlers": ["consola"], "level": "WARNING"},
    "loggers": {"notificaciones": {"handlers": ["consola"], "level": "INFO", "propagate": False}},
}


# --- Producción ------------------------------------------------------------

# El panel se usa por HTTPS: Django pide saber desde qué dominio llega cada
# formulario. Ejemplo: CSRF_TRUSTED_ORIGINS=https://api.tudominio.com
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # El hosting termina el HTTPS y nos pasa la petición por HTTP con este
    # encabezado; sin él Django creería que todo llega sin cifrar.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Mandar a HTTPS lo que llegue por HTTP. Se activa con una variable (el
    # Dockerfile la prende) para que las pruebas, que van por HTTP, no fallen.
    SECURE_SSL_REDIRECT = _bool("FORZAR_HTTPS", False)
    # El hosting revisa /salud/ por HTTP interno; no hay que redirigirlo.
    SECURE_REDIRECT_EXEMPT = [r"^salud/$"]
    # HSTS: el navegador recuerda usar solo HTTPS. Empieza en una hora; cuando
    # el dominio lleve un tiempo estable se puede subir (por ejemplo a 31536000).
    SECURE_HSTS_SECONDS = int(os.environ.get("HSTS_SEGUNDOS", "3600"))
