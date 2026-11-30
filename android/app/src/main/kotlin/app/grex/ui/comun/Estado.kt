package app.grex.ui.comun

import androidx.compose.runtime.Composable
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import app.grex.core.api.ErrorApi
import kotlin.coroutines.cancellation.CancellationException

/** Lo que puede estar mostrando una pantalla que carga datos del servidor. */
sealed interface Estado<out T> {
    data object Cargando : Estado<Nothing>

    data class Listo<out T>(val datos: T) : Estado<T>

    data class Fallo(val mensaje: String, val error: Throwable? = null) : Estado<Nothing> {
        /** El token ya no sirve: hay que volver a iniciar sesión. */
        val sesionVencida: Boolean get() = error is ErrorApi.SesionVencida
    }
}

/** Corre [bloque] y convierte el resultado o el error en un [Estado]. */
suspend fun <T> intentar(bloque: suspend () -> T): Estado<T> = try {
    Estado.Listo(bloque())
} catch (error: CancellationException) {
    throw error
} catch (error: Exception) {
    error.comoFallo()
}

fun Throwable.comoFallo(): Estado.Fallo =
    Estado.Fallo(mensaje = (this as? ErrorApi)?.message ?: "Algo salió mal. Intenta de nuevo.", error = this)

/**
 * Crea (o recupera) el ViewModel de la pantalla. Cada pantalla de la
 * navegación tiene el suyo y sobrevive a los giros del teléfono.
 */
@Composable
inline fun <reified VM : ViewModel> viewModelCon(clave: String? = null, crossinline crear: () -> VM): VM =
    viewModel(key = clave, factory = viewModelFactory { initializer { crear() } })
