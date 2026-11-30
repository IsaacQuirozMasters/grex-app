package app.grex.core.api

import app.grex.core.modelo.AgendaPublica
import app.grex.core.modelo.Anuncio
import app.grex.core.modelo.Aviso
import app.grex.core.modelo.AvisoNuevo
import app.grex.core.modelo.CambioComentario
import app.grex.core.modelo.CambioHecho
import app.grex.core.modelo.Cumpleanos
import app.grex.core.modelo.Evento
import app.grex.core.modelo.MinisterioBreve
import app.grex.core.modelo.Pagina
import app.grex.core.modelo.Puesto
import app.grex.core.modelo.RespuestaDetalle
import app.grex.core.modelo.RespuestaSesion
import app.grex.core.modelo.SolicitudRegistro
import app.grex.core.modelo.SolicitudSesion
import app.grex.core.modelo.Turno
import app.grex.core.modelo.Yo
import io.ktor.client.HttpClient
import io.ktor.client.call.body
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.plugins.ResponseException
import io.ktor.client.plugins.contentnegotiation.ContentNegotiation
import io.ktor.client.request.get
import io.ktor.client.request.header
import io.ktor.client.request.parameter
import io.ktor.client.request.post
import io.ktor.client.request.setBody
import io.ktor.http.ContentType
import io.ktor.http.HttpHeaders
import io.ktor.http.contentType
import io.ktor.http.encodeURLPathPart
import io.ktor.serialization.kotlinx.json.json
import kotlinx.serialization.json.Json
import kotlin.coroutines.cancellation.CancellationException

/** Configuración de JSON compartida: ignora campos nuevos para no romper la app. */
val jsonGrex = Json {
    ignoreUnknownKeys = true
}

/**
 * Cliente de la API del servidor de Grex. Cada función es una ruta de la API
 * (la lista completa está en servidor/README.md).
 *
 * @param baseUrl dirección del servidor, por ejemplo "http://10.0.2.2:8000/".
 * @param motor motor HTTP: en Android, OkHttp; en las pruebas, uno simulado.
 * @param token devuelve el token guardado, o null si no hay sesión.
 * @param alVencerSesion se llama cuando el servidor rechaza el token (401),
 *   por ejemplo si el pastor dio de baja la cuenta. La app borra la sesión.
 */
class GrexApi(
    baseUrl: String,
    motor: HttpClientEngine,
    private val token: suspend () -> String?,
    private val alVencerSesion: suspend () -> Unit = {},
) {
    private val base = baseUrl.trimEnd('/') + "/"

    private val cliente = HttpClient(motor) {
        // Las respuestas 4xx y 5xx se convierten en excepciones, que `llamar` traduce.
        expectSuccess = true
        install(ContentNegotiation) { json(jsonGrex) }
    }

    // --- Sesión -------------------------------------------------------------

    suspend fun iniciarSesion(telefono: String, contrasena: String): RespuestaSesion =
        enviar("api/auth/token/", SolicitudSesion(telefono, contrasena), conToken = false)

    suspend fun registrarse(solicitud: SolicitudRegistro): RespuestaDetalle =
        enviar("api/registro/", solicitud, conToken = false)

    suspend fun yo(): Yo = obtener("api/yo/")

    // --- Calendario ---------------------------------------------------------

    /** Fechas en formato AAAA-MM-DD. */
    suspend fun eventos(desde: String, hasta: String): List<Evento> =
        obtener("api/eventos/", mapOf("desde" to desde, "hasta" to hasta))

    suspend fun evento(id: Long): Evento = obtener("api/eventos/$id/")

    suspend fun confirmarPuesto(id: Long): Puesto = enviarSinCuerpo("api/puestos/$id/confirmar/")

    suspend fun pedirCambio(id: Long): Puesto = enviarSinCuerpo("api/puestos/$id/pedir-cambio/")

    suspend fun avisarInasistencia(aviso: AvisoNuevo): Aviso = enviar("api/avisos/", aviso)

    suspend fun cumpleanos(desde: String, hasta: String): List<Cumpleanos> =
        obtener("api/cumpleanos/", mapOf("desde" to desde, "hasta" to hasta))

    // --- Limpieza y talentos -------------------------------------------------

    suspend fun turnos(desde: String, hasta: String, soloMios: Boolean = false): List<Turno> =
        obtener(
            "api/tareas/",
            buildMap {
                put("desde", desde)
                put("hasta", hasta)
                if (soloMios) put("mios", "1")
            },
        )

    suspend fun marcarHecho(id: Long, hecho: Boolean): Turno = enviar("api/tareas/$id/hecho/", CambioHecho(hecho))

    suspend fun escribirComentario(id: Long, comentario: String): Turno =
        enviar("api/tareas/$id/comentario/", CambioComentario(comentario))

    // --- Ministerios -----------------------------------------------------------

    /** Los ministerios de la iglesia, para mostrar sus nombres (por ejemplo, en los anuncios). */
    suspend fun ministerios(): List<MinisterioBreve> = obtener("api/ministerios/")

    // --- Anuncios -------------------------------------------------------------

    /** Primera página de anuncios vigentes (50 por página; de sobra por ahora). */
    suspend fun anuncios(): List<Anuncio> = obtener<Pagina<Anuncio>>("api/anuncios/").results

    // --- Oyentes ----------------------------------------------------------------

    /** No usa sesión: cualquiera con el código de la iglesia puede verla. */
    suspend fun agendaPublica(codigo: String): AgendaPublica =
        obtener("api/publico/${codigo.trim().uppercase().encodeURLPathPart()}/agenda/", conToken = false)

    fun cerrar() = cliente.close()

    // --- Detalles internos ----------------------------------------------------

    private suspend inline fun <reified T> obtener(
        ruta: String,
        parametros: Map<String, String> = emptyMap(),
        conToken: Boolean = true,
    ): T = llamar(conToken) {
        val clave = if (conToken) token() else null
        cliente.get(base + ruta) {
            clave?.let { header(HttpHeaders.Authorization, "Token $it") }
            parametros.forEach { (nombre, valor) -> parameter(nombre, valor) }
        }.body()
    }

    private suspend inline fun <reified C, reified T> enviar(ruta: String, cuerpo: C, conToken: Boolean = true): T =
        llamar(conToken) {
            // No mandamos el token al iniciar sesión: si hubiera uno viejo, el
            // servidor rechazaría la petición antes de revisar la contraseña.
            val clave = if (conToken) token() else null
            cliente.post(base + ruta) {
                clave?.let { header(HttpHeaders.Authorization, "Token $it") }
                contentType(ContentType.Application.Json)
                setBody(cuerpo)
            }.body()
        }

    private suspend inline fun <reified T> enviarSinCuerpo(ruta: String): T = llamar(conToken = true) {
        val clave = token()
        cliente.post(base + ruta) {
            clave?.let { header(HttpHeaders.Authorization, "Token $it") }
        }.body()
    }

    /**
     * Traduce cualquier falla a un [ErrorApi] con un mensaje que se puede mostrar.
     * Si la petición llevaba sesión y el servidor la rechazó, avisa con [alVencerSesion].
     */
    private suspend inline fun <T> llamar(conToken: Boolean, bloque: () -> T): T = try {
        bloque()
    } catch (error: CancellationException) {
        throw error
    } catch (error: ResponseException) {
        val traducido = ErrorApi.desde(error)
        if (conToken && traducido is ErrorApi.SesionVencida) alVencerSesion()
        throw traducido
    } catch (error: ErrorApi) {
        throw error
    } catch (error: Exception) {
        throw ErrorApi.SinConexion(error)
    }
}
