from django.core.exceptions import ValidationError
from django.db import models
from simple_history.models import HistoricalRecords

from nucleo.models import ModeloDeIglesia


class TurnoTarea(ModeloDeIglesia):
    """Un turno de limpieza o de talento en un día, sin hora fija.

    Privacidad (decisión D-007): cualquier miembro puede ver a quién le toca
    cada día (y qué cocinará, para no repetir platillo), pero si ya se hizo
    solo lo ven la persona, el líder del ministerio y los pastores.

    Por ahora no se registra el dinero que se junta con los talentos.
    """

    class Tipo(models.TextChoices):
        LIMPIEZA = "limpieza", "Limpieza"
        TALENTO = "talento", "Talento"

    tipo = models.CharField("tipo", max_length=10, choices=Tipo.choices)
    ministerio = models.ForeignKey(
        "ministerios.Ministerio", on_delete=models.CASCADE, related_name="turnos", verbose_name="ministerio"
    )
    fecha = models.DateField("fecha")
    asignado = models.ForeignKey(
        "cuentas.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="turnos",
        verbose_name="le toca a",
    )
    hecho = models.BooleanField("ya se hizo", default=False)
    hecho_en = models.DateTimeField("marcado como hecho", null=True, blank=True)
    comentario = models.CharField(
        "comentario", max_length=200, blank=True, help_text="En los talentos: qué va a cocinar la persona."
    )
    creado_por = models.ForeignKey(
        "cuentas.Usuario", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    historial = HistoricalRecords()

    class Meta:
        verbose_name = "turno"
        verbose_name_plural = "turnos de limpieza y talentos"
        ordering = ["fecha", "id"]

    def clean(self):
        if self.ministerio_id and self.iglesia_id and self.ministerio.iglesia_id != self.iglesia_id:
            raise ValidationError({"ministerio": "El ministerio debe ser de la misma iglesia."})
        if self.asignado_id and self.iglesia_id and self.asignado.iglesia_id != self.iglesia_id:
            raise ValidationError({"asignado": "La persona debe ser de la misma iglesia."})

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.fecha:%d/%m/%Y} · {self.asignado or 'sin asignar'}"
