package app.grex.ui.navegacion

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import app.grex.Contenedor
import app.grex.ui.avisar.AvisarPantalla
import app.grex.ui.bienvenida.BienvenidaPantalla
import app.grex.ui.comun.Cargando
import app.grex.ui.culto.DetalleCultoPantalla
import app.grex.ui.oyente.AgendaOyentePantalla
import app.grex.ui.oyente.CodigoOyentePantalla
import app.grex.ui.principal.PrincipalPantalla
import app.grex.ui.sesion.EnRevisionPantalla
import app.grex.ui.sesion.IniciarSesionPantalla
import app.grex.ui.sesion.RegistroPantalla
import kotlinx.coroutines.launch

/** Las pantallas de la app. Coinciden con las del mockup de la Fase 1. */
object Rutas {
    const val BIENVENIDA = "bienvenida"
    const val INICIAR_SESION = "iniciar-sesion"
    const val REGISTRO = "registro"
    const val EN_REVISION = "en-revision"
    const val CODIGO_OYENTE = "oyente"
    const val AGENDA_OYENTE = "oyente/{codigo}"
    const val PRINCIPAL = "principal"
    const val CULTO = "culto/{id}"
    const val AVISAR = "avisar/{evento}?puesto={puesto}"

    /** Pantallas que necesitan una sesión abierta. */
    val CON_SESION = setOf(EN_REVISION, PRINCIPAL, CULTO, AVISAR)

    fun agendaOyente(codigo: String) = "oyente/$codigo"
    fun culto(id: Long) = "culto/$id"
    fun avisar(evento: Long, puesto: Long?) = "avisar/$evento" + if (puesto != null) "?puesto=$puesto" else ""
}

@Composable
fun NavegacionGrex(contenedor: Contenedor) {
    val nav = rememberNavController()
    val alcance = rememberCoroutineScope()

    // Si ya hay una sesión guardada, se entra directo a la app.
    var inicio by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(Unit) {
        inicio = if (contenedor.sesion.token() != null) Rutas.PRINCIPAL else Rutas.BIENVENIDA
    }
    val destinoInicial = inicio
    if (destinoInicial == null) {
        Cargando()
        return
    }

    // Cerrar sesión solo borra el token. El efecto de abajo se encarga de
    // regresar a la bienvenida, igual que cuando el servidor rechaza el token.
    val cerrarSesion: () -> Unit = {
        alcance.launch { contenedor.sesion.cerrar() }
    }
    LaunchedEffect(nav) {
        contenedor.sesion.tokenFlujo.collect { token ->
            val ruta = nav.currentDestination?.route
            if (token == null && ruta != null && ruta in Rutas.CON_SESION) {
                nav.irSinRegreso(Rutas.BIENVENIDA)
            }
        }
    }

    NavHost(navController = nav, startDestination = destinoInicial) {
        composable(Rutas.BIENVENIDA) {
            BienvenidaPantalla(
                alEntrar = { nav.navigate(Rutas.INICIAR_SESION) },
                alUsarCodigo = { nav.navigate(Rutas.CODIGO_OYENTE) },
                alPedirCuenta = { nav.navigate(Rutas.REGISTRO) },
            )
        }
        composable(Rutas.INICIAR_SESION) {
            IniciarSesionPantalla(
                contenedor = contenedor,
                alVolver = { nav.popBackStack() },
                alEntrar = { aprobado -> nav.irSinRegreso(if (aprobado) Rutas.PRINCIPAL else Rutas.EN_REVISION) },
            )
        }
        composable(Rutas.REGISTRO) {
            RegistroPantalla(contenedor = contenedor, alVolver = { nav.popBackStack() })
        }
        composable(Rutas.EN_REVISION) {
            EnRevisionPantalla(
                contenedor = contenedor,
                alAprobarse = { nav.irSinRegreso(Rutas.PRINCIPAL) },
                alSalir = cerrarSesion,
            )
        }
        composable(Rutas.CODIGO_OYENTE) {
            CodigoOyentePantalla(
                alVolver = { nav.popBackStack() },
                alVer = { codigo -> nav.navigate(Rutas.agendaOyente(codigo)) },
            )
        }
        composable(
            Rutas.AGENDA_OYENTE,
            arguments = listOf(navArgument("codigo") { type = NavType.StringType }),
        ) { entrada ->
            AgendaOyentePantalla(
                contenedor = contenedor,
                codigo = entrada.arguments?.getString("codigo").orEmpty(),
                alVolver = { nav.popBackStack() },
            )
        }
        composable(Rutas.PRINCIPAL) {
            PrincipalPantalla(
                contenedor = contenedor,
                alAbrirCulto = { id -> nav.navigate(Rutas.culto(id)) },
                alNoAprobado = { nav.irSinRegreso(Rutas.EN_REVISION) },
                alCerrarSesion = cerrarSesion,
            )
        }
        composable(
            Rutas.CULTO,
            arguments = listOf(navArgument("id") { type = NavType.LongType }),
        ) { entrada ->
            DetalleCultoPantalla(
                contenedor = contenedor,
                eventoId = entrada.arguments?.getLong("id") ?: 0L,
                alVolver = { nav.popBackStack() },
                alAvisar = { evento, puesto -> nav.navigate(Rutas.avisar(evento, puesto)) },
            )
        }
        composable(
            Rutas.AVISAR,
            arguments = listOf(
                navArgument("evento") { type = NavType.LongType },
                navArgument("puesto") {
                    type = NavType.LongType
                    defaultValue = -1L
                },
            ),
        ) { entrada ->
            AvisarPantalla(
                contenedor = contenedor,
                eventoId = entrada.arguments?.getLong("evento") ?: 0L,
                puestoId = entrada.arguments?.getLong("puesto")?.takeIf { it > 0 },
                alTerminar = { nav.popBackStack() },
            )
        }
    }
}

/** Navega y borra el historial: al entrar o salir no se puede regresar con «atrás». */
private fun NavHostController.irSinRegreso(ruta: String) {
    navigate(ruta) {
        popUpTo(graph.id) { inclusive = true }
        launchSingleTop = true
    }
}
