package app.grex.ui.anuncios

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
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
import app.grex.core.modelo.Anuncio
import app.grex.ui.comun.Cargando
import app.grex.ui.comun.ErrorConReintento
import app.grex.ui.comun.Estado
import app.grex.ui.comun.Etiqueta
import app.grex.ui.comun.Fechas
import app.grex.ui.comun.Tarjeta
import app.grex.ui.comun.intentar
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/** Un anuncio con los nombres de sus ministerios ya resueltos («Damas», «Jóvenes»). */
data class AnuncioParaMostrar(val anuncio: Anuncio, val ministerios: List<String>)

class AnunciosViewModel(private val api: GrexApi) : ViewModel() {

    private val _estado = MutableStateFlow<Estado<List<AnuncioParaMostrar>>>(Estado.Cargando)
    val estado: StateFlow<Estado<List<AnuncioParaMostrar>>> = _estado.asStateFlow()

    /** Para el botón de actualizar: la lista sigue visible mientras se recarga. */
    private val _actualizando = MutableStateFlow(false)
    val actualizando: StateFlow<Boolean> = _actualizando.asStateFlow()

    fun cargar() {
        if (_actualizando.value) return
        viewModelScope.launch {
            _actualizando.value = true
            if (_estado.value !is Estado.Listo) _estado.value = Estado.Cargando
            _estado.value = intentar { leer() }
            _actualizando.value = false
        }
    }

    // El servidor ya filtra: cada quien recibe los anuncios para toda la iglesia
    // y los de sus ministerios. Aquí solo se cambian los números por nombres.
    private suspend fun leer(): List<AnuncioParaMostrar> = coroutineScope {
        val pedidoAnuncios = async { api.anuncios() }
        val pedidoMinisterios = async { api.ministerios() }
        val nombres = pedidoMinisterios.await().associate { it.id to it.nombre }
        pedidoAnuncios.await().map { anuncio ->
            AnuncioParaMostrar(anuncio, anuncio.ministerios.mapNotNull { nombres[it] })
        }
    }
}

@Composable
fun AnunciosPantalla(contenedor: Contenedor, modifier: Modifier) {
    val vm = viewModelCon { AnunciosViewModel(contenedor.api) }
    val estado by vm.estado.collectAsStateWithLifecycle()
    val actualizando by vm.actualizando.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.cargar() }

    Column(modifier.fillMaxSize()) {
        Row(
            modifier = Modifier.fillMaxWidth().padding(start = 20.dp, end = 8.dp, top = 16.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text(stringResource(R.string.anuncios_titulo), style = MaterialTheme.typography.titleLarge)
                Text(
                    stringResource(R.string.anuncios_subtitulo),
                    style = MaterialTheme.typography.bodyMedium,
                    color = ColoresGrex.Gris,
                )
            }
            IconButton(onClick = { vm.cargar() }, enabled = !actualizando) {
                if (actualizando) {
                    CircularProgressIndicator(strokeWidth = 2.dp, modifier = Modifier.size(20.dp))
                } else {
                    Icon(Icons.Filled.Refresh, contentDescription = stringResource(R.string.accion_actualizar))
                }
            }
        }
        when (val e = estado) {
            Estado.Cargando -> Cargando()
            is Estado.Fallo -> ErrorConReintento(e.mensaje, { vm.cargar() })
            is Estado.Listo -> ListaDeAnuncios(e.datos)
        }
    }
}

@Composable
private fun ListaDeAnuncios(anuncios: List<AnuncioParaMostrar>) {
    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(horizontal = 20.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        if (anuncios.isEmpty()) {
            item { Text(stringResource(R.string.anuncios_vacio), color = ColoresGrex.Gris) }
        }
        items(anuncios, key = { it.anuncio.id }) { TarjetaDeAnuncio(it) }
    }
}

@Composable
private fun TarjetaDeAnuncio(paraMostrar: AnuncioParaMostrar) {
    val anuncio = paraMostrar.anuncio
    Tarjeta {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (anuncio.paraTodaLaIglesia) {
                Etiqueta(stringResource(R.string.anuncios_toda))
            } else {
                // Si no conocemos los nombres (por ejemplo, un ministerio nuevo), se dice en general.
                val ministerios = if (paraMostrar.ministerios.isEmpty()) {
                    stringResource(R.string.anuncios_ministerios)
                } else {
                    paraMostrar.ministerios.joinToString(", ")
                }
                Etiqueta(ministerios, fondo = ColoresGrex.AmbarClaro, color = ColoresGrex.Ambar)
            }
            Spacer(Modifier.weight(1f))
            Text(
                stringResource(R.string.anuncios_vence, Fechas.diaMesCorto(Fechas.fecha(anuncio.vence))),
                style = MaterialTheme.typography.bodySmall,
                color = ColoresGrex.Gris,
            )
        }
        Spacer(Modifier.height(8.dp))
        Text(anuncio.titulo, style = MaterialTheme.typography.titleMedium)
        val cuando = anuncio.fechaEvento
        if (cuando != null) {
            Text(
                stringResource(R.string.anuncios_cuando, Fechas.diaCompleto(Fechas.diaDe(cuando)), Fechas.hora(cuando)),
                style = MaterialTheme.typography.bodyMedium,
                color = ColoresGrex.AzulOscuro,
            )
        }
        if (anuncio.cuerpo.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text(anuncio.cuerpo, style = MaterialTheme.typography.bodyMedium)
        }
        if (anuncio.flyer != null) {
            Spacer(Modifier.height(6.dp))
            Text(stringResource(R.string.anuncios_flyer), style = MaterialTheme.typography.bodySmall, color = ColoresGrex.Gris)
        }
    }
}
