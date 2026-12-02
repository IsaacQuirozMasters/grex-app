# Grex: app de Android

App de **Grex** para los miembros de la iglesia, hecha en **Kotlin** con
**Jetpack Compose**. Esta es la **Fase 1**: inicio, calendario, detalle del
culto, avisar que no asistirás, mis tareas (limpieza y talentos), anuncios y
la agenda para oyentes.

Las pantallas siguen el mockup que se presentó al pastor. Los permisos los
decide el servidor (ver [`docs/PERMISOS.md`](../docs/PERMISOS.md)): la app
solo muestra lo que el servidor le manda.

## Requisitos

- Android Studio Ladybug (2024.2) o más nuevo. Ya trae el JDK que se necesita.
- El servidor corriendo en tu computadora (ver [`servidor/README.md`](../servidor/README.md)).
- Un emulador o un teléfono con Android 8.0 o más nuevo.

## Abrir y correr

1. En Android Studio: **File → Open** y elige la carpeta `android/` (no la raíz
   del repositorio).
2. Espera a que termine **Gradle Sync**. La primera vez descarga las
   dependencias y tarda unos minutos. Si Android Studio ofrece actualizar el
   *Android Gradle Plugin*, por ahora di que no: primero que compile así.
3. Arranca el servidor con los datos de prueba:

   ```bash
   cd servidor
   python manage.py cargar_demo
   python manage.py runserver
   ```

4. Elige un emulador y presiona **Run ▶**.
5. Entra con Daniel: celular `5500000003`, contraseña `demo-iglesia-2026`.
   Para ver la agenda de oyentes, usa el código que muestra `cargar_demo`.

### En un teléfono de verdad

El emulador ve tu computadora en `10.0.2.2`; un teléfono no. Para probar en
un teléfono conectado a la misma red Wi-Fi:

1. Busca la IP de tu computadora (por ejemplo `192.168.1.50`).
2. En `app/build.gradle.kts`, en `debug`, cambia `API_URL` por
   `"http://192.168.1.50:8000/"`.
3. En `servidor/.env`, agrega esa IP a `ALLOWED_HOSTS`.
4. Arranca el servidor escuchando en la red: `python manage.py runserver 0.0.0.0:8000`.

### Domicilio del aviso de privacidad

La pantalla de registro muestra el domicilio del responsable (D-024). Como el
repositorio es público, no está en `strings.xml`: agrégalo a
`local.properties`:

```properties
aviso.domicilio=Calle, número, colonia, ciudad, estado
```

Sin esa línea, la versión de prueba muestra «[DOMICILIO]» y la versión final
(`release`) no compila.

La versión de prueba (`debug`) permite `http://`. La versión final (`release`)
solo acepta `https://` (ver `res/xml/network_security_config.xml`).

## Pruebas

El módulo `core` tiene pruebas del cliente de la API con respuestas reales
del servidor (`core/src/test/resources/respuestas/`). Se corren sin emulador:

```bash
./gradlew :core:test
```

En Windows: `gradlew.bat :core:test`. También puedes darle clic derecho a
`GrexApiTest` en Android Studio y elegir **Run**.

Si cambias un serializer del servidor, vuelve a capturar esas respuestas y
corre las pruebas.

## Cómo está organizado

```
android/
├── core/   Kotlin puro, sin Android: modelos, cliente de la API y errores.
│           Está separado para poder llevarlo a iPhone con Compose
│           Multiplatform si hace falta (D-003, D-019).
└── app/    La app de Android.
    └── src/main/kotlin/app/grex/
        ├── Contenedor.kt      Sesión y cliente de la API, armados a mano (D-019)
        ├── datos/Sesion.kt    Guarda el token en el teléfono (DataStore)
        └── ui/
            ├── comun/         Piezas compartidas: tarjetas, fechas, estados
            ├── navegacion/    Las rutas entre pantallas
            ├── bienvenida/, sesion/, oyente/
            ├── principal/     Las cuatro pestañas de abajo
            └── inicio/, calendario/, culto/, avisar/, tareas/, anuncios/
```

Cada pantalla tiene su `ViewModel` en el mismo archivo. El ViewModel habla
con la API y la pantalla solo dibuja lo que él le da. Las pantallas recargan
sus datos cada vez que aparecen.

Todos los textos están en `res/values/strings.xml`. Para la versión en inglés
se agrega `res/values-en/strings.xml` con las mismas claves (D-021).

## Si algo no compila

Esta primera versión se escribió sin poder compilarla en Android Studio. Si
Gradle Sync o el build marcan errores, copia el mensaje completo (la pestaña
**Build**) y pégalo en la conversación para corregirlo.

Problemas comunes:

- **«Unable to connect» o «Failed to connect to /10.0.2.2:8000»**: el servidor
  no está corriendo, o estás en un teléfono real (ver arriba).
- **«Bad Request (400)»**: falta la dirección en `ALLOWED_HOSTS` del servidor.
- **«SDK location not found»**: abre la carpeta `android/` desde Android
  Studio para que cree `local.properties` con la ruta de tu SDK.
- **«Unsupported class file major version»** al sincronizar: tu Android Studio
  usa un Java más nuevo que el que soporta Gradle 8.11. En **Settings → Build,
  Execution, Deployment → Build Tools → Gradle → Gradle JDK**, elige un JDK 17
  o 21 (Android Studio puede descargarlo ahí mismo).
