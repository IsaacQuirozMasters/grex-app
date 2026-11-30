package app.grex.ui.tema

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

/** Los mismos colores del mockup. Todos pasan el contraste 4.5:1 sobre su fondo. */
object ColoresGrex {
    val Azul = Color(0xFF2B5A9E)
    val AzulOscuro = Color(0xFF1F4478)
    val AzulClaro = Color(0xFFE8EFF8)
    val Ambar = Color(0xFF8A5208)
    val AmbarClaro = Color(0xFFFBF1E3)
    val Tinta = Color(0xFF1B2430)
    val Gris = Color(0xFF5B6472)
    val Fondo = Color(0xFFF4F6F8)
    val Borde = Color(0xFFE3E7EC)
}

private val esquema = lightColorScheme(
    primary = ColoresGrex.Azul,
    onPrimary = Color.White,
    primaryContainer = ColoresGrex.AzulClaro,
    onPrimaryContainer = ColoresGrex.AzulOscuro,
    secondary = ColoresGrex.Ambar,
    onSecondary = Color.White,
    secondaryContainer = ColoresGrex.AmbarClaro,
    onSecondaryContainer = ColoresGrex.Ambar,
    background = ColoresGrex.Fondo,
    onBackground = ColoresGrex.Tinta,
    surface = Color.White,
    onSurface = ColoresGrex.Tinta,
    surfaceVariant = ColoresGrex.Fondo,
    onSurfaceVariant = ColoresGrex.Gris,
    outline = ColoresGrex.Borde,
)

// Letra un poco más grande que la normal: muchos hermanos son mayores.
private val tipografia = Typography(
    titleLarge = TextStyle(fontSize = 26.sp, lineHeight = 32.sp, fontWeight = FontWeight.ExtraBold),
    titleMedium = TextStyle(fontSize = 19.sp, lineHeight = 25.sp, fontWeight = FontWeight.Bold),
    titleSmall = TextStyle(fontSize = 17.sp, lineHeight = 23.sp, fontWeight = FontWeight.Bold),
    bodyLarge = TextStyle(fontSize = 17.sp, lineHeight = 24.sp),
    bodyMedium = TextStyle(fontSize = 15.sp, lineHeight = 21.sp),
    bodySmall = TextStyle(fontSize = 14.sp, lineHeight = 20.sp),
    labelLarge = TextStyle(fontSize = 16.sp, lineHeight = 20.sp, fontWeight = FontWeight.Bold),
    labelMedium = TextStyle(fontSize = 13.sp, lineHeight = 18.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp),
)

@Composable
fun GrexTema(contenido: @Composable () -> Unit) {
    MaterialTheme(colorScheme = esquema, typography = tipografia, content = contenido)
}
