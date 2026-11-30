package app.grex.core.api

import io.ktor.client.plugins.ResponseException
import io.ktor.client.statement.bodyAsText
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

/**
 * Los errores que la app sabe mostrar. El mensaje ya viene en español y se
 * puede enseñar tal cual: casi siempre lo escribe el servidor.
 */
sealed class ErrorApi(mensaje: String, causa: Throwable? = null) : Exception(mensaje, causa) {

    /** Sin internet o el servidor no contesta. */
    class SinConexion(causa: Throwable) :
        ErrorApi("No pudimos conectarnos. Revisa tu internet e intenta de nuevo.", causa)

    /** 401: la sesión ya no es válida; hay que volver a entrar. */
    class SesionVencida(mensaje: String) : ErrorApi(mensaje)

    /** 403: no te corresponde, o tu cuenta aún no está aprobada. */
    class Prohibido(mensaje: String) : ErrorApi(mensaje)

    /** 404 */
    class NoEncontrado(mensaje: String) : ErrorApi(mensaje)

    /** 400: algún dato no es válido. `campos` dice cuál, como lo manda Django. */
    class Invalido(mensaje: String, val campos: Map<String, List<String>>) : ErrorApi(mensaje)

    /** 500 o similar: falla del servidor, no de la persona. */
    class Servidor(val codigo: Int) :
        ErrorApi("El servidor tuvo un problema. Intenta más tarde. ($codigo)")

    companion object {
        suspend fun desde(error: ResponseException): ErrorApi {
            val codigo = error.response.status.value
            val texto = runCatching { error.response.bodyAsText() }.getOrDefault("")
            val campos = leerCampos(texto)
            val mensaje = campos["detail"]?.firstOrNull()
                ?: campos["non_field_errors"]?.firstOrNull()
                ?: campos.values.flatten().firstOrNull()
                ?: "Algo salió mal. Intenta de nuevo."
            return when {
                codigo == 400 -> Invalido(mensaje, campos)
                codigo == 401 -> SesionVencida(mensaje)
                codigo == 403 -> Prohibido(mensaje)
                codigo == 404 -> NoEncontrado(mensaje)
                codigo >= 500 -> Servidor(codigo)
                else -> Invalido(mensaje, campos)
            }
        }

        /** Convierte {"campo": ["error"], "detail": "error"} en un mapa sencillo. */
        internal fun leerCampos(texto: String): Map<String, List<String>> = runCatching {
            val objeto = jsonGrex.parseToJsonElement(texto) as? JsonObject ?: return emptyMap()
            objeto.mapValues { (_, valor) ->
                when (valor) {
                    is JsonArray -> valor.map { (it as? JsonPrimitive)?.content ?: it.toString() }
                    is JsonPrimitive -> listOf(valor.content)
                    else -> listOf(valor.toString())
                }
            }
        }.getOrDefault(emptyMap())
    }
}
