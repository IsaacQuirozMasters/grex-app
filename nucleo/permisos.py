"""Reglas de quién puede hacer qué.

Todas las reglas viven en el servidor (decisión D-005). La app de Android
puede esconder botones, pero quien decide es siempre este código: aunque
alguien modifique la app, el servidor no le entrega lo que no le toca.

La tabla completa de permisos está en docs/PERMISOS.md.
"""

from rest_framework.permissions import BasePermission


def es_pastoral(usuario):
    """Pastor o copastor: ven y administran todo lo de su iglesia."""
    return bool(
        usuario
        and usuario.is_authenticated
        and getattr(usuario, "es_pastoral", False)
    )


def ministerios_que_lidera(usuario):
    """Ids de los ministerios donde el usuario es líder."""
    if not usuario or not usuario.is_authenticated:
        return set()
    # Import aquí para evitar importaciones circulares entre apps.
    from ministerios.models import Membresia

    return set(
        Membresia.objects.filter(usuario=usuario, rol=Membresia.Rol.LIDER).values_list(
            "ministerio_id", flat=True
        )
    )


def ministerios_donde_esta(usuario):
    """Ids de todos los ministerios del usuario, como líder o como miembro."""
    if not usuario or not usuario.is_authenticated:
        return set()
    from ministerios.models import Membresia

    return set(Membresia.objects.filter(usuario=usuario).values_list("ministerio_id", flat=True))


def es_lider_de(usuario, ministerio_id):
    return ministerio_id is not None and ministerio_id in ministerios_que_lidera(usuario)


class EsMiembroAprobado(BasePermission):
    """Permiso por defecto de toda la API.

    Pide sesión iniciada, cuenta aprobada por un pastor y que la persona
    pertenezca a una iglesia. Las cuentas nuevas esperan aprobación.
    """

    message = "Tu cuenta todavía no ha sido aprobada por un pastor."

    def has_permission(self, request, view):
        usuario = request.user
        return bool(
            usuario
            and usuario.is_authenticated
            and getattr(usuario, "aprobado", False)
            and getattr(usuario, "iglesia_id", None)
        )


class EsPastoral(EsMiembroAprobado):
    message = "Solo el pastor o el copastor pueden hacer esto."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and es_pastoral(request.user)
