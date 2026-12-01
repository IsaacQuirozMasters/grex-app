"""Carga una iglesia de prueba con los mismos datos del mockup.

Sirve para ver el panel con información y para probar la app de Android
sin tocar datos reales:

    python manage.py cargar_demo

Solo corre con DEBUG=True, para no meter datos falsos en el servidor real.

También crea el grupo «Pastores» (con `preparar_grupos`) y mete en él al
Pastor y al Copastor, para que puedan entrar al panel sin pasos extra.
"""

from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from anuncios.models import Anuncio
from calendario.models import Evento, Puesto, TurnoAyuno
from cuentas.models import Usuario
from iglesias.models import Iglesia
from ministerios.models import Membresia, Ministerio
from tareas.models import TurnoTarea

CLAVE = "demo-iglesia-2026"


def _en(dia, hora, minuto=0):
    return timezone.make_aware(datetime.combine(dia, time(hora, minuto)))


class Command(BaseCommand):
    help = "Crea una iglesia de prueba con personas, cultos, turnos y anuncios."

    def add_arguments(self, parser):
        parser.add_argument("--forzar", action="store_true", help="Correrlo aunque DEBUG sea False.")

    @transaction.atomic
    def handle(self, *args, **opciones):
        if not settings.DEBUG and not opciones["forzar"]:
            raise CommandError("Solo se corre con DEBUG=True (o con --forzar si estás seguro).")
        if Iglesia.objects.filter(nombre="Iglesia de prueba").exists():
            raise CommandError("La iglesia de prueba ya existe.")

        iglesia = Iglesia.objects.create(nombre="Iglesia de prueba")

        def persona(nombre, telefono, rol=Usuario.Rol.MIEMBRO, **extra):
            return Usuario.objects.create_user(
                telefono=telefono,
                password=CLAVE,
                first_name=nombre,
                iglesia=iglesia,
                rol=rol,
                aprobado=True,
                consentimiento_privacidad=timezone.now(),
                **extra,
            )

        pastor = persona("Pastor", "5500000001", Usuario.Rol.PASTOR, is_staff=True)
        copastor = persona("Copastor", "5500000002", Usuario.Rol.COPASTOR, is_staff=True)
        # Sin el grupo, el pastor entraría al panel y lo vería vacío.
        call_command("preparar_grupos", stdout=self.stdout)
        Group.objects.get(name="Pastores").user_set.add(pastor, copastor)
        daniel = persona("Daniel", "5500000003")
        rosa = persona("Rosa", "5500000004")
        pedro = persona("Pedro", "5500000005")
        carmen = persona("Carmen", "5500000006")
        luis = persona("Luis", "5500000007")
        ana = persona("Ana", "5500000008")
        juan = persona("Juan", "5500000009")
        hoy = timezone.localdate()
        cumple = hoy + timedelta(days=3)
        if (cumple.month, cumple.day) == (2, 29):  # 1970 no fue bisiesto
            cumple -= timedelta(days=1)
        marta = persona("Marta", "5500000010", fecha_nacimiento=cumple.replace(year=1970), mostrar_cumpleanos=True)
        Usuario.objects.create_user(
            telefono="5500000011", password=CLAVE, first_name="Solicitud", last_name="Pendiente", iglesia=iglesia
        )

        def ministerio(nombre, tipo, lider=None, miembros=()):
            m = Ministerio.objects.create(iglesia=iglesia, nombre=nombre, tipo=tipo)
            if lider:
                Membresia.objects.create(usuario=lider, ministerio=m, rol=Membresia.Rol.LIDER)
            for persona_ in miembros:
                Membresia.objects.create(usuario=persona_, ministerio=m)
            return m

        limpieza = ministerio("Limpieza", Ministerio.Tipo.LIMPIEZA, lider=carmen)
        talentos = ministerio("Talentos", Ministerio.Tipo.TALENTOS, lider=marta)
        damas = ministerio("Damas", Ministerio.Tipo.DAMAS, miembros=[rosa, carmen, ana, marta])
        intercesion = ministerio("Intercesión", Ministerio.Tipo.INTERCESION, lider=rosa, miembros=[ana])
        ministerio("Alabanza", Ministerio.Tipo.ALABANZA, lider=carmen, miembros=[juan])
        ministerio("Evangelismo", Ministerio.Tipo.EVANGELISMO)

        lunes = hoy - timedelta(days=hoy.weekday())
        domingo = lunes + timedelta(days=6)

        culto = Evento.objects.create(
            iglesia=iglesia, tipo=Evento.Tipo.CULTO, titulo="Culto general",
            inicio=_en(domingo, 9), fin=_en(domingo, 11), creado_por=pastor,
        )
        for orden, (nombre, quien, estado) in enumerate(
            [
                ("Dirección", luis, Puesto.Estado.CONFIRMADO),
                ("Alabanza", carmen, Puesto.Estado.CONFIRMADO),
                ("Lectura", daniel, Puesto.Estado.PENDIENTE),
                ("Ofrenda", pedro, Puesto.Estado.CONFIRMADO),
                ("Predicación", pastor, Puesto.Estado.CONFIRMADO),
                ("Ujieres", juan, Puesto.Estado.PENDIENTE),
            ]
        ):
            Puesto.objects.create(evento=culto, nombre=nombre, orden=orden, asignado=quien, estado=estado)

        miercoles = lunes + timedelta(days=2)
        Evento.objects.create(
            iglesia=iglesia, tipo=Evento.Tipo.ORACION, titulo="Culto de oración",
            inicio=_en(miercoles, 19), fin=_en(miercoles, 20, 30), creado_por=pastor,
        )
        viernes = lunes + timedelta(days=4)
        Evento.objects.create(
            iglesia=iglesia, tipo=Evento.Tipo.VIGILIA, titulo="Vigilia", inicio=_en(viernes, 22), creado_por=pastor
        )
        sabado = lunes + timedelta(days=5)
        ayuno = Evento.objects.create(
            iglesia=iglesia, tipo=Evento.Tipo.AYUNO, titulo="Cadena de ayuno", ministerio=intercesion,
            inicio=_en(sabado, 6), fin=_en(sabado, 22), visible_oyentes=False, creado_por=pastor,
        )
        quienes = [rosa, ana, marta, carmen, pastor, copastor, None, None]
        for i, quien in enumerate(quienes):
            TurnoAyuno.objects.create(evento=ayuno, inicio=_en(sabado, 6 + 2 * i), fin=_en(sabado, 8 + 2 * i), usuario=quien)

        for i, quien in enumerate([daniel, rosa, pedro, carmen, luis, ana, None]):
            TurnoTarea.objects.create(
                iglesia=iglesia, tipo=TurnoTarea.Tipo.LIMPIEZA, ministerio=limpieza,
                fecha=lunes + timedelta(days=i), asignado=quien, creado_por=carmen,
            )
        for semanas, (quien, platillo) in enumerate([(daniel, ""), (rosa, "Enchiladas"), (pedro, "Pozole"), (None, "")]):
            TurnoTarea.objects.create(
                iglesia=iglesia, tipo=TurnoTarea.Tipo.TALENTO, ministerio=talentos,
                fecha=sabado + timedelta(weeks=semanas), asignado=quien, comentario=platillo, creado_por=marta,
            )

        anuncio_damas = Anuncio.objects.create(
            iglesia=iglesia, titulo="Semana de damas", para_toda_la_iglesia=False,
            fecha_evento=_en(lunes + timedelta(days=7), 19), vence=lunes + timedelta(days=11), publicado_por=pastor,
        )
        anuncio_damas.ministerios.add(damas)
        Anuncio.objects.create(
            iglesia=iglesia, titulo="Campaña evangelística", visible_oyentes=True,
            fecha_evento=_en(lunes + timedelta(days=19), 17), vence=lunes + timedelta(days=19), publicado_por=pastor,
        )

        self.stdout.write(self.style.SUCCESS("Iglesia de prueba lista."))
        self.stdout.write(f"  Código para oyentes: {iglesia.codigo}")
        self.stdout.write(f"  Contraseña de todas las cuentas: {CLAVE}")
        self.stdout.write("  Pastor: 5500000001 · Copastor: 5500000002 · Daniel (miembro): 5500000003 · Carmen (líder de limpieza): 5500000006")
