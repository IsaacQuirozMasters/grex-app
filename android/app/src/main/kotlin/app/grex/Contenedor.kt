package app.grex

import android.content.Context
import app.grex.core.api.GrexApi
import app.grex.datos.Sesion
import io.ktor.client.engine.okhttp.OkHttp

/**
 * Lo que comparten todas las pantallas: la sesión guardada y el cliente de la
 * API. Se arma a mano, sin librerías de inyección de dependencias: para una
 * app de este tamaño es más fácil de leer y de mantener (decisión D-019).
 */
class Contenedor(contexto: Context) {

    val sesion = Sesion(contexto.applicationContext)

    val api = GrexApi(
        baseUrl = BuildConfig.API_URL,
        motor = OkHttp.create(),
        token = { sesion.token() },
        // Si el servidor ya no reconoce el token, se borra; la navegación lo
        // nota y regresa a la bienvenida (ver NavegacionGrex).
        alVencerSesion = { sesion.cerrar() },
    )
}
