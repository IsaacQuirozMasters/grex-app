package app.grex.ui.calendario

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowLeft
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.core.modelo.Cumpleanos
import app.grex.core.modelo.Evento
import app.grex.core.modelo.TipoTurno
import app.grex.core.modelo.Turno
import app.grex.ui.comun.Cargando
import app.grex.ui.comun.ErrorConReintento
import app.grex.ui.comun.Estado
import app.grex.ui.comun.Fechas
import app.grex.ui.comun.Tarjeta
import app.grex.ui.comun.intentar
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.Job
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import java.time.LocalDate

/** Lo que puede aparecer en un día del calendario. */
sealed interface Elemento {
    data class DeEvento(val evento: Evento) : Elemento

    /** Solo mis turnos: el calendario dice «te toca a ti», no a quién le toca a cada quien. */
    data class DeTurno(val turno: Turno) : Elemento

    /** Solo de quienes decidieron mostrar su cumpleaños. */
    data class DeCumpleanos(val cumpleanos: Cumpleanos) : Elemento
}

data class Dia(val fecha: LocalDate, val elementos: List<Elemento>)

class CalendarioViewModel(private val api: GrexApi) : ViewModel() {

    private val _lunes = MutableStateFlow(Fechas.lunesDe(Fechas.hoy()))
    val lunes: StateFlow<LocalDate> = _lunes.asStateFlow()

    /** Los siete días de la semana, de lunes a domingo. */
    private val _estado = MutableStateFlow<Estado<List<Dia>>>(Estado.Cargando)
    val estado: StateFlow<Estado<List<Dia>>> = _estado.asStateFlow()

    // Si la persona cambia de semana rápido, se cancela la carga anterior
    // para que no llegue tarde y pinte la semana equivocada.
    private var carga: Job? = null

    fun cargar() {
        carga?.cancel()
        val semana = _lunes.value
        carga = viewModelScope.launch {
            if (_estado.value !is Estado.Listo) _estado.value = Estado.Cargando
            _estado.value = intentar { leerSemana(semana) }
        }
    }

    fun semanaAnterior() = cambiarSemana(-1)

    fun semanaSiguiente() = cambiarSemana(1)

    private fun cambiarSemana(cuantas: Long) {
        _lunes.value = _lunes.value.plusWeeks(cuantas)
        _estado.value = Estado.Cargando
        cargar()
    }

    /** Pide al mismo tiempo eventos, mis turnos y cumpleaños, y los acomoda por día. */
    private suspend fun leerSemana(lunes: LocalDate): List<Dia> = coroutineScope {
        val desde = Fechas.paraApi(lunes)
        val hasta = Fechas.paraApi(lunes.plusDays(6))
        val pedidoEventos = async { api.eventos(desde, hasta) }
        val pedidoTurnos = async { api.turnos(desde, hasta, soloMios = true) }
        val pedidoCumpleanos = async { api.cumpleanos(desde, hasta) }
        val eventos = pedidoEventos.await()
        val turnos = pedidoTurnos.await()
        val cumpleanos = pedidoCumpleanos.await()

        (0L..6L).map { lunes.plusDays(it) }.map { dia ->
            val elementos = buildList<Elemento> {
                eventos.filter { Fechas.diaDe(it.inicio) == dia }.forEach { add(Elemento.DeEvento(it)) }
                turnos.filter { Fechas.fecha(it.fecha) == dia }.forEach { add(Elemento.DeTurno(it)) }
                cumpleanos.filter { Fechas.fecha(it.fecha) == dia }.forEach { add(Elemento.DeCumpleanos(it)) }
            }
            Dia(dia, elementos)
        }
    }
}

@Composable
fun CalendarioPantalla(contenedor: Contenedor, modifier: Modifier, alAbrirCulto: (Long) -> Unit) {
    val vm = viewModelCon { CalendarioViewModel(contenedor.api) }
    val lunes by vm.lunes.collectAsStateWithLifecycle()
    val estado by vm.estado.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.cargar() }

    Column(modifier.fillMaxSize()) {
        Row(
            modifier = Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = { vm.semanaAnterior() }) {
                Icon(
                    Icons.AutoMirrored.Filled.KeyboardArrowLeft,
                    contentDescription = stringResource(R.string.calendario_anterior),
                )
            }
            Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                Text(stringResource(R.string.calendario_titulo), style = MaterialTheme.typography.titleLarge)
                Text(
                    stringResource(R.string.inicio_semana, Fechas.diaMesCorto(lunes), Fechas.diaMesCorto(lunes.plusDays(6))),
                    style = MaterialTheme.typography.bodyMedium,
                    color = ColoresGrex.Gris,
                )
            }
            IconButton(onClick = { vm.semanaSiguiente() }) {
                Icon(
                    Icons.AutoMirrored.Filled.KeyboardArrowRight,
                    contentDescription = stringResource(R.string.calendario_siguiente),
                )
            }
        }
        when (val e = estado) {
            Estado.Cargando -> Cargando()
            is Estado.Fallo -> ErrorConReintento(e.mensaje, { vm.cargar() })
            is Estado.Listo -> {
                TiraDeLaSemana(e.datos)
                ListaDeDias(e.datos, alAbrirCulto)
            }
        }
    }
}

/** La fila «L 30 · M 1 · …» de arriba. Un punto marca los días con algo. */
@Composable
private fun TiraDeLaSemana(dias: List<Dia>) {
    val hoy = Fechas.hoy()
    Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp)) {
        dias.forEach { dia ->
            val esHoy = dia.fecha == hoy
            Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    Fechas.diaAbreviado(dia.fecha).take(1),
                    style = MaterialTheme.typography.labelMedium,
                    color = ColoresGrex.Gris,
                )
                Box(
                    modifier = Modifier
                        .size(36.dp)
                        .background(if (esHoy) ColoresGrex.Azul else Color.Transparent, CircleShape),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(
                        dia.fecha.dayOfMonth.toString(),
                        style = MaterialTheme.typography.titleSmall,
                        color = if (esHoy) Color.White else ColoresGrex.Tinta,
                    )
                }
                Box(
                    Modifier
                        .padding(top = 2.dp)
                        .size(6.dp)
                        .background(if (dia.elementos.isEmpty()) Color.Transparent else ColoresGrex.Ambar, CircleShape),
                )
            }
        }
    }
    Spacer(Modifier.height(8.dp))
}

@Composable
private fun ListaDeDias(dias: List<Dia>, alAbrirCulto: (Long) -> Unit) {
    val conAlgo = dias.filter { it.elementos.isNotEmpty() }
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 8.dp, end = 20.dp, top = 8.dp, bottom = 16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        if (conAlgo.isEmpty()) {
            item {
                Text(
                    stringResource(R.string.calendario_vacio),
                    color = ColoresGrex.Gris,
                    modifier = Modifier.padding(start = 12.dp),
                )
            }
        }
        items(conAlgo, key = { it.fecha.toString() }) { dia -> DiaDelCalendario(dia, alAbrirCulto) }
    }
}

@Composable
private fun DiaDelCalendario(dia: Dia, alAbrirCulto: (Long) -> Unit) {
    val esHoy = dia.fecha == Fechas.hoy()
    Row {
        Column(Modifier.width(56.dp).padding(top = 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(
                Fechas.diaAbreviado(dia.fecha),
                style = MaterialTheme.typography.labelMedium,
                color = if (esHoy) ColoresGrex.Azul else ColoresGrex.Gris,
            )
            Text(
                dia.fecha.dayOfMonth.toString(),
                style = MaterialTheme.typography.titleLarge,
                color = if (esHoy) ColoresGrex.Azul else ColoresGrex.Tinta,
            )
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            dia.elementos.forEach { elemento ->
                when (elemento) {
                    is Elemento.DeEvento -> TarjetaDeEvento(elemento.evento, alAbrirCulto)
                    is Elemento.DeTurno -> TarjetaDeTurno(elemento.turno)
                    is Elemento.DeCumpleanos -> TarjetaDeCumpleanos(elemento.cumpleanos)
                }
            }
        }
    }
}

/** Un evento. Si tengo puesto, va en azul y lo dice. Al tocarlo se abre el detalle. */
@Composable
private fun TarjetaDeEvento(evento: Evento, alAbrirCulto: (Long) -> Unit) {
    val puesto = evento.miPuesto
    val horario = Fechas.horario(evento.inicio, evento.fin)
    Tarjeta(
        fondo = if (puesto != null) ColoresGrex.AzulClaro else Color.White,
        conBorde = puesto == null,
        alTocar = { alAbrirCulto(evento.id) },
    ) {
        Text(evento.titulo, style = MaterialTheme.typography.titleSmall)
        Text(
            if (puesto != null) stringResource(R.string.calendario_tu_puesto, horario, puesto.nombre) else horario,
            style = MaterialTheme.typography.bodyMedium,
            color = if (puesto != null) ColoresGrex.AzulOscuro else ColoresGrex.Gris,
        )
        val ayuno = evento.ayuno
        if (ayuno != null) {
            Text(
                stringResource(R.string.calendario_ayuno, ayuno.cubiertos, ayuno.total),
                style = MaterialTheme.typography.bodyMedium,
                color = ColoresGrex.Gris,
            )
        }
    }
}

@Composable
private fun TarjetaDeTurno(turno: Turno) {
    Tarjeta(fondo = ColoresGrex.AmbarClaro, conBorde = false) {
        Text(
            stringResource(if (turno.tipo == TipoTurno.LIMPIEZA) R.string.calendario_limpieza else R.string.calendario_talento),
            style = MaterialTheme.typography.titleSmall,
        )
        Text(stringResource(R.string.calendario_te_toca), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Ambar)
    }
}

@Composable
private fun TarjetaDeCumpleanos(cumpleanos: Cumpleanos) {
    Tarjeta {
        Text(stringResource(R.string.calendario_cumple, cumpleanos.persona.nombre), style = MaterialTheme.typography.titleSmall)
        Text(stringResource(R.string.calendario_todo_el_dia), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Gris)
    }
}
