package app.grex.ui.tareas

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Checkbox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.core.modelo.TipoTurno
import app.grex.core.modelo.Turno
import app.grex.ui.comun.Cargando
import app.grex.ui.comun.ErrorConReintento
import app.grex.ui.comun.Estado
import app.grex.ui.comun.Fechas
import app.grex.ui.comun.NotaPrivada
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

data class DatosTareas(
    val hoy: LocalDate,
    /** Mis turnos de limpieza y de talento. */
    val mios: List<Turno>,
    /** Talentos que otros ya anotaron, para no repetir platillo. */
    val anotados: List<Turno>,
)

class MisTareasViewModel(private val api: GrexApi) : ViewModel() {

    private val _estado = MutableStateFlow<Estado<DatosTareas>>(Estado.Cargando)
    val estado: StateFlow<Estado<DatosTareas>> = _estado.asStateFlow()

    private val _aviso = MutableStateFlow<String?>(null)
    val aviso: StateFlow<String?> = _aviso.asStateFlow()

    fun cargar() {
        viewModelScope.launch {
            if (_estado.value !is Estado.Listo) _estado.value = Estado.Cargando
            _estado.value = intentar {
                val hoy = Fechas.hoy()
                // Se piden todos los turnos (no solo los míos) para ver qué talentos ya
                // anotaron los demás. El servidor no manda si los demás ya los hicieron.
                val turnos = api.turnos(Fechas.paraApi(hoy), Fechas.paraApi(hoy.plusWeeks(SEMANAS)))
                DatosTareas(
                    hoy = hoy,
                    mios = turnos.filter { it.esMio },
                    anotados = turnos.filter { !it.esMio && it.tipo == TipoTurno.TALENTO && it.comentario.isNotBlank() },
                )
            }
        }
    }

    fun marcarHecho(turno: Turno, hecho: Boolean) = actualizar { api.marcarHecho(turno.id, hecho) }

    fun guardarComentario(turno: Turno, texto: String) = actualizar { api.escribirComentario(turno.id, texto.trim()) }

    /** Manda el cambio y reemplaza el turno con lo que devolvió el servidor. */
    private fun actualizar(accion: suspend () -> Turno) {
        viewModelScope.launch {
            _aviso.value = null
            try {
                val nuevo = accion()
                val actual = _estado.value
                if (actual is Estado.Listo) {
                    val datos = actual.datos
                    _estado.value = Estado.Listo(datos.copy(mios = datos.mios.map { if (it.id == nuevo.id) nuevo else it }))
                }
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                _aviso.value = error.comoFallo().mensaje
            }
        }
    }

    companion object {
        /** Cuántas semanas hacia adelante se muestran. */
        const val SEMANAS = 6L

        /** Igual que en el servidor (comentario de un turno). */
        const val MAX_COMENTARIO = 200
    }
}

@Composable
fun MisTareasPantalla(contenedor: Contenedor, modifier: Modifier) {
    val vm = viewModelCon { MisTareasViewModel(contenedor.api) }
    val estado by vm.estado.collectAsStateWithLifecycle()
    val aviso by vm.aviso.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.cargar() }

    when (val e = estado) {
        Estado.Cargando -> Cargando(modifier)
        is Estado.Fallo -> ErrorConReintento(e.mensaje, { vm.cargar() }, modifier)
        is Estado.Listo -> ListaDeTareas(
            datos = e.datos,
            aviso = aviso,
            modifier = modifier,
            alMarcarHecho = { turno, hecho -> vm.marcarHecho(turno, hecho) },
            alGuardarComentario = { turno, texto -> vm.guardarComentario(turno, texto) },
        )
    }
}

@Composable
private fun ListaDeTareas(
    datos: DatosTareas,
    aviso: String?,
    modifier: Modifier,
    alMarcarHecho: (Turno, Boolean) -> Unit,
    alGuardarComentario: (Turno, String) -> Unit,
) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 20.dp, vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Text(stringResource(R.string.tareas_titulo), style = MaterialTheme.typography.titleLarge)
            Text(stringResource(R.string.tareas_subtitulo), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Gris)
        }
        if (aviso != null) {
            item { Text(aviso, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
        }
        // Los anotados se muestran junto a mi próximo talento, como en el mockup.
        val primerTalento = datos.mios.firstOrNull { it.tipo == TipoTurno.TALENTO }?.id
        if (datos.mios.isEmpty()) {
            item { Text(stringResource(R.string.tareas_vacio), color = ColoresGrex.Gris) }
        } else {
            items(datos.mios, key = { it.id }) { turno ->
                TarjetaDeTurno(
                    turno = turno,
                    hoy = datos.hoy,
                    anotados = if (turno.id == primerTalento) datos.anotados else emptyList(),
                    alMarcarHecho = alMarcarHecho,
                    alGuardarComentario = alGuardarComentario,
                )
            }
            item { NotaPrivada(stringResource(R.string.tareas_privado), Modifier.padding(top = 4.dp)) }
        }
    }
}

@Composable
private fun TarjetaDeTurno(
    turno: Turno,
    hoy: LocalDate,
    anotados: List<Turno>,
    alMarcarHecho: (Turno, Boolean) -> Unit,
    alGuardarComentario: (Turno, String) -> Unit,
) {
    val esTalento = turno.tipo == TipoTurno.TALENTO
    val fecha = Fechas.fecha(turno.fecha)
    val dia = if (fecha == hoy) stringResource(R.string.tareas_hoy, Fechas.nombreDia(fecha)) else Fechas.nombreDia(fecha)

    Tarjeta(
        fondo = if (fecha == hoy) ColoresGrex.AmbarClaro else Color.White,
        conBorde = fecha != hoy,
    ) {
        Sobretitulo(
            stringResource(if (esTalento) R.string.tareas_talento else R.string.tareas_limpieza, dia),
            color = if (fecha == hoy) ColoresGrex.Ambar else ColoresGrex.Gris,
        )
        Spacer(Modifier.height(4.dp))
        Text(
            stringResource(if (esTalento) R.string.tareas_titulo_talento else R.string.tareas_titulo_limpieza),
            style = MaterialTheme.typography.titleMedium,
        )
        if (fecha == hoy && !esTalento) {
            Text(stringResource(R.string.inicio_sin_hora), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Gris)
        }

        if (esTalento) {
            // Lo que se escribe se guarda solo al tocar «Guardar». Si el servidor
            // devuelve otro comentario, el campo vuelve a empezar con ese.
            var texto by rememberSaveable(turno.id, turno.comentario) { mutableStateOf(turno.comentario) }
            Spacer(Modifier.height(10.dp))
            OutlinedTextField(
                value = texto,
                onValueChange = { texto = it.take(MisTareasViewModel.MAX_COMENTARIO) },
                label = { Text(stringResource(R.string.tareas_que_cocinaras)) },
                placeholder = { Text(stringResource(R.string.tareas_ejemplo_platillo)) },
                singleLine = true,
                keyboardOptions = KeyboardOptions(
                    capitalization = KeyboardCapitalization.Sentences,
                    imeAction = ImeAction.Done,
                ),
                modifier = Modifier.fillMaxWidth(),
            )
            if (texto.trim() != turno.comentario) {
                TextButton(onClick = { alGuardarComentario(turno, texto) }) {
                    Text(stringResource(R.string.tareas_guardar))
                }
            }
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(top = 6.dp)
                .toggleable(value = turno.hecho == true, role = Role.Checkbox, onValueChange = { alMarcarHecho(turno, it) })
                .padding(vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = turno.hecho == true, onCheckedChange = null)
            Spacer(Modifier.width(8.dp))
            Text(
                stringResource(if (esTalento) R.string.tareas_ya_lo_entregue else R.string.tareas_ya_la_hice),
                style = MaterialTheme.typography.bodyLarge,
            )
        }

        if (anotados.isNotEmpty()) {
            Spacer(Modifier.height(8.dp))
            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(stringResource(R.string.tareas_ya_anotados), style = MaterialTheme.typography.labelMedium, color = ColoresGrex.Gris)
                anotados.forEach { otro ->
                    Text(
                        stringResource(
                            R.string.tareas_anotado,
                            Fechas.nombreDia(Fechas.fecha(otro.fecha)),
                            otro.asignado?.nombre.orEmpty(),
                            otro.comentario,
                        ),
                        style = MaterialTheme.typography.bodyMedium,
                        color = ColoresGrex.Gris,
                    )
                }
            }
        }
    }
}
