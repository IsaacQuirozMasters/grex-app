# Grex: servidor

Servidor de **Grex**, la app móvil de organización y cuidado para iglesias.
*Grex* es «rebaño» en latín: de ahí vienen «congregación» y la «grey» de
1 Pedro 5:2.

Esta es la **Fase 1**: calendario de cultos y puestos, roles de limpieza y
talentos, avisos de inasistencia, anuncios y la agenda pública para oyentes.

Está hecho con **Django + Django REST Framework** sobre **PostgreSQL**. La app
de Android (Kotlin) consumirá esta API. El panel de administración de Django
sirve como panel web para el pastor y el copastor.

Antes de cambiar algo importante, lee:

- [`docs/DECISIONES.md`](../docs/DECISIONES.md): qué se decidió y por qué.
- [`docs/PERMISOS.md`](../docs/PERMISOS.md): quién puede ver y hacer cada cosa.

## Requisitos

- Python 3.12 o más nuevo (probado con 3.13)
- PostgreSQL 14 o más nuevo (probado con 16)

## Ponerlo a andar en tu computadora

Todo se corre dentro de la carpeta `servidor/`.

```bash
cd servidor
python -m venv venv
source venv/bin/activate          # En Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # y ajusta los valores

# Crea la base de datos en PostgreSQL (una sola vez)
createuser -P iglesia             # contraseña: la que pongas en DATABASE_URL
createdb -O iglesia iglesia

python manage.py migrate
python manage.py preparar_grupos  # crea el grupo «Pastores» del panel
python manage.py createsuperuser  # tu cuenta de administrador técnico
python manage.py runserver
```

- Panel: http://localhost:8000/admin/
- API: http://localhost:8000/api/

### Datos de prueba

Para ver todo con información, como en el mockup:

```bash
python manage.py cargar_demo
```

Crea la «Iglesia de prueba» con pastor, líderes, miembros, un culto con sus
puestos, turnos de limpieza y talentos, un ayuno y anuncios. Al final muestra
el código para oyentes y la contraseña de las cuentas. Solo corre con
`DEBUG=True`.

Para probar como si fuera una iglesia de verdad:

```bash
python manage.py cargar_realista              # --reiniciar la borra y la vuelve a crear
```

Crea otra iglesia, «Iglesia de prueba realista», con veinte personas y siete
semanas de datos: cultos con puestos en todos sus estados, oración, vigilias,
un ayuno, una campaña, eventos especiales, avisos de inasistencia, turnos
hechos y pendientes, cumpleaños y anuncios vigentes y vencidos. Al final
muestra las cuentas para entrar.

## Pruebas automáticas

```bash
python manage.py test
```

Las pruebas revisan sobre todo las reglas de privacidad: que el oyente nunca
vea nombres, que un aviso de inasistencia solo lo vean quien avisó, su líder y
los pastores, que el «ya lo hice» de un turno no lo vean los demás, y que una
iglesia nunca vea datos de otra. **Si cambias una regla de permisos, cambia
también su prueba y `docs/PERMISOS.md`.**

## Cómo está organizado

| Carpeta | Qué tiene |
|---|---|
| `config/` | Configuración del proyecto y rutas (`settings.py`, `urls.py`) |
| `nucleo/` | Piezas comunes: modelo base por iglesia, permisos, ayudas para vistas y pruebas |
| `iglesias/` | La iglesia y su código de invitación |
| `cuentas/` | Personas, registro, inicio de sesión y aprobación de cuentas |
| `ministerios/` | Ministerios y quién es líder o miembro de cada uno |
| `calendario/` | Eventos, puestos del culto, ayunos, avisos de inasistencia, cumpleaños y agenda pública |
| `tareas/` | Turnos de limpieza y talentos |
| `anuncios/` | Anuncios con audiencia, vencimiento y flyer |
| `notificaciones/` | Celulares registrados, envío de notificaciones y recordatorios diarios |

## La API

Todas las rutas piden el encabezado `Authorization: Token <token>`, salvo las
marcadas como públicas.

| Método y ruta | Para qué |
|---|---|
| `POST /api/auth/token/` | Iniciar sesión con `{"telefono", "password"}`. Pública. |
| `POST /api/registro/` | Pedir cuenta con el código de la iglesia. Queda pendiente. Pública. |
| `GET /api/publico/{código}/agenda/` | Lo que ve un oyente: horarios y anuncios, sin nombres. Pública. |
| `GET, PATCH /api/yo/` | Mis datos, mis ministerios y si mi cuenta ya está aprobada |
| `GET /api/ministerios/` | Ministerios de mi iglesia |
| `GET /api/eventos/?desde=&hasta=` | Calendario con puestos (por defecto, de hoy a 30 días) |
| `POST /api/puestos/{id}/confirmar/` | Confirmar mi puesto |
| `POST /api/puestos/{id}/pedir-cambio/` | Pedir cambio de mi puesto |
| `POST /api/puestos/{id}/reasignar/` | `{"persona": id}`. Pastores o líder del ministerio. |
| `GET, POST /api/avisos/` | Avisos de inasistencia |
| `GET /api/cumpleanos/?desde=&hasta=` | Cumpleaños de quien decidió mostrarlo |
| `GET, POST /api/tareas/` | Turnos de limpieza y talentos (`?tipo=`, `?mios=1`) |
| `POST /api/tareas/{id}/hecho/` | `{"hecho": true}` |
| `POST /api/tareas/{id}/comentario/` | `{"comentario": "Pozole"}`: qué voy a cocinar |
| `POST /api/tareas/copiar-semana/` | `{"ministerio", "semana"}`: repetir el rol la semana siguiente |
| `GET, POST /api/anuncios/` | Anuncios vigentes que me tocan; publicar (multipart para el flyer) |
| `GET /api/miembros/` | Cuentas por aprobar. Solo pastores. |
| `POST /api/miembros/{id}/aprobar/` | Aprobar una cuenta. Solo pastores. |
| `POST, DELETE /api/dispositivos/` | Registrar o quitar el token de notificaciones del celular |

## Dar acceso al panel al pastor y al copastor

1. Entra al panel con tu superusuario.
2. En **Personas**, abre al pastor y marca **Es staff** (staff status).
3. Agrégalo al grupo **Pastores**.

Cada pastor solo ve lo de su iglesia. Los líderes no entran al panel: usan la
app, que les muestra solo lo de su ministerio.

## Recordatorios diarios

En el servidor, programa este comando cada mañana (por ejemplo con cron):

```bash
python manage.py enviar_recordatorios
```

Avisa a quien le toca limpieza o talento ese día y a quien tiene un puesto
sin confirmar en un culto dentro de dos días.

## Publicar el servidor (Railway)

El servidor se publica con el `Dockerfile` de esta carpeta (D-023). Al
arrancar, `arrancar.sh` aplica las migraciones, actualiza el grupo «Pastores»
y levanta gunicorn. Para probar la imagen en tu computadora:

```bash
docker build -t grex-servidor .
```

### La primera vez

1. En Railway, crea un proyecto: **Deploy from GitHub repo** → `grex-app`.
2. En el servicio, en **Settings**:
   - **Root Directory**: `servidor` (ahí está el `Dockerfile`).
   - **Healthcheck Path**: `/salud/`.
3. Agrega una base: **New → Database → PostgreSQL**.
4. Agrega un volumen al servicio del servidor, montado en `/datos`.
5. En **Variables** del servidor:

   | Variable | Valor |
   |---|---|
   | `SECRET_KEY` | una nueva: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
   | `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` (la referencia a la base) |
   | `ALLOWED_HOSTS` | `api.tudominio.com,healthcheck.railway.app` |
   | `CSRF_TRUSTED_ORIGINS` | `https://api.tudominio.com` |
   | `MEDIA_ROOT` | `/datos/media` |
   | `TIME_ZONE` | `America/Cancun` |
   | `NUM_PROXIES` | `1` (el proxy de Railway; sin esto el límite de intentos se puede saltar) |
   | `PRIVACIDAD_DOMICILIO` | domicilio del responsable, para el aviso de privacidad |
   | `PRIVACIDAD_CORREO` | correo para las solicitudes de privacidad |

   `DEBUG=False` y `FORZAR_HTTPS=True` ya vienen en el `Dockerfile`.
   `healthcheck.railway.app` es el nombre con el que Railway revisa `/salud/`.
6. En **Settings → Networking → Custom Domain**, agrega `api.tudominio.com` y
   crea en tu proveedor de dominio el registro CNAME que te indique Railway.
7. Crea tu cuenta de administrador técnico desde tu computadora, con la CLI
   de Railway:

   ```bash
   railway link
   railway run python manage.py createsuperuser
   ```

   Nunca corras `cargar_demo` ni `cargar_realista` en el servidor real.
8. Comprueba el límite de intentos: equivócate de contraseña 31 veces seguidas
   desde tu computadora. El intento 31 debe responder 429, y desde otro
   celular (con datos móviles) debe poder entrar. Si también al otro celular le
   sale 429, Railway tiene más de un proxy: sube `NUM_PROXIES` a `2`.

### Recordatorios diarios

Crea en el mismo proyecto un segundo servicio con el mismo repositorio, las
mismas variables y el volumen sin montar, con:

- **Cron Schedule**: `0 12 * * *` (las 7:00 en Cancún, que está en UTC-5 todo el año; Railway usa UTC).
- **Custom Start Command**: `python manage.py enviar_recordatorios`.

### Aviso de privacidad

El aviso integral se publica en `https://api.tudominio.com/privacidad/` (D-024).
Esa misma dirección es la que pide Google Play. Mientras falten
`PRIVACIDAD_DOMICILIO` o `PRIVACIDAD_CORREO`, la página muestra «[PENDIENTE]»
en rojo. Si cambias el texto, sube la versión en `AVISO_PRIVACIDAD` de
`config/settings.py` y el resumen en `strings.xml` de la app.

### Cuando alguien pide borrar sus datos (D-026)

La ley da 20 días para responder y 15 más para cumplir. Después de comprobar
que la solicitud es de la persona (por ejemplo, que el correo llegue con su
identificación):

```bash
railway run python manage.py borrar_cuenta 9981234567
```

Pide escribir el celular otra vez para confirmar. Borra la cuenta, sus avisos
de inasistencia y sus copias en la bitácora, y deja libres sus puestos y
turnos para reasignarlos. Al terminar, contesta a la persona que su solicitud
quedó atendida.

### Respaldos diarios (D-025)

Cada noche, el servicio de `respaldos/` saca una copia de la base, comprueba
que salió completa, la cifra con tu llave pública y la sube a Cloudflare R2.
Si algo falla, la ejecución sale en rojo en Railway y no se sube nada.

**Una sola vez:**

1. En tu Mac, crea la llave: `brew install age` y luego
   `age-keygen -o grex-llave-respaldos.txt`. El archivo es la **llave privada**:
   guárdalo en tu gestor de contraseñas y en una USB. **Si se pierde, los
   respaldos ya no se pueden abrir.** Nunca la subas a Railway ni a git. La
   línea `# public key: age1…` es la llave pública.
2. En Cloudflare, en **R2**, crea el bucket `grex-respaldos`. En **Settings →
   Object lifecycle rules**, agrega una regla para borrar los objetos a los
   30 días; el aviso de privacidad promete ese plazo.
3. En **R2 → Manage API tokens**, crea un token con permiso **Object Read &
   Write** solo para ese bucket. Anota el *Access Key ID*, el *Secret Access
   Key* y el *endpoint* (`https://<id>.r2.cloudflarestorage.com`).
4. En Railway, crea un servicio nuevo con el mismo repositorio:
   - **Root Directory**: `servidor/respaldos`
   - **Cron Schedule**: `0 8 * * *` (las 3:00 en Cancún)
   - **Variables**: `DATABASE_URL=${{Postgres.DATABASE_URL}}`,
     `RESPALDO_LLAVE_PUBLICA` (la `age1…`), `R2_ENDPOINT`, `R2_BUCKET`,
     `R2_ACCESS_KEY_ID` y `R2_SECRET_ACCESS_KEY`.
5. Revisa la versión de PostgreSQL de Railway (`SELECT version();`). Si no es
   la 17, cambia `PG_VERSION` en `respaldos/Dockerfile`.

**Restaurar** (en una base nueva y vacía; nunca sobre la que está en uso sin
haberlo probado antes):

```bash
age -d -i grex-llave-respaldos.txt grex-AAAA-MM-DDTHHMMZ.sql.gz.age | gunzip | psql "<DATABASE_URL de la base nueva>"
```

Una vez al mes, restaura el último respaldo en una base de prueba: un
respaldo que nunca se probó no es un respaldo.

Pendiente: los flyers (volumen `/datos/media`) no entran en este respaldo.
Si se pierden, se pueden volver a subir; los datos de las personas no.

## Lo que sigue

- Revisar el aviso de privacidad con alguien que sepa del tema (D-024).
- Configurar Firebase Cloud Messaging y probar el modo `fcm`.
