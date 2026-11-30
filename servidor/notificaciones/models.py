from django.db import models


class Dispositivo(models.Model):
    """El celular de una persona, para mandarle notificaciones.

    La app de Android registra aquí el token que le da Firebase Cloud
    Messaging. Una persona puede tener más de un celular.
    """

    usuario = models.ForeignKey(
        "cuentas.Usuario", on_delete=models.CASCADE, related_name="dispositivos", verbose_name="persona"
    )
    token = models.CharField("token de FCM", max_length=255, unique=True)
    creado = models.DateTimeField("registrado", auto_now_add=True)
    ultimo_uso = models.DateTimeField("último uso", auto_now=True)

    class Meta:
        verbose_name = "dispositivo"
        verbose_name_plural = "dispositivos"

    def __str__(self):
        return f"{self.usuario} · …{self.token[-6:]}"
