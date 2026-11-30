package app.grex.ui.sesion

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.ui.comun.comoFallo
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlin.coroutines.cancellation.CancellationException

class EnRevisionViewModel(private val api: GrexApi) : ViewModel() {

    data class Ui(val revisando: Boolean = false, val aprobado: Boolean = false, val mensaje: String? = null)

    private val _ui = MutableStateFlow(Ui())
    val ui: StateFlow<Ui> = _ui.asStateFlow()

    fun revisar(textoAunNo: String) {
        viewModelScope.launch {
            _ui.value = Ui(revisando = true)
            _ui.value = try {
                val yo = api.yo()
                if (yo.aprobado) Ui(aprobado = true) else Ui(mensaje = textoAunNo)
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                Ui(mensaje = error.comoFallo().mensaje)
            }
        }
    }
}

@Composable
fun EnRevisionPantalla(contenedor: Contenedor, alAprobarse: () -> Unit, alSalir: () -> Unit) {
    val vm = viewModelCon { EnRevisionViewModel(contenedor.api) }
    val ui by vm.ui.collectAsStateWithLifecycle()
    val textoAunNo = stringResource(R.string.revision_aun_no)

    LaunchedEffect(ui.aprobado) { if (ui.aprobado) alAprobarse() }

    Scaffold { relleno ->
        Column(
            modifier = Modifier.padding(relleno).fillMaxSize().padding(24.dp),
            verticalArrangement = Arrangement.Center,
        ) {
            Text(stringResource(R.string.revision_titulo), style = MaterialTheme.typography.titleLarge)
            Spacer(Modifier.height(12.dp))
            Text(stringResource(R.string.revision_texto), style = MaterialTheme.typography.bodyLarge, color = ColoresGrex.Gris)
            ui.mensaje?.let {
                Spacer(Modifier.height(12.dp))
                Text(it, style = MaterialTheme.typography.bodyMedium)
            }
            Spacer(Modifier.height(24.dp))
            Button(
                onClick = { vm.revisar(textoAunNo) },
                enabled = !ui.revisando,
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().height(56.dp),
            ) {
                Text(stringResource(R.string.revision_revisar))
            }
            TextButton(onClick = alSalir, modifier = Modifier.fillMaxWidth()) {
                Text(stringResource(R.string.revision_salir), textAlign = TextAlign.Center)
            }
        }
    }
}
