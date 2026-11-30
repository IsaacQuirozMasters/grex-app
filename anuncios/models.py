from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords

from nucleo.models import ModeloDeIglesia


class Anuncio(ModeloDeIglesia):
    """Un anuncio para toda la iglesia o solo para algunos ministerios.

    Cada anuncio vence: después de su fecha deja de mostrarse solo, para que
    la lista no se llene de avisos viejos.
    """

    titulo = models.CharField("título", max_length=150)
    cuerpo = models.TextField("texto", blank=True)
    fecha_evento = models.DateTimeField("fecha y hora del evento", null=True, blank=True)
    para_toda_la_iglesia = models.BooleanField("para toda la iglesia", default=True)
    ministerios = models.ManyToManyField(
        "ministerios.Ministerio",
        blank=True,
        related_name="anuncios",
        verbose_name="para estos ministerios",
        help_text="Solo si no es para toda la iglesia.",
    )
    visible_oyentes = models.BooleanField("lo ven los oyentes", default=False)
    vence = models.DateField("vence el")
    flyer = models.ImageField("flyer", upload_to="flyers/%Y/%m/", null=True, blank=True)
    publicado_por = models.ForeignKey(
        "cuentas.Usuario", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    historial = HistoricalRecords()

    class Meta:
        verbose_name = "anuncio"
        verbose_name_plural = "anuncios"
        ordering = ["-creado"]

    @property
    def vigente(self):
        return self.vence >= timezone.localdate()

    def clean(self):
        if self.visible_oyentes and not self.para_toda_la_iglesia:
            raise ValidationError(
                {"visible_oyentes": "Solo los anuncios para toda la iglesia pueden verlos los oyentes."}
            )

    def __str__(self):
        return self.titulo
