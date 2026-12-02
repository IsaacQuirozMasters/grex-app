# Grex: guía para trabajar en este repositorio

Grex es una app para organizar la iglesia: cultos y puestos, limpieza y
talentos, avisos de inasistencia, anuncios y una agenda para oyentes.

| Carpeta | Qué es |
|---|---|
| `servidor/` | API y panel web del pastor. Django 5.2 + Django REST Framework. |
| `android/` | App en Kotlin + Jetpack Compose. Módulo `core` (Kotlin puro) y módulo `app`. |
| `docs/` | `DECISIONES.md` (por qué se hizo así) y `PERMISOS.md` (quién ve qué). |

Antes de un cambio importante, lee `docs/DECISIONES.md` y `docs/PERMISOS.md`.

## Servidor

Todo se corre dentro de `servidor/`, con Python 3.12 o más nuevo.

```bash
cd servidor
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                # sin PostgreSQL: comenta DATABASE_URL y se usa SQLite

python manage.py migrate
python manage.py test               # pruebas (sobre todo de permisos y privacidad)
python manage.py cargar_demo        # datos de prueba (una semana, como el mockup); solo con DEBUG=True
python manage.py cargar_realista    # otra iglesia con 7 semanas de datos realistas (--reiniciar la recrea)
python manage.py runserver          # para un teléfono real: runserver 0.0.0.0:8000
```

Cuentas de prueba (contraseña `demo-iglesia-2026`): pastor `5500000001`,
Daniel (miembro) `5500000003`, Carmen (líder de limpieza) `5500000006`.
`cargar_demo` muestra al final el código para oyentes.
En `cargar_realista` los celulares son 55100000xx: Andrés (miembro con más
cosas) `5510000003`, pastor Roberto `5510000001`.

`TIME_ZONE` en `.env` debe ser la zona de la iglesia (por ejemplo
`America/Cancun`): con ella se crean las horas de los datos de prueba.

## Android

Todo se corre dentro de `android/`. Requisitos:

- Gradle necesita Java 17 o 21. Si no hay `JAVA_HOME`, sirve el `jbr` que trae
  Android Studio.
- `android/local.properties` con `sdk.dir=<ruta de tu SDK>`. Este archivo no se
  sube a git.
- En Windows usa `gradlew.bat` en lugar de `./gradlew`.

```bash
cd android
./gradlew :core:test                # pruebas del cliente de la API, sin emulador
./gradlew :app:assembleDebug        # compila la app de prueba
./gradlew :app:installDebug         # la instala en el emulador o teléfono conectado
```

El emulador ve la computadora en `10.0.2.2:8000`. Para un teléfono real, sigue
`android/README.md` (cambiar `API_URL` en `debug` y `ALLOWED_HOSTS`).

Para ver la pantalla desde la terminal:

```bash
adb shell screencap -p /sdcard/captura.png
adb pull /sdcard/captura.png
```

Al corregir errores de compilación:

- Cambios mínimos. No rediseñar pantallas ni cambiar lo que hace la app sin
  preguntarle a Isaac.
- No subir versiones de `gradle/libs.versions.toml` salvo que el error lo
  exija; si se sube una, decir cuál y por qué. Se suben de una en una (D-019).
- No usar APIs experimentales de Compose (`@OptIn`); buscar la alternativa
  estable.

## Reglas del proyecto

### Idioma y comentarios

- Todo en español: nombres de clases, funciones y variables, comentarios y
  mensajes de commit.
- Comenta el código pensando en quien le dé continuidad: explica el porqué,
  no solo el qué.

### Cuidar, no vigilar

- Los permisos se deciden en el servidor (`docs/PERMISOS.md`,
  `nucleo/permisos.py` y las vistas). La app solo muestra lo que el servidor
  le manda; esconder un botón no es un permiso.
- Lo privado, como los motivos de inasistencia o si alguien ya hizo su tarea,
  solo lo ve quien lo necesita.
- Cada regla de permisos nueva lleva su prueba en el servidor. Si cambias una
  regla, cambia también su prueba y la tabla de `docs/PERMISOS.md`.
- Las notificaciones nunca llevan el motivo de una inasistencia (D-017).

### Lo que la app no hace

- No se registra el dinero de los talentos (D-015).
- No hay menores en la app.
- La retroalimentación a los líderes es anónima.

### Datos sensibles

- Los datos religiosos y de salud son datos personales sensibles (LFPDPPP):
  se pide consentimiento expreso y se guarda solo lo necesario (D-012).
- La bitácora de cambios nunca guarda contraseñas (D-013).

### Android

- Ningún texto de la app va en el código: todo en
  `app/src/main/res/values/strings.xml` (D-021).
- El módulo `core` no usa nada de Android: debe poder llevarse a iPhone con
  Compose Multiplatform (D-003, D-019).
- Si cambia un serializer del servidor, se vuelven a capturar las respuestas de
  `android/core/src/test/resources/respuestas/` y se corre `:core:test`.

### Decisiones

- Las decisiones importantes se anotan en `docs/DECISIONES.md` con fecha y
  motivo. Si una cambia, no se borra: se marca como reemplazada. La siguiente
  es **D-027**.

## Git

- Commits pequeños, con mensajes en español.
- Un cambio en la API y su cambio en la app van en el mismo commit (D-018).
- Nunca subir `.env`, `local.properties`, llaves de firma ni archivos de
  Firebase (ya están en los `.gitignore`).
- Preguntar a Isaac antes de hacer push.
