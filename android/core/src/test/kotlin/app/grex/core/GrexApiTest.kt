package app.grex.core

import app.grex.core.api.ErrorApi
import app.grex.core.api.GrexApi
import app.grex.core.modelo.AvisoNuevo
import app.grex.core.modelo.EstadoPuesto
import app.grex.core.modelo.TipoEvento
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.MockRequestHandleScope
import io.ktor.client.engine.mock.respond
import io.ktor.client.engine.mock.toByteArray
import io.ktor.client.request.HttpRequestData
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

/**
 * Las respuestas de `src/test/resources/respuestas/` se sacaron del servidor
 * real con la iglesia de prueba (`python manage.py cargar_demo`). Si cambias
 * un serializer en Django, vuelve a capturarlas y corre estas pruebas.
 */
class GrexApiTest {

    private fun leer(nombre: String): String =
        requireNotNull(javaClass.getResource("/respuestas/$nombre.json")) { "Falta $nombre.json" }.readText()

    private fun MockRequestHandleScope.json(nombre: String, estado: HttpStatusCode = HttpStatusCode.OK) =
        respond(leer(nombre), estado, headersOf(HttpHeaders.ContentType, "application/json"))

    private fun api(
        token: String? = "abc123",
        alVencerSesion: suspend () -> Unit = {},
        responder: MockRequestHandleScope.(HttpRequestData) -> io.ktor.client.request.HttpResponseData,
    ): Pair<GrexApi, MockEngine> {
        val motor = MockEngine { solicitud -> responder(solicitud) }
        val api = GrexApi("http://servidor.local/", motor, token = { token }, alVencerSesion = alVencerSesion)
        return api to motor
    }

    @Test
    fun leeMisDatos() = runTest {
        val (api, motor) = api { json("yo") }
        val yo = api.yo()
        assertEquals("Daniel", yo.nombre)
        assertEquals("Iglesia de prueba", yo.iglesia?.nombre)
        assertTrue(yo.aprobado)
        assertEquals("Token abc123", motor.requestHistory.single().headers[HttpHeaders.Authorization])
    }

    @Test
    fun leeLaSemanaConPuestosYAyuno() = runTest {
        val (api, motor) = api { json("eventos") }
        val eventos = api.eventos("2026-11-30", "2026-12-06")

        val url = motor.requestHistory.single().url
        assertEquals("/api/eventos/", url.encodedPath)
        assertEquals("2026-11-30", url.parameters["desde"])
        assertEquals("2026-12-06", url.parameters["hasta"])

        val culto = eventos.single { it.tipo == TipoEvento.CULTO }
        assertEquals("Lectura", culto.miPuesto?.nombre)
        assertEquals(EstadoPuesto.PENDIENTE, culto.miPuesto?.estado)

        // Un miembro solo recibe cuántos turnos de ayuno hay, nunca los nombres.
        val ayuno = eventos.single { it.tipo == TipoEvento.AYUNO }.ayuno!!
        assertEquals(6, ayuno.cubiertos)
        assertEquals(8, ayuno.total)
        assertNull(ayuno.turnos)
    }

    @Test
    fun elHechoSoloLlegaEnMisTurnos() = runTest {
        val (api, _) = api { json("tareas") }
        val turnos = api.turnos("2026-11-30", "2026-12-27")
        val mios = turnos.filter { it.esMio }
        val ajenos = turnos.filterNot { it.esMio }
        assertTrue(mios.isNotEmpty())
        assertTrue(mios.all { it.hecho != null })
        assertTrue(ajenos.all { it.hecho == null })
    }

    @Test
    fun leeLosAnunciosPaginados() = runTest {
        val (api, _) = api { json("anuncios") }
        val anuncios = api.anuncios()
        assertEquals("Campaña evangelística", anuncios.single().titulo)
        assertTrue(anuncios.single().paraTodaLaIglesia)
    }

    @Test
    fun laAgendaPublicaNoUsaSesion() = runTest {
        val (api, motor) = api { json("agenda_publica") }
        val agenda = api.agendaPublica(" abc123 ")
        assertEquals("Iglesia de prueba", agenda.iglesia)
        assertEquals(3, agenda.eventos.size)
        val solicitud = motor.requestHistory.single()
        assertEquals("/api/publico/ABC123/agenda/", solicitud.url.encodedPath)
        assertNull(solicitud.headers[HttpHeaders.Authorization])
    }

    @Test
    fun alIniciarSesionNoSeMandaElTokenViejo() = runTest {
        val (api, motor) = api(token = "token-viejo") { json("token") }
        val respuesta = api.iniciarSesion("5500000003", "clave")
        assertTrue(respuesta.aprobado)
        val solicitud = motor.requestHistory.single()
        assertNull(solicitud.headers[HttpHeaders.Authorization])
        val cuerpo = String(solicitud.body.toByteArray())
        assertTrue(cuerpo.contains("\"telefono\":\"5500000003\""))
    }

    @Test
    fun confirmarDevuelveElPuestoActualizado() = runTest {
        val (api, motor) = api { json("puesto_confirmado") }
        val puesto = api.confirmarPuesto(3)
        assertEquals(EstadoPuesto.CONFIRMADO, puesto.estado)
        assertEquals("/api/puestos/3/confirmar/", motor.requestHistory.single().url.encodedPath)
    }

    @Test
    fun elAvisoSinPuestoNoMandaCamposVacios() = runTest {
        val (api, motor) = api {
            respond(
                """{"id": 1, "persona": {"id": 3, "nombre": "Daniel"}, "evento": 1, "puesto": null, "motivo": "", "comentario": "", "pedir_cubrir": false, "creado": "2026-11-30T10:00:00-06:00"}""",
                HttpStatusCode.Created,
                headersOf(HttpHeaders.ContentType, "application/json"),
            )
        }
        api.avisarInasistencia(AvisoNuevo(evento = 1))
        val cuerpo = String(motor.requestHistory.single().body.toByteArray())
        assertEquals("""{"evento":1}""", cuerpo)
    }

    @Test
    fun credencialesIncorrectasDanUnMensajeClaro() = runTest {
        val (api, _) = api { json("error_credenciales", HttpStatusCode.BadRequest) }
        try {
            api.iniciarSesion("5500000003", "mal")
            fail("Debió fallar")
        } catch (error: ErrorApi.Invalido) {
            assertTrue(error.message!!.contains("credenciales"))
        }
    }

    @Test
    fun cuentaSinAprobarDaProhibido() = runTest {
        val (api, _) = api { json("error_no_aprobado", HttpStatusCode.Forbidden) }
        try {
            api.eventos("2026-11-30", "2026-12-06")
            fail("Debió fallar")
        } catch (error: ErrorApi.Prohibido) {
            assertEquals("Tu cuenta todavía no ha sido aprobada por un pastor.", error.message)
        }
    }

    @Test
    fun sinInternetDaSinConexion() = runTest {
        val (api, _) = api { throw java.io.IOException("sin red") }
        try {
            api.yo()
            fail("Debió fallar")
        } catch (error: ErrorApi.SinConexion) {
            assertFalse(error.message.isNullOrBlank())
        }
    }

    @Test
    fun leeLosMinisterios() = runTest {
        val (api, motor) = api { json("ministerios") }
        val ministerios = api.ministerios()
        assertEquals("/api/ministerios/", motor.requestHistory.single().url.encodedPath)
        assertEquals("Damas", ministerios.single { it.id == 3L }.nombre)
    }

    @Test
    fun unTokenRechazadoCierraLaSesion() = runTest {
        var cerrada = false
        val (api, _) = api(alVencerSesion = { cerrada = true }) {
            respond("""{"detail":"Token inválido."}""", HttpStatusCode.Unauthorized, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        try {
            api.yo()
            fail("Debió fallar")
        } catch (error: ErrorApi.SesionVencida) {
            assertEquals("Token inválido.", error.message)
        }
        assertTrue(cerrada)
    }

    @Test
    fun sinSesionUnRechazoNoCierraNada() = runTest {
        var cerrada = false
        val (api, _) = api(token = null, alVencerSesion = { cerrada = true }) {
            respond("""{"detail":"No autorizado."}""", HttpStatusCode.Unauthorized, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        try {
            api.agendaPublica("abc123")
            fail("Debió fallar")
        } catch (error: ErrorApi.SesionVencida) {
            assertFalse(cerrada)
        }
    }
}
