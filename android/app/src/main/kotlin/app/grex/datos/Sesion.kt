package app.grex.datos

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.almacenSesion by preferencesDataStore(name = "sesion")
private val CLAVE_TOKEN = stringPreferencesKey("token")

/**
 * Guarda el token de la sesión en el almacenamiento privado de la app.
 * Nadie más en el teléfono puede leerlo, y no viaja en los respaldos
 * (allowBackup="false" en el manifiesto).
 */
class Sesion(private val contexto: Context) {

    val tokenFlujo: Flow<String?> = contexto.almacenSesion.data.map { it[CLAVE_TOKEN] }

    suspend fun token(): String? = tokenFlujo.first()

    suspend fun guardar(token: String) {
        contexto.almacenSesion.edit { it[CLAVE_TOKEN] = token }
    }

    suspend fun cerrar() {
        contexto.almacenSesion.edit { it.remove(CLAVE_TOKEN) }
    }
}
