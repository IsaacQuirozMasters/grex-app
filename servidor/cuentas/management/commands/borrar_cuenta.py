"""Borra la cuenta de una persona y sus datos, también de la bitácora.

Es lo que se corre cuando alguien pide borrar sus datos o retira su
consentimiento (LFPDPPP; aviso de privacidad, sección 8; D-024). La ley da 20
días para responder y 15 más para cumplir:

    python manage.py borrar_cuenta 9981234567          # pide confirmación
    python manage.py borrar_cuenta 9981234567 --si     # sin preguntar

En Railway: `railway run python manage.py borrar_cuenta 9981234567`.

Qué hace, todo en una sola transacción (si algo falla, no se borra nada):

- Borra la cuenta. Con ella se van sus ministerios, sus avisos de
  inasistencia (motivo y comentario incluidos), sus celulares registrados y
  su token de la app.
- Los puestos, turnos y turnos de ayuno que tenía quedan libres, para que el
  pastor o el líder los vuelvan a asignar. Se borra lo que escribió en sus
  turnos («qué voy a cocinar»).
- Lo que publicó o creó para la iglesia (anuncios, eventos, turnos que
  repartió) se queda, pero sin su nombre: es información de la iglesia.
- En la bitácora (D-013) borra las copias de sus datos personales y quita su
  id de los cambios de los demás. La historia de la iglesia se conserva,
  pero ya no se puede saber que esa persona estuvo ahí.

Lo que el comando no puede borrar: las copias de respaldo cifradas, que R2
elimina a los 30 días (D-025), como dice el aviso.
"""

from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from anuncios.models import Anuncio
from calendario.models import Evento, Puesto
from cuentas.models import Usuario
from ministerios.models import Membresia
from tareas.models import TurnoTarea


class Command(BaseCommand):
    help = "Borra la cuenta de una persona y sus datos personales, también de la bitácora."

    def add_arguments(self, parser):
        parser.add_argument("telefono", help="Celular con el que se registró la persona.")
        parser.add_argument("--si", action="store_true", help="No pedir confirmación.")

    def handle(self, *args, telefono, si, **opciones):
        telefono = "".join(c for c in telefono if c.isdigit())
        usuario = Usuario.objects.filter(telefono=telefono).select_related("iglesia").first()
        if usuario is None:
            raise CommandError(f"No hay ninguna cuenta con el celular {telefono}.")
        if usuario.is_superuser:
            # Borrar al administrador técnico dejaría el panel sin dueño: se hace a mano.
            raise CommandError("Esa cuenta es de un administrador técnico (superusuario); no se borra con este comando.")

        self.stdout.write(f"Cuenta: {usuario.nombre_visible} · {usuario.telefono} · {usuario.iglesia or 'sin iglesia'}")
        if usuario.es_pastoral:
            otros = Usuario.objects.filter(
                iglesia=usuario.iglesia, rol__in=[Usuario.Rol.PASTOR, Usuario.Rol.COPASTOR], aprobado=True
            ).exclude(pk=usuario.pk)
            if not otros.exists():
                self.stdout.write(self.style.WARNING("Es el único pastor de su iglesia: nadie más podrá aprobar cuentas."))

        if not si:
            respuesta = input("Esto no se puede deshacer. Escribe el celular otra vez para confirmar: ")
            if "".join(c for c in respuesta if c.isdigit()) != telefono:
                raise CommandError("No coincide. No se borró nada.")

        with transaction.atomic():
            resumen = self._borrar(usuario)

        self.stdout.write(self.style.SUCCESS("Listo. Se borró la cuenta y sus datos personales."))
        for linea in resumen:
            self.stdout.write(f"  · {linea}")
        self.stdout.write(
            "Las copias de respaldo cifradas se eliminan solas a los 30 días. "
            "Responde a la persona que su solicitud quedó atendida."
        )

    def _borrar(self, usuario):
        uid = usuario.pk
        historico = lambda modelo: modelo.historial.model  # noqa: E731  la tabla de bitácora de cada modelo

        # --- Datos de la iglesia que se quedan, sin la persona --------------
        # Lo que escribió en sus turnos es suyo: se borra antes de soltarlos.
        TurnoTarea.objects.filter(asignado_id=uid).update(comentario="")
        puestos = Puesto.objects.filter(asignado_id=uid)
        puestos_liberados = puestos.count()
        # Un puesto sin persona vuelve a «pendiente», para que se note que hay que reasignarlo.
        puestos.update(asignado=None, estado=Puesto.Estado.PENDIENTE)

        avisos = usuario.avisos.count()
        ministerios = usuario.membresias.count()
        usuario.delete()

        # --- Bitácora ---------------------------------------------------------
        # Se limpia después de borrar: el propio borrado agrega copias marcadas
        # como «borrado» de la cuenta y de sus ministerios, con su nombre y
        # celular. Antes de borrar, esas copias aún no existen.
        # Copias de sus datos personales (nombre, celular, cumpleaños): se borran.
        copias = historico(Usuario).objects.filter(id=uid).delete()[0]
        copias += historico(Membresia).objects.filter(usuario_id=uid).delete()[0]
        # Cambios de cosas de la iglesia: se conservan, sin su id. Estos campos
        # no tienen llave foránea en la bitácora, así que Django no los suelta solo.
        historico(Puesto).objects.filter(asignado_id=uid).update(asignado_id=None)
        historico(TurnoTarea).objects.filter(asignado_id=uid).update(asignado_id=None, comentario="")
        historico(TurnoTarea).objects.filter(creado_por_id=uid).update(creado_por_id=None)
        historico(Evento).objects.filter(creado_por_id=uid).update(creado_por_id=None)
        historico(Anuncio).objects.filter(publicado_por_id=uid).update(publicado_por_id=None)
        # history_user («quién hizo el cambio») sí tiene llave con SET_NULL: lo suelta el borrado.

        # El registro del panel guarda el nombre de la cuenta en texto cuando un
        # pastor la editó; las acciones que hizo la propia persona se borran con ella.
        tipo_usuario = ContentType.objects.get_for_model(Usuario)
        LogEntry.objects.filter(content_type=tipo_usuario, object_id=str(uid)).delete()

        return [
            f"{ministerios} ministerio(s) y {avisos} aviso(s) de inasistencia borrados",
            f"{puestos_liberados} puesto(s) quedaron libres para reasignar",
            f"{copias} copia(s) de sus datos borradas de la bitácora",
        ]
