from django.core.exceptions import ValidationError
from django.db import models
from simple_history.models import HistoricalRecords

from nucleo.models import ModeloDeIglesia


class Ministerio(ModeloDeIglesia):
    """Un área de servicio: limpieza, talentos, damas, evangelismo…

    El "tipo" le dice a la app qué pantallas usa ese ministerio (por ejemplo,
    limpieza y talentos usan el rol de turnos).
    """

    class Tipo(models.TextChoices):
        LIMPIEZA = "limpieza", "Limpieza"
        TALENTOS = "talentos", "Talentos"
        DAMAS = "damas", "Damas"
        JOVENES = "jovenes", "Jóvenes"
        NINOS = "ninos", "Niños"
        EVANGELISMO = "evangelismo", "Evangelismo"
        INTERCESION = "intercesion", "Intercesión"
        ALABANZA = "alabanza", "Alabanza"
        OTRO = "otro", "Otro"

    nombre = models.CharField("nombre", max_length=100)
    tipo = models.CharField("tipo", max_length=20, choices=Tipo.choices, default=Tipo.OTRO)
    descripcion = models.TextField("descripción", blank=True)

    class Meta:
        verbose_name = "ministerio"
        verbose_name_plural = "ministerios"
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(fields=["iglesia", "nombre"], name="ministerio_unico_por_iglesia"),
        ]

    def __str__(self):
        return self.nombre


class Membresia(models.Model):
    """Una persona dentro de un ministerio, como líder o como miembro.

    Los roles van por ministerio y no uno por persona: una hermana puede ser
    líder de limpieza y a la vez miembro de alabanza (decisión D-006).
    """

    class Rol(models.TextChoices):
        LIDER = "lider", "Líder"
        MIEMBRO = "miembro", "Miembro"

    usuario = models.ForeignKey(
        "cuentas.Usuario", on_delete=models.CASCADE, related_name="membresias", verbose_name="persona"
    )
    ministerio = models.ForeignKey(
        Ministerio, on_delete=models.CASCADE, related_name="membresias", verbose_name="ministerio"
    )
    rol = models.CharField("rol", max_length=10, choices=Rol.choices, default=Rol.MIEMBRO)
    historial = HistoricalRecords()

    class Meta:
        verbose_name = "membresía"
        verbose_name_plural = "membresías"
        constraints = [
            models.UniqueConstraint(fields=["usuario", "ministerio"], name="una_membresia_por_ministerio"),
        ]

    def clean(self):
        if self.usuario_id and self.ministerio_id and self.usuario.iglesia_id != self.ministerio.iglesia_id:
            raise ValidationError("La persona y el ministerio deben ser de la misma iglesia.")

    def __str__(self):
        return f"{self.usuario} · {self.ministerio} ({self.get_rol_display()})"
