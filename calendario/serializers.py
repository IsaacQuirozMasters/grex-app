from rest_framework import serializers

from cuentas.serializers import PersonaBreveSerializer
from nucleo.permisos import es_pastoral

from .models import AvisoInasistencia, Evento, Puesto


class PuestoSerializer(serializers.ModelSerializer):
    asignado = PersonaBreveSerializer(read_only=True)
    es_mio = serializers.SerializerMethodField()

    class Meta:
        model = Puesto
        fields = ("id", "nombre", "orden", "asignado", "estado", "es_mio")

    def get_es_mio(self, puesto):
        return puesto.asignado_id == self.context["request"].user.id


class EventoSerializer(serializers.ModelSerializer):
    """Un evento como lo ve un miembro: con puestos y nombres."""

    puestos = PuestoSerializer(many=True, read_only=True)
    ministerio = serializers.SerializerMethodField()
    ayuno = serializers.SerializerMethodField()

    class Meta:
        model = Evento
        fields = ("id", "tipo", "titulo", "descripcion", "inicio", "fin", "ministerio", "puestos", "ayuno")

    def get_ministerio(self, evento):
        if not evento.ministerio_id:
            return None
        return {"id": evento.ministerio_id, "nombre": evento.ministerio.nombre}

    def get_ayuno(self, evento):
        """En los ayunos, los miembros solo ven cuántos turnos hay cubiertos.

        Los nombres los ven los pastores y el líder del ministerio que
        organiza. Cada quien ve también sus propios turnos.
        """
        if evento.tipo != Evento.Tipo.AYUNO:
            return None
        usuario = self.context["request"].user
        turnos = list(evento.turnos_ayuno.all())
        datos = {"cubiertos": sum(1 for t in turnos if t.usuario_id), "total": len(turnos)}
        puede_ver_nombres = es_pastoral(usuario) or evento.ministerio_id in self.context.get("lidera", set())
        if puede_ver_nombres:
            datos["turnos"] = [
                {
                    "id": t.id,
                    "inicio": t.inicio,
                    "fin": t.fin,
                    "persona": PersonaBreveSerializer(t.usuario).data if t.usuario_id else None,
                }
                for t in turnos
            ]
        datos["mis_turnos"] = [{"id": t.id, "inicio": t.inicio, "fin": t.fin} for t in turnos if t.usuario_id == usuario.id]
        return datos


class EventoPublicoSerializer(serializers.ModelSerializer):
    """Un evento como lo ve un oyente: solo horario y título, nunca nombres."""

    class Meta:
        model = Evento
        fields = ("id", "tipo", "titulo", "inicio", "fin")


class AvisoSerializer(serializers.ModelSerializer):
    persona = PersonaBreveSerializer(source="usuario", read_only=True)

    class Meta:
        model = AvisoInasistencia
        fields = ("id", "persona", "evento", "puesto", "motivo", "comentario", "pedir_cubrir", "creado")
        read_only_fields = ("creado",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            # Solo se puede avisar de eventos y puestos de la propia iglesia.
            self.fields["evento"].queryset = Evento.objects.filter(iglesia=request.user.iglesia)
            self.fields["puesto"].queryset = Puesto.objects.filter(evento__iglesia=request.user.iglesia)

    def validate(self, datos):
        usuario = self.context["request"].user
        puesto = datos.get("puesto")
        if puesto and (puesto.evento_id != datos["evento"].id or puesto.asignado_id != usuario.id):
            raise serializers.ValidationError({"puesto": "Ese puesto no es tuyo en este evento."})
        return datos
