package app.grex.ui.principal

import androidx.annotation.StringRes
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.res.stringResource
import app.grex.Contenedor
import app.grex.R
import app.grex.ui.anuncios.AnunciosPantalla
import app.grex.ui.calendario.CalendarioPantalla
import app.grex.ui.inicio.InicioPantalla
import app.grex.ui.tareas.MisTareasPantalla
import app.grex.ui.tema.ColoresGrex

/** Las cuatro pestañas de abajo, en el mismo orden que el mockup. */
enum class Pestana(@StringRes val titulo: Int, val icono: ImageVector) {
    INICIO(R.string.pestana_inicio, Icons.Filled.Home),
    CALENDARIO(R.string.pestana_calendario, Icons.Filled.DateRange),
    TAREAS(R.string.pestana_tareas, Icons.Filled.CheckCircle),
    ANUNCIOS(R.string.pestana_anuncios, Icons.Filled.Notifications),
}

/**
 * La pantalla principal de un miembro aprobado. Cada pestaña recarga sus
 * datos al abrirse, así que cambiar de pestaña también sirve para actualizar.
 */
@Composable
fun PrincipalPantalla(
    contenedor: Contenedor,
    alAbrirCulto: (Long) -> Unit,
    alNoAprobado: () -> Unit,
    alCerrarSesion: () -> Unit,
) {
    var pestana by rememberSaveable { mutableStateOf(Pestana.INICIO) }

    Scaffold(
        bottomBar = {
            NavigationBar(containerColor = Color.White) {
                Pestana.entries.forEach { opcion ->
                    NavigationBarItem(
                        selected = pestana == opcion,
                        onClick = { pestana = opcion },
                        icon = { Icon(opcion.icono, contentDescription = null) },
                        label = { Text(stringResource(opcion.titulo)) },
                        colors = NavigationBarItemDefaults.colors(
                            selectedIconColor = ColoresGrex.Azul,
                            selectedTextColor = ColoresGrex.Azul,
                            indicatorColor = ColoresGrex.AzulClaro,
                            unselectedIconColor = ColoresGrex.Gris,
                            unselectedTextColor = ColoresGrex.Gris,
                        ),
                    )
                }
            }
        },
    ) { relleno ->
        val modificador = Modifier.padding(relleno)
        when (pestana) {
            Pestana.INICIO -> InicioPantalla(
                contenedor = contenedor,
                modifier = modificador,
                alAbrirCulto = alAbrirCulto,
                alIrATareas = { pestana = Pestana.TAREAS },
                alNoAprobado = alNoAprobado,
                alCerrarSesion = alCerrarSesion,
            )
            Pestana.CALENDARIO -> CalendarioPantalla(contenedor, modificador, alAbrirCulto)
            Pestana.TAREAS -> MisTareasPantalla(contenedor, modificador)
            Pestana.ANUNCIOS -> AnunciosPantalla(contenedor, modificador)
        }
    }
}
