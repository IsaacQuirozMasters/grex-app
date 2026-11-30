package app.grex.ui.avisar

import androidx.annotation.StringRes
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.core.modelo.AvisoNuevo
import app.grex.core.modelo.Evento
import app.grex.core.modelo.MotivoAviso
import app.grex.ui.comun.BarraSuperior
import app.grex.ui.comun.Estado
import app.grex.ui.comun.Fechas
import app.grex.ui.comun.NotaPrivada
import app.grex.ui.comun.comoFallo
import app.grex.ui.comun.intentar
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlin.coroutines.cancellation.CancellationException

/** Lo que la persona va llenando. El motivo vacío quiere decir «sin motivo». */
data class FormularioAviso(
    val motivo: String = "",
    val comentario: String = "",
    val pedirCubrir: Boolean = false,
    val enviando: Boolean = false,
    val error: String? = null,
    val enviado: Boolean = false,
)

class AvisarViewModel(
    private val api: GrexApi,
    private val eventoId: Long,
    private val puestoId: Long?,
) : ViewModel() {

    private val _ui = MutableStateFlow(FormularioAviso())
    val ui: StateFlow<FormularioAviso> = _ui.asStateFlow()

    /** El evento, solo para mostrar de qué se avisa. Si no carga, el aviso se puede mandar igual. */
    private val _evento = MutableStateFlow<Evento?>(null)
    val evento: StateFlow<Evento?> = _evento.asStateFlow()

    init {
        viewModelScope.launch {
            _evento.value = (intentar { api.evento(eventoId) } as? Estado.Listo)?.datos
        }
    }

    /** Tocar otra vez el motivo elegido lo quita: dar el motivo es opcional. */
    fun elegirMotivo(motivo: String) = _ui.update { it.copy(motivo = if (it.motivo == motivo) "" else motivo) }

    fun escribirComentario(texto: String) = _ui.update { it.copy(comentario = texto.take(MAX_COMENTARIO)) }

    fun cambiarCubrir(valor: Boolean) = _ui.update { it.copy(pedirCubrir = valor) }

    fun enviar() {
        val datos = _ui.value
        if (datos.enviando) return
        _ui.update { it.copy(enviando = true, error = null) }
        viewModelScope.launch {
            try {
                api.avisarInasistencia(
                    AvisoNuevo(
                        evento = eventoId,
                        puesto = puestoId,
                        motivo = datos.motivo,
                        comentario = datos.comentario.trim(),
                        pedirCubrir = puestoId != null && datos.pedirCubrir,
                    ),
                )
                _ui.update { it.copy(enviando = false, enviado = true) }
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                _ui.update { it.copy(enviando = false, error = error.comoFallo().mensaje) }
            }
        }
    }

    companion object {
        /** Igual que en el servidor (AvisoInasistencia.comentario). */
        const val MAX_COMENTARIO = 500
    }
}

private class Motivo(val valor: String, @StringRes val texto: Int)

private val motivos = listOf(
    Motivo(MotivoAviso.TRABAJO, R.string.motivo_trabajo),
    Motivo(MotivoAviso.SALUD, R.string.motivo_salud),
    Motivo(MotivoAviso.VIAJE, R.string.motivo_viaje),
    Motivo(MotivoAviso.NO_DECIR, R.string.motivo_no_decir),
)

/** «Avisar que no asistiré». El motivo y el comentario solo los ve el líder. */
@Composable
fun AvisarPantalla(contenedor: Contenedor, eventoId: Long, puestoId: Long?, alTerminar: () -> Unit) {
    val vm = viewModelCon(clave = "avisar-$eventoId-$puestoId") { AvisarViewModel(contenedor.api, eventoId, puestoId) }
    val ui by vm.ui.collectAsStateWithLifecycle()
    val evento by vm.evento.collectAsStateWithLifecycle()

    // Al enviarse, regresa al culto, que se recarga y ya muestra «No asistirá».
    LaunchedEffect(ui.enviado) {
        if (ui.enviado) alTerminar()
    }

    Scaffold(topBar = { BarraSuperior(titulo = null, alVolver = alTerminar) }) { relleno ->
        Column(
            modifier = Modifier
                .padding(relleno)
                .fillMaxSize()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(stringResource(R.string.avisar_titulo), style = MaterialTheme.typography.titleLarge)
            val elEvento = evento
            val nombrePuesto = elEvento?.miPuesto?.nombre
            if (elEvento != null) {
                val partes = listOfNotNull(Fechas.nombreDia(Fechas.diaDe(elEvento.inicio)), elEvento.titulo, nombrePuesto)
                Text(partes.joinToString(" · "), style = MaterialTheme.typography.bodyLarge, color = ColoresGrex.Gris)
            }
            NotaPrivada(stringResource(R.string.avisar_privado))

            Text(
                stringResource(R.string.avisar_motivo),
                style = MaterialTheme.typography.titleSmall,
                modifier = Modifier.padding(top = 8.dp),
            )
            Column(Modifier.selectableGroup()) {
                motivos.forEach { motivo ->
                    val elegido = ui.motivo == motivo.valor
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .selectable(selected = elegido, role = Role.RadioButton, onClick = { vm.elegirMotivo(motivo.valor) })
                            .padding(vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        RadioButton(selected = elegido, onClick = null)
                        Spacer(Modifier.width(12.dp))
                        Text(stringResource(motivo.texto), style = MaterialTheme.typography.bodyLarge)
                    }
                }
            }

            OutlinedTextField(
                value = ui.comentario,
                onValueChange = { vm.escribirComentario(it) },
                label = { Text(stringResource(R.string.avisar_comentario)) },
                supportingText = {
                    Text(stringResource(R.string.avisar_caracteres, ui.comentario.length, AvisarViewModel.MAX_COMENTARIO))
                },
                minLines = 3,
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Sentences),
                modifier = Modifier.fillMaxWidth(),
            )

            // Pedir que alguien cubra solo tiene sentido si la persona tiene un puesto.
            if (puestoId != null) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .toggleable(value = ui.pedirCubrir, role = Role.Checkbox, onValueChange = { vm.cambiarCubrir(it) })
                        .padding(vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Checkbox(checked = ui.pedirCubrir, onCheckedChange = null)
                    Spacer(Modifier.width(12.dp))
                    Text(
                        if (nombrePuesto != null) {
                            stringResource(R.string.avisar_cubrir_puesto, nombrePuesto.lowercase())
                        } else {
                            stringResource(R.string.avisar_cubrir)
                        },
                        style = MaterialTheme.typography.bodyLarge,
                    )
                }
            }

            val error = ui.error
            if (error != null) {
                Text(error, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium)
            }
            Button(
                onClick = { vm.enviar() },
                enabled = !ui.enviando,
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().padding(top = 4.dp).height(56.dp),
            ) {
                if (ui.enviando) {
                    CircularProgressIndicator(color = Color.White, strokeWidth = 2.dp, modifier = Modifier.size(22.dp))
                } else {
                    Text(stringResource(R.string.avisar_enviar))
                }
            }
            Spacer(Modifier.height(16.dp))
        }
    }
}
