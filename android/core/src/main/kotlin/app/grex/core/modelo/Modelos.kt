package app.grex.core.modelo

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

// Estos modelos copian lo que responde el servidor (ver servidor/*/serializers.py).
// Las fechas llegan como texto ISO 8601 y la app las convierte al mostrarlas.
// Los campos con valor por defecto son los que el servidor puede omitir.

@Serializable
data class Persona(val id: Long, val nombre: String)

@Serializable
data class IglesiaBreve(val id: Long, val nombre: String)

@Serializable
data class MinisterioBreve(val id: Long, val nombre: String)

@Serializable
data class MinisterioMio(val id: Long, val nombre: String, val tipo: String, val rol: String) {
    val soyLider: Boolean get() = rol == "lider"
}

/** La persona que inició sesión. */
@Serializable
data class Yo(
    val id: Long,
    val nombre: String,
    val telefono: String,
    val rol: String,
    @SerialName("es_pastoral") val esPastoral: Boolean = false,
    val iglesia: IglesiaBreve? = null,
    val ministerios: List<MinisterioMio> = emptyList(),
    val aprobado: Boolean = true,
)

object EstadoPuesto {
    const val PENDIENTE = "pendiente"
    const val CONFIRMADO = "confirmado"
    const val CAMBIO = "cambio"
    const val NO_ASISTIRA = "no_asistira"
}

@Serializable
data class Puesto(
    val id: Long,
    val nombre: String,
    val orden: Int = 0,
    val asignado: Persona? = null,
    val estado: String = EstadoPuesto.PENDIENTE,
    @SerialName("es_mio") val esMio: Boolean = false,
)

/** En un ayuno los miembros solo reciben cuántos turnos están cubiertos. */
@Serializable
data class Ayuno(
    val cubiertos: Int,
    val total: Int,
    /** Solo llega a los pastores y al líder del ministerio que organiza. */
    val turnos: List<TurnoAyuno>? = null,
    @SerialName("mis_turnos") val misTurnos: List<TurnoAyunoMio> = emptyList(),
)

@Serializable
data class TurnoAyuno(val id: Long, val inicio: String, val fin: String, val persona: Persona? = null)

@Serializable
data class TurnoAyunoMio(val id: Long, val inicio: String, val fin: String)

object TipoEvento {
    const val CULTO = "culto"
    const val ORACION = "oracion"
    const val VIGILIA = "vigilia"
    const val AYUNO = "ayuno"
    const val CAMPANA = "campana"
    const val ESPECIAL = "especial"
}

@Serializable
data class Evento(
    val id: Long,
    val tipo: String,
    val titulo: String,
    val descripcion: String = "",
    val inicio: String,
    val fin: String? = null,
    val ministerio: MinisterioBreve? = null,
    val puestos: List<Puesto> = emptyList(),
    val ayuno: Ayuno? = null,
) {
    val miPuesto: Puesto? get() = puestos.firstOrNull { it.esMio }
}

object TipoTurno {
    const val LIMPIEZA = "limpieza"
    const val TALENTO = "talento"
}

/** Un turno de limpieza o de talento. */
@Serializable
data class Turno(
    val id: Long,
    val tipo: String,
    val ministerio: Long,
    /** AAAA-MM-DD, sin hora: se hace cuando se pueda ese día. */
    val fecha: String,
    val asignado: Persona? = null,
    val comentario: String = "",
    /** null cuando no te corresponde saberlo (no es tuyo ni lo lideras). */
    val hecho: Boolean? = null,
    @SerialName("hecho_en") val hechoEn: String? = null,
    @SerialName("es_mio") val esMio: Boolean = false,
)

@Serializable
data class Anuncio(
    val id: Long,
    val titulo: String,
    val cuerpo: String = "",
    @SerialName("fecha_evento") val fechaEvento: String? = null,
    @SerialName("para_toda_la_iglesia") val paraTodaLaIglesia: Boolean = true,
    val ministerios: List<Long> = emptyList(),
    val vence: String,
    val flyer: String? = null,
    @SerialName("publicado_por") val publicadoPor: Persona? = null,
)

@Serializable
data class Cumpleanos(
    val persona: Persona,
    val fecha: String,
    @SerialName("anio_nacimiento") val anioNacimiento: Int? = null,
)

/** Lo que ve un oyente: sin puestos ni nombres. */
@Serializable
data class AgendaPublica(
    val iglesia: String,
    val eventos: List<EventoPublico> = emptyList(),
    val anuncios: List<AnuncioPublico> = emptyList(),
)

@Serializable
data class EventoPublico(val id: Long, val tipo: String, val titulo: String, val inicio: String, val fin: String? = null)

@Serializable
data class AnuncioPublico(
    val id: Long,
    val titulo: String,
    val cuerpo: String = "",
    @SerialName("fecha_evento") val fechaEvento: String? = null,
    val vence: String,
    val flyer: String? = null,
)

/** Respuestas paginadas de Django REST Framework. */
@Serializable
data class Pagina<T>(
    val count: Int = 0,
    val next: String? = null,
    val previous: String? = null,
    val results: List<T> = emptyList(),
)

@Serializable
data class Aviso(
    val id: Long,
    val evento: Long,
    val puesto: Long? = null,
    val motivo: String = "",
    val comentario: String = "",
    @SerialName("pedir_cubrir") val pedirCubrir: Boolean = false,
    val creado: String = "",
)

object MotivoAviso {
    const val TRABAJO = "trabajo"
    const val SALUD = "salud"
    const val VIAJE = "viaje"
    const val NO_DECIR = "no_decir"
}

// --- Lo que la app envía ---------------------------------------------------

@Serializable
data class SolicitudSesion(val telefono: String, val password: String)

@Serializable
data class RespuestaSesion(val token: String, val aprobado: Boolean)

@Serializable
data class SolicitudRegistro(
    @SerialName("codigo_iglesia") val codigoIglesia: String,
    val telefono: String,
    val nombre: String,
    val apellidos: String = "",
    val password: String,
    @SerialName("acepta_aviso_privacidad") val aceptaAvisoPrivacidad: Boolean,
)

@Serializable
data class RespuestaDetalle(val detalle: String = "")

@Serializable
data class AvisoNuevo(
    val evento: Long,
    val puesto: Long? = null,
    val motivo: String = "",
    val comentario: String = "",
    @SerialName("pedir_cubrir") val pedirCubrir: Boolean = false,
)

@Serializable
data class CambioHecho(val hecho: Boolean)

@Serializable
data class CambioComentario(val comentario: String)
