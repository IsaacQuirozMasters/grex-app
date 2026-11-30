package app.grex.ui.sesion

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.datos.Sesion
import app.grex.ui.comun.BarraSuperior
import app.grex.ui.comun.comoFallo
import app.grex.ui.comun.viewModelCon
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlin.coroutines.cancellation.CancellationException

class IniciarSesionViewModel(private val api: GrexApi, private val sesion: Sesion) : ViewModel() {

    data class Ui(
        val enviando: Boolean = false,
        val error: String? = null,
        /** Se llena al entrar: true si la cuenta ya está aprobada. */
        val entro: Boolean? = null,
    )

    private val _ui = MutableStateFlow(Ui())
    val ui: StateFlow<Ui> = _ui.asStateFlow()

    fun entrar(telefono: String, contrasena: String) {
        if (_ui.value.enviando) return
        viewModelScope.launch {
            _ui.value = Ui(enviando = true)
            _ui.value = try {
                val respuesta = api.iniciarSesion(telefono.filter { it.isDigit() }, contrasena)
                sesion.guardar(respuesta.token)
                Ui(entro = respuesta.aprobado)
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                Ui(error = error.comoFallo().mensaje)
            }
        }
    }
}

@Composable
fun IniciarSesionPantalla(contenedor: Contenedor, alVolver: () -> Unit, alEntrar: (aprobado: Boolean) -> Unit) {
    val vm = viewModelCon { IniciarSesionViewModel(contenedor.api, contenedor.sesion) }
    val ui by vm.ui.collectAsStateWithLifecycle()
    var telefono by rememberSaveable { mutableStateOf("") }
    var contrasena by rememberSaveable { mutableStateOf("") }

    LaunchedEffect(ui.entro) { ui.entro?.let(alEntrar) }

    Scaffold(topBar = { BarraSuperior(titulo = null, alVolver = alVolver) }) { relleno ->
        Column(
            modifier = Modifier
                .padding(relleno)
                .fillMaxSize()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp),
        ) {
            Text(stringResource(R.string.sesion_titulo), style = MaterialTheme.typography.titleLarge)
            Spacer(Modifier.height(24.dp))
            OutlinedTextField(
                value = telefono,
                onValueChange = { telefono = it },
                label = { Text(stringResource(R.string.sesion_telefono)) },
                supportingText = { Text(stringResource(R.string.sesion_telefono_ayuda)) },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone, imeAction = ImeAction.Next),
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(
                value = contrasena,
                onValueChange = { contrasena = it },
                label = { Text(stringResource(R.string.sesion_contrasena)) },
                singleLine = true,
                visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
                modifier = Modifier.fillMaxWidth(),
            )
            ui.error?.let {
                Spacer(Modifier.height(12.dp))
                Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium)
            }
            Spacer(Modifier.height(24.dp))
            Button(
                onClick = { vm.entrar(telefono, contrasena) },
                enabled = !ui.enviando && telefono.isNotBlank() && contrasena.isNotBlank(),
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().height(56.dp),
            ) {
                if (ui.enviando) {
                    CircularProgressIndicator(color = Color.White, strokeWidth = 2.dp, modifier = Modifier.size(22.dp))
                } else {
                    Text(stringResource(R.string.sesion_entrar))
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}
