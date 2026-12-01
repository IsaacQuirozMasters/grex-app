package app.grex.ui.comun

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.grex.R
import app.grex.core.modelo.EstadoPuesto
import app.grex.ui.tema.ColoresGrex

@Composable
fun Cargando(modifier: Modifier = Modifier) {
    Box(modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        CircularProgressIndicator()
    }
}

@Composable
fun ErrorConReintento(
    mensaje: String,
    alReintentar: () -> Unit,
    modifier: Modifier = Modifier,
    // Si se pasa, también se ofrece cerrar sesión. Sin esto, un error que no se
    // quita con reintentar (por ejemplo, una cuenta sin iglesia) deja a la
    // persona atrapada, porque el botón normal de cerrar sesión está en la
    // pantalla que no pudo cargar.
    alCerrarSesion: (() -> Unit)? = null,
) {
    Column(
        modifier = modifier.fillMaxSize().padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(mensaje, style = MaterialTheme.typography.bodyLarge, textAlign = TextAlign.Center)
        Spacer(Modifier.height(16.dp))
        Button(onClick = alReintentar) { Text(stringResource(R.string.accion_reintentar)) }
        if (alCerrarSesion != null) {
            TextButton(onClick = alCerrarSesion) { Text(stringResource(R.string.inicio_cerrar_sesion)) }
        }
    }
}

/** Tarjeta blanca con borde suave, como en el mockup. Si recibe [alTocar], se puede tocar. */
@Composable
fun Tarjeta(
    modifier: Modifier = Modifier,
    fondo: Color = Color.White,
    conBorde: Boolean = true,
    alTocar: (() -> Unit)? = null,
    contenido: @Composable ColumnScope.() -> Unit,
) {
    val forma = RoundedCornerShape(18.dp)
    // El recorte va antes del clic para que el efecto al tocar respete las esquinas.
    val tocable = if (alTocar != null) Modifier.clip(forma).clickable(onClick = alTocar) else Modifier
    Surface(
        modifier = modifier.fillMaxWidth().then(tocable),
        shape = forma,
        color = fondo,
        border = if (conBorde) BorderStroke(1.dp, ColoresGrex.Borde) else null,
    ) {
        Column(Modifier.padding(16.dp), content = contenido)
    }
}

@Composable
fun Etiqueta(texto: String, fondo: Color = ColoresGrex.AzulClaro, color: Color = ColoresGrex.AzulOscuro) {
    Surface(shape = RoundedCornerShape(50), color = fondo) {
        Text(
            texto,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 3.dp),
            style = MaterialTheme.typography.labelMedium,
            color = color,
        )
    }
}

/** El texto pequeño en mayúsculas arriba de cada tarjeta: «HOY · LUNES 30». */
@Composable
fun Sobretitulo(texto: String, color: Color = ColoresGrex.Gris) {
    Text(texto.uppercase(), style = MaterialTheme.typography.labelMedium, color = color)
}

/** Barra de arriba sencilla, con botón de volver. Respeta la barra de estado. */
@Composable
fun BarraSuperior(titulo: String?, alVolver: (() -> Unit)?, acciones: @Composable RowScope.() -> Unit = {}) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .statusBarsPadding()
            .heightIn(min = 56.dp)
            .padding(horizontal = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (alVolver != null) {
            IconButton(onClick = alVolver) {
                Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = stringResource(R.string.accion_volver))
            }
        } else {
            Spacer(Modifier.width(12.dp))
        }
        Text(
            titulo.orEmpty(),
            style = MaterialTheme.typography.titleMedium,
            modifier = Modifier.weight(1f).padding(start = 4.dp),
        )
        acciones()
    }
}

/** Una línea con candado para avisar que algo es privado. */
@Composable
fun NotaPrivada(texto: String, modifier: Modifier = Modifier) {
    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        Icon(Icons.Filled.Lock, contentDescription = null, tint = ColoresGrex.Gris, modifier = Modifier.padding(end = 8.dp))
        Text(texto, style = MaterialTheme.typography.bodySmall, color = ColoresGrex.Gris)
    }
}

@Composable
fun textoDeEstado(estado: String): String = stringResource(
    when (estado) {
        EstadoPuesto.CONFIRMADO -> R.string.estado_confirmado
        EstadoPuesto.CAMBIO -> R.string.estado_cambio
        EstadoPuesto.NO_ASISTIRA -> R.string.estado_no_asistira
        else -> R.string.estado_pendiente
    },
)

/** Confirmado en azul; lo que falta resolver, en ámbar. */
@Composable
fun EtiquetaDeEstado(estado: String) {
    if (estado == EstadoPuesto.CONFIRMADO) {
        Etiqueta(textoDeEstado(estado))
    } else {
        Etiqueta(textoDeEstado(estado), fondo = ColoresGrex.AmbarClaro, color = ColoresGrex.Ambar)
    }
}
