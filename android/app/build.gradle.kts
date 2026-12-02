import java.util.Properties
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
}

// El domicilio del responsable del aviso de privacidad (D-024) se lee de
// local.properties (aviso.domicilio=...) y no de strings.xml, porque el
// repositorio es público. Se lee como UTF-8 para no romper los acentos.
val propiedadesLocales = Properties().apply {
    rootProject.file("local.properties").takeIf { it.exists() }?.reader(Charsets.UTF_8)?.use { load(it) }
}
val domicilioAviso: String? = propiedadesLocales.getProperty("aviso.domicilio")?.trim()?.takeIf { it.isNotEmpty() }

android {
    // Provisional: debe coincidir con el dominio que se registre (decisión D-020).
    namespace = "app.grex"
    compileSdk = 35

    defaultConfig {
        applicationId = "app.grex"
        minSdk = 26 // Android 8.0: cubre a casi todos los teléfonos sencillos que siguen en uso
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        resValue("string", "aviso_domicilio", domicilioAviso ?: "[DOMICILIO]")
    }

    buildTypes {
        debug {
            // 10.0.2.2 es tu computadora vista desde el emulador de Android.
            // En un teléfono real, cambia por la IP de tu computadora en la red,
            // por ejemplo "http://192.168.1.50:8000/".
            buildConfigField("String", "API_URL", "\"http://10.0.2.2:8000/\"")
        }
        release {
            buildConfigField("String", "API_URL", "\"https://api.grex.app/\"")
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    implementation(project(":core"))

    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.navigation.compose)
    implementation(libs.androidx.datastore.preferences)
    implementation(libs.kotlinx.coroutines.android)
    implementation(libs.ktor.client.okhttp)

    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.material.icons.core)
    implementation(libs.androidx.compose.ui.tooling.preview)
    debugImplementation(libs.androidx.compose.ui.tooling)
}

// Una versión para Google Play no puede salir con el aviso incompleto.
tasks.matching { it.name.startsWith("assembleRelease") || it.name.startsWith("bundleRelease") }.configureEach {
    doFirst {
        check(domicilioAviso != null) {
            "Falta aviso.domicilio en local.properties: el aviso de privacidad lo necesita (D-024)."
        }
    }
}
