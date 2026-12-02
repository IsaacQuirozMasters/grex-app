from django.utils import timezone
from rest_framework import serializers

from cuentas.serializers import PersonaBreveSerializer
from ministerios.models import Ministerio

from .models import Anuncio


class AnuncioSerializer(serializers.ModelSerializer):
    ministerios = serializers.PrimaryKeyRelatedField(many=True, queryset=Ministerio.objects.none(), required=False)
    publicado_por = PersonaBreveSerializer(read_only=True)
    # Con multipart (cuando se sube un flyer) DRF toma una casilla que no llega
    # como «false», igual que un formulario HTML. Con el valor por defecto
    # explícito, el anuncio es para toda la iglesia igual que con JSON.
    para_toda_la_iglesia = serializers.BooleanField(default=True)

    class Meta:
        model = Anuncio
        fields = (
            "id",
            "titulo",
            "cuerpo",
            "fecha_evento",
            "para_toda_la_iglesia",
            "ministerios",
            "visible_oyentes",
            "vence",
            "flyer",
            "publicado_por",
            "creado",
        )
        read_only_fields = ("creado",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            self.fields["ministerios"].child_relation.queryset = Ministerio.objects.filter(iglesia=request.user.iglesia)

    def validate_vence(self, valor):
        if valor < timezone.localdate():
            raise serializers.ValidationError("La fecha de vencimiento ya pasó.")
        return valor

    def validate(self, datos):
        para_todos = datos.get("para_toda_la_iglesia", getattr(self.instance, "para_toda_la_iglesia", True))
        ministerios = datos.get("ministerios")
        if ministerios is None and self.instance is not None:
            ministerios = list(self.instance.ministerios.all())
        if datos.get("visible_oyentes") and not para_todos:
            raise serializers.ValidationError(
                {"visible_oyentes": "Solo los anuncios para toda la iglesia pueden verlos los oyentes."}
            )
        if not para_todos and not ministerios:
            raise serializers.ValidationError({"ministerios": "Elige a qué ministerios va dirigido."})
        return datos


class AnuncioPublicoSerializer(serializers.ModelSerializer):
    """Lo que ve un oyente de un anuncio: sin autor."""

    class Meta:
        model = Anuncio
        fields = ("id", "titulo", "cuerpo", "fecha_evento", "vence", "flyer")
