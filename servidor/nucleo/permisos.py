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
    mensaje_sin_iglesia = "Esta cuenta no pertenece a ninguna iglesia."

    def has_permission(self, request, view):
        usuario = request.user
        if not (usuario and usuario.is_authenticated and getattr(usuario, "aprobado", False)):
            return False
        if not getattr(usuario, "iglesia_id", None):
            # Pasa con el administrador técnico (superusuario): está aprobado pero
            # no es de ninguna iglesia. Sin este mensaje la app le decía «no ha
            # sido aprobada», y eso confunde. DRF crea un permiso nuevo en cada
            # petición, así que cambiar el mensaje aquí no afecta a otras.
            self.message = self.mensaje_sin_iglesia
            return False
        return True


class EsPastoral(EsMiembroAprobado):
    message = "Solo el pastor o el copastor pueden hacer esto."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and es_pastoral(request.user)
