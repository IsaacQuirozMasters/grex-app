"""Recordatorios diarios. Se programa en el servidor para correr cada mañana:

    # crontab: todos los días a las 7:00
    0 7 * * * cd /ruta/al/proyecto && venv/bin/python manage.py enviar_recordatorios

Manda dos tipos de aviso:
- a quien le toca limpieza o talento hoy y aún no lo marca como hecho;
- a quien tiene un puesto pendiente de confirmar en un culto dentro de 2 días.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from calendario.models import Puesto
from notificaciones.servicio import enviar
from tareas.models import TurnoTarea


class Command(BaseCommand):
    help = "Envía los recordatorios del día (turnos de hoy y puestos por confirmar)."

    def handle(self, *args, **opciones):
        hoy = timezone.localdate()
        enviados = 0

        for turno in TurnoTarea.objects.filter(fecha=hoy, hecho=False, asignado__isnull=False).select_related("asignado"):
            enviados += enviar(
                [turno.asignado],
                f"Hoy te toca {turno.get_tipo_display().lower()}",
                "Sin hora fija: cuando puedas. Márcalo en la app al terminar.",
            )

        en_dos_dias = hoy + timedelta(days=2)
        puestos = Puesto.objects.filter(
            evento__inicio__date=en_dos_dias, estado=Puesto.Estado.PENDIENTE, asignado__isnull=False
        ).select_related("asignado", "evento")
        for puesto in puestos:
            enviados += enviar(
                [puesto.asignado],
                "Confirma tu puesto",
                f"{puesto.nombre} en {puesto.evento.titulo}, {timezone.localtime(puesto.evento.inicio):%d/%m a las %H:%M}.",
            )

        self.stdout.write(self.style.SUCCESS(f"Se enviaron {enviados} recordatorios."))
