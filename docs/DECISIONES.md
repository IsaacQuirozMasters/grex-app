# Registro de decisiones

Cada decisión importante va aquí con su motivo, para que quien continúe el
proyecto (o nosotros dentro de un año) sepa por qué se hizo así. Si una
decisión cambia, no se borra: se marca como reemplazada y se agrega la nueva.

## D-001 · Servidor con Django y Django REST Framework (30/11/2026)

Isaac ya conoce Django. El admin de Django da un panel web desde el primer día,
y el pastor puede administrar personas, ministerios, cultos y puestos mientras
se construyen las pantallas de líderes en la app.

## D-002 · PostgreSQL como base de datos (30/11/2026)

Los datos están muy relacionados: una persona en varios ministerios con roles
distintos, puestos que unen personas con cultos, avisos ligados a puestos.
PostgreSQL protege esa integridad, por ejemplo no deja un puesto asignado a
alguien que ya no existe. Se consideró MongoDB con su backend oficial para
Django, pero partes del ecosistema de Django todavía dan por hecho una base
relacional.

## D-003 · App Android nativa en Kotlin con Jetpack Compose (30/11/2026)

Es el lenguaje de Isaac y funciona bien en teléfonos sencillos. Si se necesita
iPhone, la vía es Compose Multiplatform, que reutiliza casi todo el código.
Para eso la lógica de la app irá en su propio módulo desde el inicio.
Pendiente: saber si hay hermanos con iPhone.

## D-004 · Varias iglesias desde el inicio (30/11/2026)

Más adelante la app podría ofrecerse a otras iglesias. Cada registro lleva su
iglesia (`nucleo.models.ModeloDeIglesia`) y todas las consultas filtran por la
iglesia de quien pregunta. Agregarlo después habría obligado a rehacer mucho.

## D-005 · Los permisos se deciden en el servidor (30/11/2026)

La app puede esconder botones, pero quien decide es el servidor. Las reglas
están en `docs/PERMISOS.md` y tienen pruebas automáticas.

## D-006 · Roles generales y roles por ministerio (30/11/2026)

Roles generales: pastor, copastor y miembro. Además, cada persona puede ser
líder o miembro de cada ministerio por separado. Se eliminó el rol de
«ministro»: quien predica tiene un **puesto** en el culto, como dirección o
alabanza.

## D-007 · El rol de turnos es público, el «ya lo hice» no (30/11/2026)

Todos ven a quién le toca cada día (y qué cocinará en los talentos, para no
repetir platillo). Si ya se hizo solo lo ven la persona, su líder y los
pastores. Así se cuida sin exhibir a nadie.

## D-008 · Ayunos sin nombres públicos (30/11/2026)

Basado en Mateo 6:16-18. Los miembros ven cuántos turnos están cubiertos; los
nombres los ven el líder del ministerio que organiza y los pastores.

## D-009 · Inicio de sesión con celular; cuentas aprobadas por un pastor (30/11/2026)

Muchos hermanos no usan correo. La app guarda un token. Una cuenta nueva no
ve nada hasta que la aprueba el pastor o el copastor. (Respuesta provisional a
la pregunta abierta «¿quién aprueba a los nuevos miembros?».)

## D-010 · Cultos semanales copiados, no repetición automática (30/11/2026)

Desde el panel se copia un culto a la semana siguiente con sus puestos en
estado «pendiente». Es más simple que una regla de repetición y deja ajustar
cada semana. Se puede automatizar después si hace falta.

## D-011 · Oyentes sin cuenta, con el código de la iglesia (30/11/2026)

Ven horarios, títulos y anuncios marcados para ellos; nunca puestos ni
nombres. Si el código se comparte de más, se cambia en el panel.

## D-012 · Consentimiento expreso al registrarse (30/11/2026)

En México, los datos que revelan creencias religiosas y los de salud son
datos personales sensibles (LFPDPPP vigente desde el 21/03/2025) y requieren
consentimiento expreso. El registro exige aceptar el aviso de privacidad y
guarda la fecha. Pendiente: redactar el aviso y revisarlo con alguien que
sepa del tema.

## D-013 · Bitácora de cambios con django-simple-history (30/11/2026)

Guarda quién cambió qué y cuándo en personas, membresías, eventos, puestos,
turnos y anuncios. Nunca guarda contraseñas. Protege a todos y da
transparencia.

## D-014 · Un solo servicio de notificaciones (30/11/2026)

Todo el código llama a `notificaciones.servicio.enviar()`. En desarrollo solo
se escriben en el registro; en el servidor se envían con Firebase Cloud
Messaging. El modo FCM está escrito pero falta probarlo con un proyecto real.

## D-015 · Talentos sin registro de dinero, por ahora (30/11/2026)

Decisión de Isaac. Se puede agregar después.

## D-016 · Quién publica anuncios (30/11/2026)

Los pastores publican para toda la iglesia o para cualquier ministerio. Los
líderes solo para sus ministerios. Los anuncios vencen solos en su fecha.

## D-017 · El motivo de inasistencia es opcional y no viaja en notificaciones (30/11/2026)

Dar el motivo no es obligatorio, para que no se vuelva un control. La
notificación al líder solo dice quién no asistirá; el motivo se ve dentro de
la app.

## D-018 · Un solo repositorio para servidor, app y documentos (30/11/2026)

El servidor está en `servidor/`, la app en `android/` y los documentos en
`docs/`. Un cambio en la API y su cambio en la app van en el mismo commit, y
quien continúe el proyecto encuentra todo en un lugar.

## D-019 · Cómo está armada la app de Android (30/11/2026)

- Un módulo `core` en Kotlin puro (modelos, cliente de la API, errores) y el
  módulo `app` con las pantallas. Así `core` se puede llevar a iPhone con
  Compose Multiplatform sin reescribirlo (D-003).
- Ktor como cliente HTTP y kotlinx.serialization para el JSON: los dos
  funcionan en Android y en iPhone.
- Las piezas se arman a mano en `Contenedor.kt`, sin Hilt ni Koin: para una
  app de este tamaño es más fácil de leer y de mantener.
- Las versiones de las librerías se fijaron en una combinación conocida que
  funciona junta (`gradle/libs.versions.toml`). Se actualizan con calma, de
  una en una.
- El token de la sesión se guarda en DataStore y no viaja en los respaldos del
  teléfono (`allowBackup="false"`). Si el servidor rechaza el token (por
  ejemplo, porque el pastor dio de baja la cuenta), la app lo borra y regresa
  a la bienvenida.

## D-020 · Identificador de la app provisional: `app.grex` (30/11/2026)

El `applicationId` debe coincidir con un dominio propio. Se usa `app.grex`
mientras se decide y registra el dominio. Hay que cambiarlo **antes** de
publicar en Google Play: después ya no se puede.

## D-021 · Textos en `strings.xml` desde el inicio (30/11/2026)

Ningún texto va escrito dentro del código. El español es el idioma base; para
ofrecer la app en inglés se agrega `res/values-en/strings.xml` con las mismas
claves, sin tocar las pantallas.

## D-022 · Zona horaria de Cancún por defecto (01/12/2026)

La iglesia está en Cancún (UTC−5, sin horario de verano). El servidor tenía
la de Ciudad de México (UTC−6) y los cultos de prueba salían una hora
adelantados en los teléfonos de Cancún. Ahora `TIME_ZONE`, `.env.example` y
la zona por defecto de cada iglesia son `America/Cancun`.

La app muestra las horas en la zona del teléfono. Quien viaje verá el culto
en la hora de donde esté. Si un día se quiere mostrar siempre la hora de la
iglesia, el campo `Iglesia.zona_horaria` ya existe, pero hoy no se usa.

---

## Pendientes

- ¿Hay hermanos con iPhone? (D-003)
- Aviso de privacidad (D-012)
- Dónde alojar el servidor
- Probar el envío con Firebase (D-014)
- Fase 2: ¿una hermana como segunda moderadora de peticiones? ¿Los oyentes
  podrán enviar peticiones?
- Probar la app en un emulador o teléfono; ya compila (D-019)
- Elegir el dominio y el identificador definitivo de la app (D-020)
