"""Ayudas compartidas para las vistas de la API."""

from datetime import timedelta

from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import ValidationError


class DeMiIglesiaMixin:
    """Filtra cualquier consulta por la iglesia del usuario que pregunta.

    `campo_iglesia` permite filtrar modelos que llegan a la iglesia a través
    de otro, por ejemplo un puesto llega por su evento: "evento__iglesia".
    """

    campo_iglesia = "iglesia"

    def get_queryset(self):
        return super().get_queryset().filter(**{self.campo_iglesia: self.request.user.iglesia})


def rango_de_fechas(request, dias_por_defecto=30):
    """Lee ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD; por defecto, de hoy a 30 días."""
    hoy = timezone.localdate()
    desde_texto = request.query_params.get("desde")
    hasta_texto = request.query_params.get("hasta")
    desde = parse_date(desde_texto) if desde_texto else hoy
    hasta = parse_date(hasta_texto) if hasta_texto else desde + timedelta(days=dias_por_defecto)
    if desde is None or hasta is None:
        raise ValidationError("Las fechas van en formato AAAA-MM-DD.")
    if hasta < desde:
        raise ValidationError("La fecha «hasta» no puede ser anterior a «desde».")
    if (hasta - desde).days > 366:
        raise ValidationError("Pide como máximo un año a la vez.")
    return desde, hasta
