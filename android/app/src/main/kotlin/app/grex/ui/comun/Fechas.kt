package app.grex.ui.comun

import java.time.DayOfWeek
import java.time.LocalDate
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.temporal.TemporalAdjusters
import java.util.Locale

private val espanol: Locale = Locale.forLanguageTag("es-MX")
private val formatoDiaSemana = DateTimeFormatter.ofPattern("EEEE d", espanol)
private val formatoDiaCompleto = DateTimeFormatter.ofPattern("EEEE d 'de' MMMM", espanol)
private val formatoDiaAbreviado = DateTimeFormatter.ofPattern("EEE", espanol)
private val formatoDiaYMes = DateTimeFormatter.ofPattern("d 'de' MMMM", espanol)
private val formatoDiaMesCorto = DateTimeFormatter.ofPattern("d MMM", espanol)
private val formatoHora = DateTimeFormatter.ofPattern("h:mm a", espanol)

/**
 * Fechas como las espera el servidor y como las lee la gente.
 * Las horas se muestran en la zona horaria del teléfono.
 */
object Fechas {
    fun hoy(): LocalDate = LocalDate.now()

    fun lunesDe(dia: LocalDate): LocalDate = dia.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))

    /** AAAA-MM-DD, el formato de los parámetros ?desde= y ?hasta=. */
    fun paraApi(dia: LocalDate): String = dia.toString()

    /** Día de un campo con fecha y hora, por ejemplo el inicio de un evento. */
    fun diaDe(fechaHora: String): LocalDate =
        OffsetDateTime.parse(fechaHora).atZoneSameInstant(ZoneId.systemDefault()).toLocalDate()

    /** Día de un campo que solo tiene fecha, por ejemplo un turno. */
    fun fecha(texto: String): LocalDate = LocalDate.parse(texto)

    /** «Domingo 6» */
    fun nombreDia(dia: LocalDate): String = formatoDiaSemana.format(dia).conMayuscula()

    /** «Domingo 6 de diciembre» */
    fun diaCompleto(dia: LocalDate): String = formatoDiaCompleto.format(dia).conMayuscula()

    /** «DOM» */
    fun diaAbreviado(dia: LocalDate): String = formatoDiaAbreviado.format(dia).trimEnd('.').uppercase(espanol)

    /** «6 de diciembre» */
    fun diaYMes(dia: LocalDate): String = formatoDiaYMes.format(dia)

    /** «30 nov» */
    fun diaMesCorto(dia: LocalDate): String = formatoDiaMesCorto.format(dia).replace(".", "")

    /** «9:00 a.m.» */
    fun hora(fechaHora: String): String =
        formatoHora.format(OffsetDateTime.parse(fechaHora).atZoneSameInstant(ZoneId.systemDefault()))

    /** Si un evento ya terminó (o ya empezó, cuando no tiene hora de fin). */
    fun yaTermino(inicio: String, fin: String?): Boolean =
        OffsetDateTime.parse(fin ?: inicio).isBefore(OffsetDateTime.now())

    /** «9:00 a.m. – 11:00 a.m.», o solo el inicio si no hay fin. */
    fun horario(inicio: String, fin: String?): String =
        if (fin == null) hora(inicio) else "${hora(inicio)} – ${hora(fin)}"

    private fun String.conMayuscula(): String = replaceFirstChar { it.titlecase(espanol) }
}
