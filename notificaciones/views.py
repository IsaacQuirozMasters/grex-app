from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Dispositivo


class _TokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=255)


class DispositivoView(APIView):
    """Registrar o quitar el celular para recibir notificaciones.

    POST   /api/dispositivos/  {"token": "…"} — al iniciar sesión en la app
    DELETE /api/dispositivos/  {"token": "…"} — al cerrar sesión
    """

    def post(self, request):
        datos = _TokenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        Dispositivo.objects.update_or_create(token=datos.validated_data["token"], defaults={"usuario": request.user})
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request):
        datos = _TokenSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        Dispositivo.objects.filter(token=datos.validated_data["token"], usuario=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
