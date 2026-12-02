from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from iglesias.models import Iglesia

from .models import Usuario


class PersonaBreveSerializer(serializers.ModelSerializer):
    """Lo mínimo para mostrar a alguien en una lista: id y nombre."""

    nombre = serializers.CharField(source="nombre_visible", read_only=True)

    class Meta:
        model = Usuario
        fields = ("id", "nombre")


class YoSerializer(serializers.ModelSerializer):
    """Los datos de la persona que inició sesión, con sus ministerios."""

    nombre = serializers.CharField(source="nombre_visible", read_only=True)
    iglesia = serializers.SerializerMethodField()
    ministerios = serializers.SerializerMethodField()
    es_pastoral = serializers.BooleanField(read_only=True)

    class Meta:
        model = Usuario
        fields = (
            "id",
            "nombre",
            "first_name",
            "last_name",
            "telefono",
            "rol",
            "es_pastoral",
            "iglesia",
            "ministerios",
            "fecha_nacimiento",
            "mostrar_cumpleanos",
            "mostrar_anio_nacimiento",
        )
        read_only_fields = ("telefono", "rol")

    def get_iglesia(self, usuario):
        return {"id": usuario.iglesia_id, "nombre": usuario.iglesia.nombre} if usuario.iglesia_id else None

    def get_ministerios(self, usuario):
        return [
            {"id": m.ministerio_id, "nombre": m.ministerio.nombre, "tipo": m.ministerio.tipo, "rol": m.rol}
            for m in usuario.membresias.select_related("ministerio")
        ]


class RegistroSerializer(serializers.Serializer):
    """Solicitud de cuenta nueva. Queda pendiente hasta que un pastor la apruebe."""

    codigo_iglesia = serializers.CharField(max_length=12)
    telefono = serializers.CharField(max_length=20)
    nombre = serializers.CharField(max_length=150)
    apellidos = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    acepta_aviso_privacidad = serializers.BooleanField()

    def validate_codigo_iglesia(self, valor):
        try:
            return Iglesia.objects.get(codigo=valor.strip().upper())
        except Iglesia.DoesNotExist as error:
            raise serializers.ValidationError("El código de la iglesia no es válido.") from error

    def validate_telefono(self, valor):
        telefono = "".join(c for c in valor if c.isdigit())
        if len(telefono) < 10:
            raise serializers.ValidationError("Escribe el número a 10 dígitos.")
        if Usuario.objects.filter(telefono=telefono).exists():
            raise serializers.ValidationError("Ya existe una cuenta con ese número.")
        return telefono

    def validate_acepta_aviso_privacidad(self, valor):
        # Los datos de fe y de salud son sensibles: sin consentimiento expreso no hay cuenta.
        if not valor:
            raise serializers.ValidationError("Para crear tu cuenta necesitas aceptar el aviso de privacidad.")
        return valor

    def validate(self, datos):
        validate_password(datos["password"], Usuario(telefono=datos["telefono"], first_name=datos["nombre"]))
        return datos

    @transaction.atomic
    def create(self, datos):
        return Usuario.objects.create_user(
            telefono=datos["telefono"],
            password=datos["password"],
            first_name=datos["nombre"],
            last_name=datos.get("apellidos", ""),
            iglesia=datos["codigo_iglesia"],
            aprobado=False,
            consentimiento_privacidad=timezone.now(),
            version_aviso_privacidad=settings.AVISO_PRIVACIDAD["version"],
        )


class PendienteSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(source="nombre_visible", read_only=True)

    class Meta:
        model = Usuario
        fields = ("id", "nombre", "telefono", "date_joined")
