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


def leer_fecha(texto):
    """Convierte AAAA-MM-DD en fecha o responde 400.

    `parse_date` devuelve None si el formato no cuadra («ayer») y lanza
    ValueError si cuadra pero el día no existe («2026-02-30»). Los dos casos
    deben llegar a la app como un 400 con mensaje, no como un error 500.
    """
    try:
        fecha = parse_date(texto)
    except ValueError:
        fecha = None
    if fecha is None:
        raise ValidationError("Las fechas van en formato AAAA-MM-DD.")
    return fecha


def leer_id(valor, campo):
    """Convierte un id que llega en el cuerpo de la petición, o responde 400.

    Sin esto, un id como "abc" llega a `filter(pk="abc")` y Django lanza
    ValueError: la app recibiría un error 500 en lugar de un mensaje claro.
    """
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ValidationError({campo: "Debe ser un número de id."}) from None


def rango_de_fechas(request, dias_por_defecto=30):
    """Lee ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD; por defecto, de hoy a 30 días."""
    hoy = timezone.localdate()
    desde_texto = request.query_params.get("desde")
    hasta_texto = request.query_params.get("hasta")
    desde = leer_fecha(desde_texto) if desde_texto else hoy
    hasta = leer_fecha(hasta_texto) if hasta_texto else desde + timedelta(days=dias_por_defecto)
    if hasta < desde:
        raise ValidationError("La fecha «hasta» no puede ser anterior a «desde».")
    if (hasta - desde).days > 366:
        raise ValidationError("Pide como máximo un año a la vez.")
    return desde, hasta
