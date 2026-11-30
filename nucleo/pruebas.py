"""Datos de prueba que comparten todas las pruebas automáticas."""

from datetime import datetime, time, timedelta
from types import SimpleNamespace

from django.utils import timezone
from rest_framework.test import APIClient

from cuentas.models import Usuario
from iglesias.models import Iglesia
from ministerios.models import Membresia, Ministerio

CLAVE = "clave-segura-para-pruebas"


def momento(dias_desde_hoy=0, hora=9):
    dia = timezone.localdate() + timedelta(days=dias_desde_hoy)
    return timezone.make_aware(datetime.combine(dia, time(hora)))


def cliente_de(usuario=None):
    cliente = APIClient()
    if usuario is not None:
        cliente.force_authenticate(usuario)
    return cliente


def preparar():
    """Una iglesia con pastor, una líder de limpieza, miembros y otra iglesia aparte."""
    iglesia = Iglesia.objects.create(nombre="Iglesia A")
    otra_iglesia = Iglesia.objects.create(nombre="Iglesia B")

    def persona(nombre, telefono, iglesia_=iglesia, rol=Usuario.Rol.MIEMBRO, aprobado=True):
        return Usuario.objects.create_user(
            telefono=telefono, password=CLAVE, first_name=nombre, iglesia=iglesia_, rol=rol, aprobado=aprobado
        )

    d = SimpleNamespace(iglesia=iglesia, otra_iglesia=otra_iglesia)
    d.pastor = persona("Pastor", "1000000001", rol=Usuario.Rol.PASTOR)
    d.carmen = persona("Carmen", "1000000002")  # líder de limpieza
    d.daniel = persona("Daniel", "1000000003")
    d.rosa = persona("Rosa", "1000000004")  # damas; líder de intercesión
    d.pendiente = persona("Nuevo", "1000000005", aprobado=False)
    d.externo = persona("Externo", "2000000001", iglesia_=otra_iglesia)

    d.limpieza = Ministerio.objects.create(iglesia=iglesia, nombre="Limpieza", tipo=Ministerio.Tipo.LIMPIEZA)
    d.talentos = Ministerio.objects.create(iglesia=iglesia, nombre="Talentos", tipo=Ministerio.Tipo.TALENTOS)
    d.damas = Ministerio.objects.create(iglesia=iglesia, nombre="Damas", tipo=Ministerio.Tipo.DAMAS)
    d.intercesion = Ministerio.objects.create(iglesia=iglesia, nombre="Intercesión", tipo=Ministerio.Tipo.INTERCESION)

    Membresia.objects.create(usuario=d.carmen, ministerio=d.limpieza, rol=Membresia.Rol.LIDER)
    Membresia.objects.create(usuario=d.rosa, ministerio=d.damas)
    Membresia.objects.create(usuario=d.rosa, ministerio=d.intercesion, rol=Membresia.Rol.LIDER)
    return d
