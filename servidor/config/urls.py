"""Rutas del servidor.

/admin/  — panel web para el pastor, el copastor y el administrador técnico.
/api/    — lo que usa la app de Android. La lista completa está en el README.
"""

from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import include, path, re_path
from django.views.static import serve
from rest_framework.routers import DefaultRouter

from anuncios.views import AnuncioViewSet
from calendario.views import AgendaPublicaView, AvisoViewSet, CumpleanosView, EventoViewSet, PuestoViewSet
from cuentas.views import IniciarSesionView, MiembrosViewSet, RegistroView, YoView
from ministerios.views import MinisterioViewSet
from notificaciones.views import DispositivoView
from tareas.views import TurnoTareaViewSet

admin.site.site_header = "Grex · Panel de la iglesia"
admin.site.site_title = "Grex"
admin.site.index_title = "Panel"



def salud(request):
    """Responde «ok» para que el hosting sepa que el servidor ya arrancó."""
    return HttpResponse("ok", content_type="text/plain")


def aviso_de_privacidad(request):
    """El aviso integral, público: la app lo enlaza al registrarse y Google Play pide su dirección."""
    return render(request, "nucleo/privacidad.html", {"aviso": settings.AVISO_PRIVACIDAD})


router = DefaultRouter()
router.register("ministerios", MinisterioViewSet, basename="ministerio")
router.register("eventos", EventoViewSet, basename="evento")
router.register("puestos", PuestoViewSet, basename="puesto")
router.register("avisos", AvisoViewSet, basename="aviso")
router.register("tareas", TurnoTareaViewSet, basename="tarea")
router.register("anuncios", AnuncioViewSet, basename="anuncio")
router.register("miembros", MiembrosViewSet, basename="miembro")

urlpatterns = [
    path("salud/", salud, name="salud"),
    path("privacidad/", aviso_de_privacidad, name="privacidad"),
    path("admin/", admin.site.urls),
    path("api/auth/token/", IniciarSesionView.as_view(), name="iniciar-sesion"),
    path("api/registro/", RegistroView.as_view(), name="registro"),
    path("api/yo/", YoView.as_view(), name="yo"),
    path("api/cumpleanos/", CumpleanosView.as_view(), name="cumpleanos"),
    path("api/dispositivos/", DispositivoView.as_view(), name="dispositivos"),
    path("api/publico/<str:codigo>/agenda/", AgendaPublicaView.as_view(), name="agenda-publica"),
    path("api/", include(router.urls)),
]

# Los flyers los sirve Django también en el servidor. Django no lo recomienda
# para mucho tráfico, pero para una iglesia alcanza y evita pagar otro servicio.
# Si un día crece, se pasan a un almacenamiento tipo S3 (django-storages) y esta
# ruta se quita. Los flyers ya son públicos: salen en la agenda de oyentes.
urlpatterns += [
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
