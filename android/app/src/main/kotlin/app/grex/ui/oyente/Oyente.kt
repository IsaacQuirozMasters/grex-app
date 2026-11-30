package app.grex.ui.oyente

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.ErrorApi
import app.grex.core.api.GrexApi
import app.grex.core.modelo.AgendaPublica
import app.grex.ui.comun.BarraSuperior
import app.grex.ui.comun.Cargando
import app.grex.ui.comun.ErrorConReintento
import app.grex.ui.comun.Estado
import app.grex.ui.comun.Etiqueta
import app.grex.ui.comun.Fechas
import app.grex.ui.comun.NotaPrivada
import app.grex.ui.comun.Tarjeta
import app.grex.ui.comun.intentar
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

@Composable
fun CodigoOyentePantalla(alVolver: () -> Unit, alVer: (String) -> Unit) {
    var codigo by rememberSaveable { mutableStateOf("") }
    Scaffold(topBar = { BarraSuperior(titulo = null, alVolver = alVolver) }) { relleno ->
        Column(
            modifier = Modifier.padding(relleno).fillMaxSize().imePadding().padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text(stringResource(R.string.oyente_codigo_titulo), style = MaterialTheme.typography.titleLarge)
            Text(stringResource(R.string.oyente_codigo_texto), style = MaterialTheme.typography.bodyLarge, color = ColoresGrex.Gris)
            OutlinedTextField(
                value = codigo,
                onValueChange = { codigo = it.uppercase() },
                label = { Text(stringResource(R.string.oyente_codigo_campo)) },
                singleLine = true,
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters, imeAction = ImeAction.Done),
                modifier = Modifier.fillMaxWidth(),
            )
            Button(
                onClick = { alVer(codigo.trim()) },
                enabled = codigo.isNotBlank(),
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().height(56.dp),
            ) {
                Text(stringResource(R.string.oyente_ver))
            }
        }
    }
}

class AgendaOyenteViewModel(private val api: GrexApi, private val codigo: String) : ViewModel() {

    private val _estado = MutableStateFlow<Estado<AgendaPublica>>(Estado.Cargando)
    val estado: StateFlow<Estado<AgendaPublica>> = _estado.asStateFlow()

    init {
        cargar()
    }

    fun cargar() {
        viewModelScope.launch {
            _estado.value = Estado.Cargando
            _estado.value = intentar { api.agendaPublica(codigo) }
        }
    }
}

/** Lo que ve un oyente: horarios y anuncios, nunca quién participa. */
@Composable
fun AgendaOyentePantalla(contenedor: Contenedor, codigo: String, alVolver: () -> Unit) {
    val vm = viewModelCon(clave = "oyente-$codigo") { AgendaOyenteViewModel(contenedor.api, codigo) }
    val estado by vm.estado.collectAsStateWithLifecycle()

    Scaffold(
        topBar = {
            BarraSuperior(titulo = null, alVolver = alVolver) {
                Etiqueta(stringResource(R.string.oyente_invitado))
                Spacer(Modifier.padding(end = 12.dp))
            }
        },
    ) { relleno ->
        when (val e = estado) {
            Estado.Cargando -> Cargando(Modifier.padding(relleno))
            is Estado.Fallo -> ErrorConReintento(
                mensaje = if (e.error is ErrorApi.NoEncontrado) stringResource(R.string.oyente_codigo_invalido) else e.mensaje,
                alReintentar = vm::cargar,
                modifier = Modifier.padding(relleno),
            )
            is Estado.Listo -> ContenidoAgenda(e.datos, Modifier.padding(relleno))
        }
    }
}

@Composable
private fun ContenidoAgenda(agenda: AgendaPublica, modifier: Modifier) {
    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 20.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Text(agenda.iglesia, style = MaterialTheme.typography.titleLarge)
            Spacer(Modifier.height(8.dp))
            Text(stringResource(R.string.oyente_proximos), style = MaterialTheme.typography.titleSmall)
        }
        if (agenda.eventos.isEmpty()) {
            item { Text(stringResource(R.string.oyente_sin_eventos), color = ColoresGrex.Gris) }
        }
        items(agenda.eventos, key = { "evento-${it.id}" }) { evento ->
            Tarjeta {
                Text(evento.titulo, style = MaterialTheme.typography.titleSmall)
                Text(
                    "${Fechas.nombreDia(Fechas.diaDe(evento.inicio))} · ${Fechas.horario(evento.inicio, evento.fin)}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = ColoresGrex.Gris,
                )
            }
        }
        if (agenda.anuncios.isNotEmpty()) {
            item { Text(stringResource(R.string.oyente_anuncios), style = MaterialTheme.typography.titleSmall) }
            items(agenda.anuncios, key = { "anuncio-${it.id}" }) { anuncio ->
                Tarjeta {
                    Text(anuncio.titulo, style = MaterialTheme.typography.titleSmall)
                    anuncio.fechaEvento?.let {
                        Text(
                            "${Fechas.nombreDia(Fechas.diaDe(it))} · ${Fechas.hora(it)}",
                            style = MaterialTheme.typography.bodyMedium,
                            color = ColoresGrex.Gris,
                        )
                    }
                    if (anuncio.cuerpo.isNotBlank()) Text(anuncio.cuerpo, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }
        item { NotaPrivada(stringResource(R.string.oyente_nota), Modifier.padding(vertical = 8.dp)) }
    }
}
