# Reglas para cuando se active isMinifyEnabled en la versión de publicación.
# kotlinx.serialization necesita conservar los serializers generados.
-keepattributes *Annotation*, InnerClasses
-keepclassmembers class app.grex.core.modelo.** {
    *** Companion;
}
-keepclasseswithmembers class app.grex.core.modelo.** {
    kotlinx.serialization.KSerializer serializer(...);
}
