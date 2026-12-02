from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from cuentas.models import Usuario
from ministerios.models import Membresia
from notificaciones.servicio import enviar
from nucleo.permisos import es_pastoral, ministerios_donde_esta, ministerios_que_lidera
from nucleo.vistas import DeMiIglesiaMixin

from .models import Anuncio
from .serializers import AnuncioSerializer


class AnuncioViewSet(DeMiIglesiaMixin, viewsets.ModelViewSet):
    """Anuncios.

    GET  /api/anuncios/ — los vigentes que me tocan (los de toda la iglesia y
                          los de mis ministerios). Los pastores ven todos.
    POST /api/anuncios/ — pastores: para cualquiera. Líderes: solo para sus
                          ministerios. Acepta un flyer como archivo (multipart).
    """

    queryset = Anuncio.objects.select_related("publicado_por").prefetch_related("ministerios")
    serializer_class = AnuncioSerializer

    def get_queryset(self):
        # Primero los que vencen antes: lo más urgente queda arriba. El panel
        # conserva su orden (los más nuevos primero) porque no pasa por aquí.
        consulta = super().get_queryset().order_by("vence", "-creado")
        usuario = self.request.user
        if self.action in {"list", "retrieve"}:
            consulta = consulta.filter(vence__gte=timezone.localdate())
        if es_pastoral(usuario):
            return consulta
        return consulta.filter(
            Q(para_toda_la_iglesia=True)
            | Q(ministerios__in=ministerios_donde_esta(usuario))
            | Q(publicado_por=usuario)
        ).distinct()

    def _exigir_destino_permitido(self, para_toda_la_iglesia, ministerios):
        """Un líder publica solo para sus ministerios (D-016); los pastores, para quien sea.

        Se revisa al crear y también al editar: si no, un líder podría crear
        un anuncio para su ministerio y luego cambiarlo a toda la iglesia.
        """
        usuario = self.request.user
        if es_pastoral(usuario):
            return
        lidera = ministerios_que_lidera(usuario)
        if not lidera:
            raise PermissionDenied("Solo los pastores y los líderes pueden publicar anuncios.")
        destino = {m.id for m in ministerios}
        if para_toda_la_iglesia or not destino or not destino <= lidera:
            raise PermissionDenied(
                "Como líder puedes publicar solo para tus ministerios. "
                "Los anuncios para toda la iglesia los publican los pastores."
            )

    def perform_create(self, serializer):
        usuario = self.request.user
        datos = serializer.validated_data
        self._exigir_destino_permitido(datos.get("para_toda_la_iglesia", True), datos.get("ministerios", []))
        anuncio = serializer.save(iglesia=usuario.iglesia, publicado_por=usuario)
        self._avisar(anuncio)

    def _revisar_autor(self, anuncio):
        usuario = self.request.user
        if not (es_pastoral(usuario) or anuncio.publicado_por_id == usuario.id):
            raise PermissionDenied("Solo quien lo publicó o los pastores pueden cambiarlo.")

    def perform_update(self, serializer):
        anuncio = serializer.instance
        self._revisar_autor(anuncio)
        # Se revisa cómo quedará el anuncio: lo que cambia más lo que ya tenía.
        datos = serializer.validated_data
        self._exigir_destino_permitido(
            datos.get("para_toda_la_iglesia", anuncio.para_toda_la_iglesia),
            datos.get("ministerios", anuncio.ministerios.all()),
        )
        serializer.save()

    def perform_destroy(self, instance):
        self._revisar_autor(instance)
        instance.delete()

    def _avisar(self, anuncio):
        if anuncio.para_toda_la_iglesia:
            destinatarios = Usuario.objects.filter(iglesia=anuncio.iglesia, aprobado=True)
        else:
            ids = Membresia.objects.filter(ministerio__in=anuncio.ministerios.all()).values("usuario_id")
            destinatarios = Usuario.objects.filter(id__in=ids, aprobado=True)
        enviar(destinatarios.exclude(pk=anuncio.publicado_por_id), anuncio.titulo, "Nuevo anuncio en la app.")
