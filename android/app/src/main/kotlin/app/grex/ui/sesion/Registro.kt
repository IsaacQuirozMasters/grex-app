package app.grex.ui.sesion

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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import app.grex.BuildConfig
import app.grex.Contenedor
import app.grex.R
import app.grex.core.api.GrexApi
import app.grex.core.modelo.SolicitudRegistro
import app.grex.ui.comun.BarraSuperior
import app.grex.ui.comun.comoFallo
import app.grex.ui.comun.viewModelCon
import app.grex.ui.tema.ColoresGrex
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlin.coroutines.cancellation.CancellationException

class RegistroViewModel(private val api: GrexApi) : ViewModel() {

    data class Ui(val enviando: Boolean = false, val error: String? = null, val respuesta: String? = null)

    private val _ui = MutableStateFlow(Ui())
    val ui: StateFlow<Ui> = _ui.asStateFlow()

    fun enviar(solicitud: SolicitudRegistro) {
        if (_ui.value.enviando) return
        viewModelScope.launch {
            _ui.value = Ui(enviando = true)
            _ui.value = try {
                Ui(respuesta = api.registrarse(solicitud).detalle)
            } catch (error: CancellationException) {
                throw error
            } catch (error: Exception) {
                Ui(error = error.comoFallo().mensaje)
            }
        }
    }
}

/** Lo que la persona va escribiendo en el formulario. */
private data class DatosRegistro(
    val codigo: String = "",
    val telefono: String = "",
    val nombre: String = "",
    val apellidos: String = "",
    val contrasena: String = "",
    val acepta: Boolean = false,
) {
    val completo: Boolean
        get() = acepta && codigo.isNotBlank() && telefono.isNotBlank() && nombre.isNotBlank() && contrasena.length >= 8

    fun comoSolicitud() = SolicitudRegistro(
        codigoIglesia = codigo.trim(),
        telefono = telefono.filter { it.isDigit() },
        nombre = nombre.trim(),
        apellidos = apellidos.trim(),
        password = contrasena,
        aceptaAvisoPrivacidad = acepta,
    )
}

/**
 * Pedir una cuenta. El servidor exige aceptar el aviso de privacidad y deja
 * la cuenta pendiente hasta que un pastor la apruebe (decisiones D-009 y D-012).
 */
@Composable
fun RegistroPantalla(contenedor: Contenedor, alVolver: () -> Unit) {
    val vm = viewModelCon { RegistroViewModel(contenedor.api) }
    val ui by vm.ui.collectAsStateWithLifecycle()

    var codigo by rememberSaveable { mutableStateOf("") }
    var telefono by rememberSaveable { mutableStateOf("") }
    var nombre by rememberSaveable { mutableStateOf("") }
    var apellidos by rememberSaveable { mutableStateOf("") }
    var contrasena by rememberSaveable { mutableStateOf("") }
    var acepta by rememberSaveable { mutableStateOf(false) }
    val datos = DatosRegistro(codigo, telefono, nombre, apellidos, contrasena, acepta)

    Scaffold(topBar = { BarraSuperior(titulo = null, alVolver = alVolver) }) { relleno ->
        Column(
            modifier = Modifier
                .padding(relleno)
                .fillMaxSize()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            val respuesta = ui.respuesta
            if (respuesta != null) {
                Text(stringResource(R.string.registro_listo), style = MaterialTheme.typography.titleLarge)
                Text(respuesta, style = MaterialTheme.typography.bodyLarge)
                Spacer(Modifier.height(16.dp))
                Button(onClick = alVolver, modifier = Modifier.fillMaxWidth().height(56.dp), shape = RoundedCornerShape(14.dp)) {
                    Text(stringResource(R.string.registro_volver))
                }
            } else {
                Text(stringResource(R.string.registro_titulo), style = MaterialTheme.typography.titleLarge)
                Text(stringResource(R.string.registro_texto), style = MaterialTheme.typography.bodyMedium, color = ColoresGrex.Gris)
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = codigo,
                    onValueChange = { codigo = it.uppercase() },
                    label = { Text(stringResource(R.string.registro_codigo)) },
                    supportingText = { Text(stringResource(R.string.registro_codigo_ayuda)) },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Characters, imeAction = ImeAction.Next),
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = telefono,
                    onValueChange = { telefono = it },
                    label = { Text(stringResource(R.string.sesion_telefono)) },
                    supportingText = { Text(stringResource(R.string.sesion_telefono_ayuda)) },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone, imeAction = ImeAction.Next),
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = nombre,
                    onValueChange = { nombre = it },
                    label = { Text(stringResource(R.string.registro_nombre)) },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words, imeAction = ImeAction.Next),
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = apellidos,
                    onValueChange = { apellidos = it },
                    label = { Text(stringResource(R.string.registro_apellidos)) },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words, imeAction = ImeAction.Next),
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = contrasena,
                    onValueChange = { contrasena = it },
                    label = { Text(stringResource(R.string.sesion_contrasena)) },
                    supportingText = { Text(stringResource(R.string.registro_contrasena_ayuda)) },
                    singleLine = true,
                    visualTransformation = PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
                    modifier = Modifier.fillMaxWidth(),
                )
                // Aviso simplificado y enlace al integral, antes de pedir el
                // consentimiento: sin conocer el aviso, la casilla no vale (D-024).
                val abrirEnlace = LocalUriHandler.current
                Text(
                    stringResource(R.string.registro_aviso_resumen, stringResource(R.string.aviso_domicilio)),
                    style = MaterialTheme.typography.bodySmall,
                    color = ColoresGrex.Gris,
                )
                TextButton(onClick = { abrirEnlace.openUri(BuildConfig.API_URL + "privacidad/") }) {
                    Text(stringResource(R.string.registro_aviso_leer))
                }
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier
                        .fillMaxWidth()
                        .toggleable(value = acepta, role = Role.Checkbox, onValueChange = { acepta = it })
                        .padding(vertical = 4.dp),
                ) {
                    Checkbox(checked = acepta, onCheckedChange = null)
                    Text(
                        stringResource(R.string.registro_aviso),
                        style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.padding(start = 8.dp),
                    )
                }
                ui.error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
                Spacer(Modifier.height(8.dp))
                Button(
                    onClick = { vm.enviar(datos.comoSolicitud()) },
                    enabled = !ui.enviando && datos.completo,
                    shape = RoundedCornerShape(14.dp),
                    modifier = Modifier.fillMaxWidth().height(56.dp),
                ) {
                    if (ui.enviando) {
                        CircularProgressIndicator(color = Color.White, strokeWidth = 2.dp, modifier = Modifier.size(22.dp))
                    } else {
                        Text(stringResource(R.string.registro_enviar))
                    }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}
