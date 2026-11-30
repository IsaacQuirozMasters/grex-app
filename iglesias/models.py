import secrets

from django.db import models

# Sin letras ni números que se confundan al dictarlos (0/O, 1/I/L).
_ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generar_codigo():
    return "".join(secrets.choice(_ALFABETO_CODIGO) for _ in range(8))


class Iglesia(models.Model):
    """Una iglesia local. Todo lo demás cuelga de aquí."""

    nombre = models.CharField("nombre", max_length=150)
    codigo = models.CharField(
        "código de invitación",
        max_length=12,
        unique=True,
        default=generar_codigo,
        help_text=(
            "Lo usan los oyentes para ver horarios sin cuenta y los nuevos para pedir "
            "una cuenta. Si se comparte de más, cámbialo por uno nuevo."
        ),
    )
    zona_horaria = models.CharField("zona horaria", max_length=64, default="America/Mexico_City")
    creada = models.DateTimeField("creada", auto_now_add=True)

    class Meta:
        verbose_name = "iglesia"
        verbose_name_plural = "iglesias"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
