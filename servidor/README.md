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

## Lo que sigue

- Redactar el aviso de privacidad y mostrarlo en la app antes de registrarse.
- Elegir dónde se va a alojar el servidor.
- Configurar Firebase Cloud Messaging y probar el modo `fcm`.
- Empezar la app de Android (Kotlin + Jetpack Compose).
