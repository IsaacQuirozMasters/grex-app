from django.core.exceptions import ValidationError
from django.db import models
from simple_history.models import HistoricalRecords

from nucleo.models import ModeloDeIglesia


class Evento(ModeloDeIglesia):
    """Cualquier cosa que va en el calendario: cultos, vigilias, ayunos, campañas…

    Los cultos se repiten cada semana. Por ahora no hay repetición automática:
    desde el admin se copia el culto a la semana siguiente con sus puestos
    (decisión D-010). Es más simple y deja corregir cada semana a mano.
    """

    class Tipo(models.TextChoices):
        CULTO = "culto", "Culto"
        ORACION = "oracion", "Culto de oración"
        VIGILIA = "vigilia", "Vigilia"
        AYUNO = "ayuno", "Ayuno"
        CAMPANA = "campana", "Campaña"
        ESPECIAL = "especial", "Evento especial"

    tipo = models.CharField("tipo", max_length=10, choices=Tipo.choices, default=Tipo.CULTO)
    titulo = models.CharField("título", max_length=150)
    descripcion = models.TextField("descripción", blank=True)
    inicio = models.DateTimeField("inicio")
    fin = models.DateTimeField("fin", null=True, blank=True)
    ministerio = models.ForeignKey(
        "ministerios.Ministerio",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos",
        verbose_name="ministerio que organiza",
        help_text="Su líder verá los avisos de inasistencia de este evento.",
    )
    visible_oyentes = models.BooleanField(
        "lo ven los oyentes",
        default=True,
        help_text="Los oyentes solo ven el horario y el título, nunca quién participa.",
    )
    creado_por = models.ForeignKey(
        "cuentas.Usuario", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    historial = HistoricalRecords()

    class Meta:
        verbose_name = "evento"
        verbose_name_plural = "eventos"
        ordering = ["inicio"]

    def clean(self):
        if self.fin and self.inicio and self.fin < self.inicio:
            raise ValidationError({"fin": "El fin no puede ser antes del inicio."})
        if self.ministerio_id and self.iglesia_id and self.ministerio.iglesia_id != self.iglesia_id:
            raise ValidationError({"ministerio": "El ministerio debe ser de la misma iglesia."})

    def __str__(self):
        return f"{self.titulo} · {self.inicio:%d/%m/%Y %H:%M}"


class Puesto(models.Model):
    """Lo que le toca a alguien en un culto: dirección, alabanza, lectura…

    Quien predica también es un puesto (ya no existe el rol de "ministro").
    """

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        CONFIRMADO = "confirmado", "Confirmado"
        CAMBIO_SOLICITADO = "cambio", "Pidió cambio"
        NO_ASISTIRA = "no_asistira", "No asistirá"

    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name="puestos", verbose_name="evento")
    nombre = models.CharField("puesto", max_length=60, help_text="Por ejemplo: Dirección, Alabanza, Lectura.")
    orden = models.PositiveSmallIntegerField("orden", default=0)
    asignado = models.ForeignKey(
        "cuentas.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="puestos",
        verbose_name="asignado a",
    )
    estado = models.CharField("estado", max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    historial = HistoricalRecords()

    class Meta:
        verbose_name = "puesto"
        verbose_name_plural = "puestos"
        ordering = ["evento", "orden", "id"]

    def clean(self):
        if self.asignado_id and self.evento_id and self.asignado.iglesia_id != self.evento.iglesia_id:
            raise ValidationError({"asignado": "La persona debe ser de la misma iglesia."})

    def __str__(self):
        return f"{self.nombre} · {self.evento}"


class TurnoAyuno(models.Model):
    """Un turno dentro de una cadena de ayuno.

    Jesús enseñó a ayunar en secreto (Mateo 6:16-18), así que los miembros
    solo ven cuántos turnos están cubiertos. Los nombres los ve el líder del
    ministerio que organiza y los pastores (ver docs/PERMISOS.md).
    """

    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name="turnos_ayuno", verbose_name="ayuno")
    inicio = models.DateTimeField("inicio")
    fin = models.DateTimeField("fin")
    usuario = models.ForeignKey(
        "cuentas.Usuario", on_delete=models.SET_NULL, null=True, blank=True, related_name="+", verbose_name="quién ayuna"
    )

    class Meta:
        verbose_name = "turno de ayuno"
        verbose_name_plural = "turnos de ayuno"
        ordering = ["inicio"]

    def clean(self):
        if self.evento_id and self.evento.tipo != Evento.Tipo.AYUNO:
            raise ValidationError("Los turnos de ayuno solo van en eventos de tipo ayuno.")
        if self.usuario_id and self.evento_id and self.usuario.iglesia_id != self.evento.iglesia_id:
            raise ValidationError({"usuario": "La persona debe ser de la misma iglesia."})


class AvisoInasistencia(models.Model):
    """Cuando alguien avisa que no podrá ir.

    Es privado: lo ven la persona que avisó, los pastores y el líder del
    ministerio que organiza el evento. Dar el motivo es opcional.
    """

    class Motivo(models.TextChoices):
        TRABAJO = "trabajo", "Trabajo"
        SALUD = "salud", "Salud"
        VIAJE = "viaje", "Viaje"
        NO_DECIR = "no_decir", "Prefiero no decir"

    usuario = models.ForeignKey("cuentas.Usuario", on_delete=models.CASCADE, related_name="avisos", verbose_name="persona")
    evento = models.ForeignKey(Evento, on_delete=models.CASCADE, related_name="avisos", verbose_name="evento")
    puesto = models.ForeignKey(
        Puesto, on_delete=models.SET_NULL, null=True, blank=True, related_name="avisos", verbose_name="puesto"
    )
    motivo = models.CharField("motivo", max_length=10, choices=Motivo.choices, blank=True)
    comentario = models.CharField("comentario", max_length=500, blank=True)
    pedir_cubrir = models.BooleanField("pide que alguien cubra su puesto", default=False)
    creado = models.DateTimeField("enviado", auto_now_add=True)

    class Meta:
        verbose_name = "aviso de inasistencia"
        verbose_name_plural = "avisos de inasistencia"
        ordering = ["-creado"]

    def clean(self):
        if self.usuario_id and self.evento_id and self.usuario.iglesia_id != self.evento.iglesia_id:
            raise ValidationError("La persona y el evento deben ser de la misma iglesia.")
        if self.puesto_id:
            if self.puesto.evento_id != self.evento_id:
                raise ValidationError({"puesto": "El puesto no es de este evento."})
            if self.puesto.asignado_id != self.usuario_id:
                raise ValidationError({"puesto": "Ese puesto no está asignado a esta persona."})

    def __str__(self):
        return f"{self.usuario} · {self.evento}"
