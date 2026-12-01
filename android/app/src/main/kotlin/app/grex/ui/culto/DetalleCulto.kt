package app.grex.ui.culto

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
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
import app.grex.core.modelo.Ayuno
import app.grex.core.modelo.EstadoPuesto
import app.grex.core.modelo.Evento
import app.grex.core.modelo.Puesto
import app.grex.ui.comun.BarraSuperior
import app.grex.ui.comun.Cargando
import app.grex.ui.comun.ErrorConReintento
import app.grex.ui.comun.Estado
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
import kotlin.coroutines.cancellation.CancellationException

class DetalleCultoViewModel(private val api: GrexApi, private val eventoId: Long) : ViewModel() {

    private val _estado = MutableStateFlow<Estado<Evento>>(Estado.Cargando)
    val estado: StateFlow<Estado<Evento>> = _estado.asStateFlow()

    /** Error de confirmar o pedir cambio, sin tapar el orden del culto. */
    private val _aviso = MutableStateFlow<String?>(null)
    val aviso: StateFlow<String?> = _aviso.asStateFlow()

    /** Se llama cada vez que la pantalla aparece, por ejemplo al regresar de avisar. */
    fun cargar() {
        viewModelScope.launch {
            if (_estado.value !is Estado.Listo) _estado.value = Estado.Cargando
            _estado.value = intentar { api.evento(eventoId) }
        }
    }

    fun confirmar(puesto: Puesto) = cambiarPuesto { api.confirmarPuesto(puesto.id) }

    fun pedirCambio(puesto: Puesto) = cambiarPuesto { api.pedirCambio(puesto.id) }

    /** Manda el cambio y pone en la lista el puesto tal como lo devolvió el servidor. */
    private fun cambiarPuesto(accion: suspend () -> Puesto) {
        viewModelScope.launch {
            _aviso.value = null
            try {
                val nuevo = accion()
                val actual = _estado.value
                if (actual is Estado.Listo) {
                    val evento = actual.datos
                    _estado.value = Estado.Listo(
                        evento.copy(puestos = evento.puestos.map { if (it.id == nuevo.id) nuevo else it }),
                    )
                }
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                _aviso.value = error.comoFallo().mensaje
            }
        }
    }
}

/** El orden del culto con todos los puestos, y el mío arriba. */
@Composable
fun DetalleCultoPantalla(
    contenedor: Contenedor,
    eventoId: Long,
    alVolver: () -> Unit,
    alAvisar: (Long, Long?) -> Unit,
) {
    val vm = viewModelCon(clave = "culto-$eventoId") { DetalleCultoViewModel(contenedor.api, eventoId) }
    val estado by vm.estado.collectAsStateWithLifecycle()
    val aviso by vm.aviso.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.cargar() }

    Scaffold(topBar = { BarraSuperior(titulo = null, alVolver = alVolver) }) { relleno ->
        when (val e = estado) {
            Estado.Cargando -> Cargando(Modifier.padding(relleno))
            is Estado.Fallo -> ErrorConReintento(e.mensaje, { vm.cargar() }, Modifier.padding(relleno))
            is Estado.Listo -> ContenidoCulto(
                evento = e.datos,
                aviso = aviso,
                modifier = Modifier.padding(relleno),
                alConfirmar = { vm.confirmar(it) },
                alPedirCambio = { vm.pedirCambio(it) },
                alAvisar = { alAvisar(e.datos.id, e.datos.miPuesto?.id) },
            )
        }
    }
}

@Composable
private fun ContenidoCulto(
    evento: Evento,
    aviso: String?,
    modifier: Modifier,
    alConfirmar: (Puesto) -> Unit,
    alPedirCambio: (Puesto) -> Unit,
    alAvisar: () -> Unit,
) {
    val miPuesto = evento.miPuesto
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 20.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Text(evento.titulo, style = MaterialTheme.typography.titleLarge)
            Text(
                "${Fechas.diaCompleto(Fechas.diaDe(evento.inicio))} · ${Fechas.horario(evento.inicio, evento.fin)}",
                style = MaterialTheme.typography.bodyLarge,
                color = ColoresGrex.Gris,
            )
            if (evento.descripcion.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Text(evento.descripcion, style = MaterialTheme.typography.bodyMedium)
            }
        }
        if (aviso != null) {
            item { Text(aviso, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
        }
        if (miPuesto != null) {
            item(key = "mi-puesto") { TarjetaDeMiPuesto(miPuesto, alConfirmar, alPedirCambio) }
        }
        val ayuno = evento.ayuno
        if (ayuno != null) {
            item(key = "ayuno") { TarjetaDeAyuno(ayuno) }
        }
        if (evento.puestos.isNotEmpty()) {
            item {
                Text(
                    stringResource(R.string.culto_orden),
                    style = MaterialTheme.typography.titleSmall,
                    modifier = Modifier.padding(top = 8.dp),
                )
            }
            item(key = "orden") {
                Tarjeta {
                    evento.puestos.sortedBy { it.orden }.forEachIndexed { indice, puesto ->
                        if (indice > 0) HorizontalDivider(Modifier.padding(vertical = 10.dp), color = ColoresGrex.Borde)
                        FilaDePuesto(puesto)
                    }
                }
            }
        }
        item {
            OutlinedButton(
                onClick = alAvisar,
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp).height(52.dp),
            ) {
                Text(stringResource(R.string.culto_no_podre))
            }
        }
    }
}

@Composable
private fun TarjetaDeMiPuesto(puesto: Puesto, alConfirmar: (Puesto) -> Unit, alPedirCambio: (Puesto) -> Unit) {
    // Se puede confirmar mientras no esté confirmado (también si antes pidió cambio
    // o avisó que no vendría y al final sí puede). Pedir cambio, antes de pedirlo.
    val puedeConfirmar = puesto.estado != EstadoPuesto.CONFIRMADO
    val puedePedirCambio = puesto.estado == EstadoPuesto.PENDIENTE || puesto.estado == EstadoPuesto.CONFIRMADO
    Tarjeta(fondo = ColoresGrex.AzulClaro, conBorde = false) {
        Sobretitulo(stringResource(R.string.culto_tu_puesto), color = ColoresGrex.AzulOscuro)
        Spacer(Modifier.height(6.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(puesto.nombre, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            EtiquetaDeEstado(puesto.estado)
        }
        if (puedeConfirmar || puedePedirCambio) {
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                if (puedeConfirmar) {
                    Button(
                        onClick = { alConfirmar(puesto) },
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f).height(48.dp),
                    ) { Text(stringResource(R.string.inicio_confirmar)) }
                }
                if (puedePedirCambio) {
                    OutlinedButton(
                        onClick = { alPedirCambio(puesto) },
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.weight(1f).height(48.dp),
                    ) { Text(stringResource(R.string.inicio_pedir_cambio)) }
                }
            }
        }
    }
}

/**
 * Cuántos turnos del ayuno están cubiertos y cuáles son los míos.
 * Sin nombres de los demás: se ayuna en secreto (Mateo 6:16-18, D-008). El
 * servidor solo manda los nombres al líder que organiza y a los pastores.
 */
@Composable
private fun TarjetaDeAyuno(ayuno: Ayuno) {
    Tarjeta {
        Sobretitulo(stringResource(R.string.culto_ayuno))
        Spacer(Modifier.height(6.dp))
        Text(
            stringResource(R.string.calendario_ayuno, ayuno.cubiertos, ayuno.total),
            style = MaterialTheme.typography.bodyLarge,
        )
        ayuno.misTurnos.forEach { turno ->
            Spacer(Modifier.height(4.dp))
            Text(
                stringResource(R.string.culto_ayuno_tu_turno, Fechas.horario(turno.inicio, turno.fin)),
                style = MaterialTheme.typography.bodyMedium,
                color = ColoresGrex.AzulOscuro,
            )
        }
    }
}

/** Una fila del orden del culto: «Lectura · Tú · Pendiente». Lo confirmado no lleva etiqueta. */
@Composable
private fun FilaDePuesto(puesto: Puesto) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(puesto.nombre, style = MaterialTheme.typography.bodyLarge)
            Text(
                when {
                    puesto.esMio -> stringResource(R.string.culto_tu)
                    else -> puesto.asignado?.nombre ?: stringResource(R.string.culto_sin_asignar)
                },
                style = MaterialTheme.typography.bodyMedium,
                color = ColoresGrex.Gris,
            )
        }
        if (puesto.estado != EstadoPuesto.CONFIRMADO) EtiquetaDeEstado(puesto.estado)
    }
}
