package app.grex

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import app.grex.ui.navegacion.NavegacionGrex
import app.grex.ui.tema.GrexTema

class MainActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val contenedor = (application as GrexAplicacion).contenedor
        setContent {
            GrexTema {
                NavegacionGrex(contenedor)
            }
        }
    }
}
