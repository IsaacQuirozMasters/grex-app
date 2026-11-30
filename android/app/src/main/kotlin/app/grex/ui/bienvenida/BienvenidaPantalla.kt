package app.grex.ui.bienvenida

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import app.grex.R
import app.grex.ui.tema.ColoresGrex

@Composable
fun BienvenidaPantalla(alEntrar: () -> Unit, alUsarCodigo: () -> Unit, alPedirCuenta: () -> Unit) {
    Scaffold(containerColor = Color.White) { relleno ->
        Column(
            modifier = Modifier
                .padding(relleno)
                .fillMaxSize()
                .padding(horizontal = 24.dp, vertical = 16.dp),
        ) {
            Text(
                stringResource(R.string.app_name),
                color = ColoresGrex.Azul,
                fontSize = 24.sp,
                fontWeight = FontWeight.ExtraBold,
            )
            Spacer(Modifier.height(28.dp))
            Surface(shape = RoundedCornerShape(18.dp), color = ColoresGrex.AzulClaro, modifier = Modifier.size(64.dp)) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        painterResource(R.drawable.ic_biblia),
                        contentDescription = null,
                        tint = ColoresGrex.Azul,
                        modifier = Modifier.size(36.dp),
                    )
                }
            }
            Spacer(Modifier.height(24.dp))
            Text(stringResource(R.string.bienvenida_titulo), style = MaterialTheme.typography.titleLarge)
            Spacer(Modifier.height(12.dp))
            Text(
                stringResource(R.string.bienvenida_texto),
                style = MaterialTheme.typography.bodyLarge,
                color = ColoresGrex.Gris,
            )
            Spacer(Modifier.weight(1f))
            Button(onClick = alEntrar, modifier = Modifier.fillMaxWidth().height(56.dp), shape = RoundedCornerShape(14.dp)) {
                Text(stringResource(R.string.bienvenida_entrar))
            }
            Spacer(Modifier.height(12.dp))
            OutlinedButton(onClick = alUsarCodigo, modifier = Modifier.fillMaxWidth().height(56.dp), shape = RoundedCornerShape(14.dp)) {
                Text(stringResource(R.string.bienvenida_codigo))
            }
            Spacer(Modifier.height(12.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.Center,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(stringResource(R.string.bienvenida_nuevo), color = ColoresGrex.Gris)
                TextButton(onClick = alPedirCuenta) { Text(stringResource(R.string.bienvenida_pedir_cuenta)) }
            }
        }
    }
}
