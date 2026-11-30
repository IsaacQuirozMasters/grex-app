"""Crea el grupo «Pastores» con los permisos del panel.

Se corre una vez después de `migrate` (y otra vez si se agregan modelos):

    python manage.py preparar_grupos

Luego, en el panel, al pastor y al copastor se les marca «Es staff» y se
les agrega a este grupo. Los líderes no entran al panel: usan la app, que
les muestra solo lo de su ministerio.
"""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

APPS_DEL_PANEL = ["cuentas", "iglesias", "ministerios", "calendario", "tareas", "anuncios"]

# Dar de alta o borrar iglesias es solo del administrador técnico.
SIN_PERMISO = ["add_iglesia", "delete_iglesia"]


class Command(BaseCommand):
    help = "Crea o actualiza el grupo «Pastores» con sus permisos en el panel."

    def handle(self, *args, **opciones):
        pastores, creado = Group.objects.get_or_create(name="Pastores")
        permisos = Permission.objects.filter(content_type__app_label__in=APPS_DEL_PANEL).exclude(
            codename__in=SIN_PERMISO
        )
        pastores.permissions.set(permisos)
        accion = "Se creó" if creado else "Se actualizó"
        self.stdout.write(self.style.SUCCESS(f"{accion} el grupo «Pastores» con {permisos.count()} permisos."))
