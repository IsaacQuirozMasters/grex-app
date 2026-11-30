pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "Grex"

// app:  la aplicación de Android (pantallas en Jetpack Compose).
// core: Kotlin puro, sin Android: modelos y cliente de la API. Separarlo deja
//       abierta la puerta a iOS con Kotlin Multiplatform (decisión D-003).
include(":app", ":core")
