from rest_framework import serializers

from cuentas.models import Usuario
from cuentas.serializers import PersonaBreveSerializer
from ministerios.models import Ministerio
from nucleo.permisos import es_pastoral

from .models import TurnoTarea

# Qué tipo de ministerio reparte cada tipo de turno.
TIPO_DE_MINISTERIO = {
    TurnoTarea.Tipo.LIMPIEZA: Ministerio.Tipo.LIMPIEZA,
    TurnoTarea.Tipo.TALENTO: Ministerio.Tipo.TALENTOS,
}


class TurnoTareaSerializer(serializers.ModelSerializer):
    asignado = PersonaBreveSerializer(read_only=True)
    asignado_id = serializers.PrimaryKeyRelatedField(
        source="asignado", queryset=Usuario.objects.none(), write_only=True, required=False, allow_null=True
    )
    ministerio = serializers.PrimaryKeyRelatedField(queryset=Ministerio.objects.none())
    es_mio = serializers.SerializerMethodField()

    class Meta:
        model = TurnoTarea
        fields = ("id", "tipo", "ministerio", "fecha", "asignado", "asignado_id", "comentario", "hecho", "hecho_en", "es_mio")
        # El comentario lo escribe la persona asignada y el «hecho» se marca
        # con su propia acción, por eso aquí son de solo lectura.
        read_only_fields = ("comentario", "hecho", "hecho_en")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            self.fields["ministerio"].queryset = Ministerio.objects.filter(iglesia=request.user.iglesia)
            self.fields["asignado_id"].queryset = Usuario.objects.filter(iglesia=request.user.iglesia, aprobado=True)

    def get_es_mio(self, turno):
        return turno.asignado_id == self.context["request"].user.id

    def to_representation(self, turno):
        """Si ya se hizo solo lo ven la persona, su líder y los pastores."""
        datos = super().to_representation(turno)
        usuario = self.context["request"].user
        puede_ver = (
            turno.asignado_id == usuario.id
            or es_pastoral(usuario)
            or turno.ministerio_id in self.context.get("lidera", set())
        )
        if not puede_ver:
            datos.pop("hecho", None)
            datos.pop("hecho_en", None)
        return datos

    def validate(self, datos):
        tipo = datos.get("tipo", getattr(self.instance, "tipo", None))
        ministerio = datos.get("ministerio", getattr(self.instance, "ministerio", None))
        if tipo and ministerio and ministerio.tipo != TIPO_DE_MINISTERIO[tipo]:
            raise serializers.ValidationError(
                {"ministerio": f"Los turnos de {TurnoTarea.Tipo(tipo).label.lower()} los reparte su propio ministerio."}
            )
        return datos
