from rest_framework import generics, mixins, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from nucleo.permisos import EsPastoral
from notificaciones.servicio import enviar

from .models import Usuario
from .serializers import PendienteSerializer, RegistroSerializer, YoSerializer


class IniciarSesionView(ObtainAuthToken):
    """POST /api/auth/token/ con {"telefono": "9981234567", "password": "…"}.

    Devuelve el token que la app manda después en cada petición, en el
    encabezado «Authorization: Token <token>».
    """

    throttle_classes = [AnonRateThrottle]

    def post(self, request, *args, **kwargs):
        telefono = "".join(c for c in str(request.data.get("telefono", "")) if c.isdigit())
        serializer = self.serializer_class(
            data={"username": telefono, "password": request.data.get("password", "")},
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        usuario = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=usuario)
        return Response({"token": token.key, "aprobado": usuario.aprobado})


class YoView(generics.RetrieveUpdateAPIView):
    """GET /api/yo/ — mis datos. PATCH para cambiar nombre o cumpleaños.

    Cualquier persona con sesión puede consultarlo, aunque todavía no esté
    aprobada, para que la app sepa mostrarle «tu cuenta está en revisión».
    """

    serializer_class = YoSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        datos = self.get_serializer(request.user).data
        datos["aprobado"] = request.user.aprobado
        return Response(datos)


class RegistroView(generics.CreateAPIView):
    """POST /api/registro/ — pedir una cuenta con el código de la iglesia."""

    serializer_class = RegistroSerializer
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        pastores = Usuario.objects.filter(
            iglesia=usuario.iglesia, rol__in=[Usuario.Rol.PASTOR, Usuario.Rol.COPASTOR], aprobado=True
        )
        enviar(pastores, "Nueva solicitud de cuenta", f"{usuario} pidió una cuenta en la app.")
        return Response(
            {"detalle": "Recibimos tu solicitud. Un pastor la aprobará pronto."},
            status=status.HTTP_201_CREATED,
        )


class MiembrosViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Cuentas que esperan aprobación. Solo para el pastor y el copastor.

    GET  /api/miembros/            — solicitudes pendientes
    POST /api/miembros/{id}/aprobar/
    """

    serializer_class = PendienteSerializer
    permission_classes = [EsPastoral]

    def get_queryset(self):
        return Usuario.objects.filter(iglesia=self.request.user.iglesia, aprobado=False, is_active=True)

    @action(detail=True, methods=["post"])
    def aprobar(self, request, pk=None):
        usuario = self.get_object()
        usuario.aprobado = True
        usuario.save(update_fields=["aprobado"])
        enviar([usuario], "¡Tu cuenta está lista!", "Ya puedes usar la app de la iglesia.")
        return Response({"detalle": f"Se aprobó la cuenta de {usuario}."})
