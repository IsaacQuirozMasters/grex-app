package app.grex.ui.inicio

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.core.modelo.EstadoPuesto
import app.grex.core.modelo.Evento
import app.grex.core.modelo.Puesto
import app.grex.core.modelo.TipoEvento
import app.grex.core.modelo.TipoTurno
import app.grex.core.modelo.Turno
import app.grex.core.modelo.Yo
import app.grex.ui.comun.Cargando
import app.grex.ui.comun.ErrorConReintento
import app.grex.ui.comun.Estado
import app.grex.ui.comun.Etiqueta
import app.grex.ui.comun.EtiquetaDeEstado
import app.grex.ui.comun.Fechas
import app.grex.ui.comun.Sobretitulo
import app.grex.ui.comun.Tarjeta
import app.grex.ui.comun.comoFallo
import app.grex.ui.comun.intentar
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.time.LocalDate
import kotlin.coroutines.cancellation.CancellationException

/** Lo que muestra la pantalla de inicio: solo lo que le toca a la persona. */
data class DatosInicio(
    val yo: Yo,
    val hoy: LocalDate,
    /** Mis turnos de limpieza o de talento de hoy. */
    val turnosDeHoy: List<Turno> = emptyList(),
    /** El próximo culto donde tengo puesto; si no tengo ninguno, el próximo culto. */
    val proximoCulto: Evento? = null,
    /** Mi siguiente talento después de hoy (el de hoy ya sale en la tarjeta de «Hoy»). */
    val proximoTalento: Turno? = null,
)

class InicioViewModel(private val api: GrexApi) : ViewModel() {

    private val _estado = MutableStateFlow<Estado<DatosInicio>>(Estado.Cargando)
    val estado: StateFlow<Estado<DatosInicio>> = _estado.asStateFlow()

    /** Error de una acción (confirmar, marcar hecho) que no debe tapar la pantalla. */
    private val _aviso = MutableStateFlow<String?>(null)
    val aviso: StateFlow<String?> = _aviso.asStateFlow()

    /** La pantalla lo llama cada vez que aparece; si ya hay datos, se actualizan sin parpadear. */
    fun cargar() {
        viewModelScope.launch {
            if (_estado.value !is Estado.Listo) _estado.value = Estado.Cargando
            _estado.value = intentar { leer() }
        }
    }

    fun confirmar(puesto: Puesto) = accion { api.confirmarPuesto(puesto.id) }

    fun pedirCambio(puesto: Puesto) = accion { api.pedirCambio(puesto.id) }

    fun marcarHecho(turno: Turno, hecho: Boolean) = accion { api.marcarHecho(turno.id, hecho) }

    private suspend fun leer(): DatosInicio {
        val hoy = Fechas.hoy()
        val yo = api.yo()
        // Una cuenta sin aprobar no puede pedir lo demás: la pantalla la manda a «en revisión».
        if (!yo.aprobado) return DatosInicio(yo = yo, hoy = hoy)

        val eventos = api.eventos(Fechas.paraApi(hoy), Fechas.paraApi(hoy.plusDays(14)))
            .filterNot { Fechas.yaTermino(it.inicio, it.fin) }
        val misTurnos = api.turnos(Fechas.paraApi(hoy), Fechas.paraApi(hoy.plusDays(30)), soloMios = true)
        return DatosInicio(
            yo = yo,
            hoy = hoy,
            turnosDeHoy = misTurnos.filter { Fechas.fecha(it.fecha) == hoy },
            proximoCulto = eventos.firstOrNull { it.miPuesto != null }
                ?: eventos.firstOrNull { it.tipo == TipoEvento.CULTO },
            proximoTalento = misTurnos.firstOrNull { it.tipo == TipoTurno.TALENTO && Fechas.fecha(it.fecha).isAfter(hoy) },
        )
    }

    /** Hace el cambio en el servidor y vuelve a leer la pantalla. */
    private fun accion(bloque: suspend () -> Any) {
        viewModelScope.launch {
            _aviso.value = null
            try {
                bloque()
                cargar()
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                _aviso.value = error.comoFallo().mensaje
            }
        }
    }
}

@Composable
fun InicioPantalla(
    contenedor: Contenedor,
    modifier: Modifier,
    alAbrirCulto: (Long) -> Unit,
    alIrATareas: () -> Unit,
    alNoAprobado: () -> Unit,
    alCerrarSesion: () -> Unit,
) {
    val vm = viewModelCon { InicioViewModel(contenedor.api) }
    val estado by vm.estado.collectAsStateWithLifecycle()
    val aviso by vm.aviso.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.cargar() }

    when (val e = estado) {
        Estado.Cargando -> Cargando(modifier)
        is Estado.Fallo -> ErrorConReintento(e.mensaje, { vm.cargar() }, modifier, alCerrarSesion = alCerrarSesion)
        is Estado.Listo -> if (e.datos.yo.aprobado) {
            ContenidoInicio(
                datos = e.datos,
                aviso = aviso,
                modifier = modifier,
                alConfirmar = { vm.confirmar(it) },
                alPedirCambio = { vm.pedirCambio(it) },
                alMarcarHecho = { turno, hecho -> vm.marcarHecho(turno, hecho) },
                alAbrirCulto = alAbrirCulto,
                alIrATareas = alIrATareas,
                alCerrarSesion = alCerrarSesion,
            )
        } else {
            LaunchedEffect(Unit) { alNoAprobado() }
        }
    }
}

@Composable
private fun ContenidoInicio(
    datos: DatosInicio,
    aviso: String?,
    modifier: Modifier,
    alConfirmar: (Puesto) -> Unit,
    alPedirCambio: (Puesto) -> Unit,
    alMarcarHecho: (Turno, Boolean) -> Unit,
    alAbrirCulto: (Long) -> Unit,
    alIrATareas: () -> Unit,
    alCerrarSesion: () -> Unit,
) {
    val lunes = Fechas.lunesDe(datos.hoy)
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 20.dp, vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(stringResource(R.string.inicio_hola, datos.yo.nombre), style = MaterialTheme.typography.titleLarge)
                    Text(
                        stringResource(
                            R.string.inicio_semana,
                            Fechas.diaMesCorto(lunes),
                            Fechas.diaMesCorto(lunes.plusDays(6)),
                        ),
                        style = MaterialTheme.typography.bodyMedium,
                        color = ColoresGrex.Gris,
                    )
                }
                TextButton(onClick = alCerrarSesion) { Text(stringResource(R.string.inicio_cerrar_sesion)) }
            }
        }
        if (aviso != null) {
            item { Text(aviso, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
        }
        items(datos.turnosDeHoy, key = { "hoy-${it.id}" }) { turno ->
            TarjetaDeHoy(turno, datos.hoy, alMarcarHecho)
        }
        val culto = datos.proximoCulto
        if (culto != null) {
            item(key = "culto-${culto.id}") { TarjetaDeCulto(culto, alConfirmar, alPedirCambio, alAbrirCulto) }
        }
        val talento = datos.proximoTalento
        if (talento != null) {
            item(key = "talento-${talento.id}") { TarjetaDeTalento(talento, alIrATareas) }
        }
        if (datos.turnosDeHoy.isEmpty() && culto?.miPuesto == null && talento == null) {
            item { Text(stringResource(R.string.inicio_nada), color = ColoresGrex.Gris) }
        }
    }
}

/** «Hoy te toca…»: la tarjeta ámbar de arriba, con el botón para marcarlo como hecho. */
@Composable
private fun TarjetaDeHoy(turno: Turno, hoy: LocalDate, alMarcarHecho: (Turno, Boolean) -> Unit) {
    val esTalento = turno.tipo == TipoTurno.TALENTO
    Tarjeta(fondo = ColoresGrex.AmbarClaro, conBorde = false) {
        Sobretitulo(stringResource(R.string.inicio_hoy, Fechas.nombreDia(hoy)), color = ColoresGrex.Ambar)
        Spacer(Modifier.height(6.dp))
        Text(
            stringResource(if (esTalento) R.string.inicio_te_toca_talento else R.string.inicio_te_toca_limpieza),
            style = MaterialTheme.typography.titleMedium,
        )
        if (esTalento && turno.comentario.isNotBlank()) {
            Text(stringResource(R.string.inicio_vas_a_cocinar, turno.comentario), style = MaterialTheme.typography.bodyMedium)
        } else {
            Text(stringResource(R.string.inicio_sin_hora), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Gris)
        }
        Spacer(Modifier.height(12.dp))
        if (turno.hecho == true) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Etiqueta(stringResource(R.string.inicio_hecha))
                TextButton(onClick = { alMarcarHecho(turno, false) }) { Text(stringResource(R.string.inicio_deshacer)) }
            }
        } else {
            Button(
                onClick = { alMarcarHecho(turno, true) },
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth().height(48.dp),
            ) {
                Text(stringResource(if (esTalento) R.string.tareas_ya_lo_entregue else R.string.inicio_ya_la_hice))
            }
        }
    }
}

/** El próximo culto, con mi puesto y los botones para confirmar o pedir cambio. */
@Composable
private fun TarjetaDeCulto(
    culto: Evento,
    alConfirmar: (Puesto) -> Unit,
    alPedirCambio: (Puesto) -> Unit,
    alAbrirCulto: (Long) -> Unit,
) {
    Tarjeta {
        Sobretitulo(stringResource(R.string.inicio_proximo_culto, Fechas.nombreDia(Fechas.diaDe(culto.inicio))))
        Spacer(Modifier.height(6.dp))
        Text(culto.titulo, style = MaterialTheme.typography.titleMedium)
        Text(Fechas.horario(culto.inicio, culto.fin), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Gris)
        val puesto = culto.miPuesto
        if (puesto != null) {
            Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    stringResource(R.string.inicio_tu_puesto, puesto.nombre),
                    style = MaterialTheme.typography.bodyLarge,
                    modifier = Modifier.weight(1f),
                )
                EtiquetaDeEstado(puesto.estado)
            }
            if (puesto.estado == EstadoPuesto.PENDIENTE) {
                Spacer(Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = { alConfirmar(puesto) },
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f).height(48.dp),
                    ) { Text(stringResource(R.string.inicio_confirmar)) }
                    OutlinedButton(
                        onClick = { alPedirCambio(puesto) },
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f).height(48.dp),
                    ) { Text(stringResource(R.string.inicio_pedir_cambio)) }
                }
            }
        }
        TextButton(onClick = { alAbrirCulto(culto.id) }) { Text(stringResource(R.string.inicio_ver_orden)) }
    }
}

/** Aviso de mi próximo talento; si aún no escribo el platillo, me lleva a «Mis tareas». */
@Composable
private fun TarjetaDeTalento(turno: Turno, alIrATareas: () -> Unit) {
    Tarjeta {
        Sobretitulo(stringResource(R.string.inicio_talento, Fechas.nombreDia(Fechas.fecha(turno.fecha))))
        Spacer(Modifier.height(6.dp))
        Text(stringResource(R.string.inicio_te_toca_talento), style = MaterialTheme.typography.titleSmall)
        if (turno.comentario.isNotBlank()) {
            Text(stringResource(R.string.inicio_vas_a_cocinar, turno.comentario), style = MaterialTheme.typography.bodyMedium)
        } else {
            TextButton(onClick = alIrATareas) { Text(stringResource(R.string.inicio_escribe_platillo)) }
        }
    }
}
