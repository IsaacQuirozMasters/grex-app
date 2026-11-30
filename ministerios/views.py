from rest_framework import serializers, viewsets

from nucleo.vistas import DeMiIglesiaMixin

from .models import Ministerio


class MinisterioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ministerio
        fields = ("id", "nombre", "tipo", "descripcion")


class MinisterioViewSet(DeMiIglesiaMixin, viewsets.ReadOnlyModelViewSet):
    """GET /api/ministerios/ — los ministerios de mi iglesia."""

    queryset = Ministerio.objects.all()
    serializer_class = MinisterioSerializer
    pagination_class = None
