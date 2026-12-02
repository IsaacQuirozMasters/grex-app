from datetime import date, timedelta

from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from anuncios.models import Anuncio
from anuncios.serializers import AnuncioPublicoSerializer
from cuentas.models import Usuario
from cuentas.serializers import PersonaBreveSerializer
from iglesias.models import Iglesia
from ministerios.models import Membresia
from notificaciones.servicio import enviar
from nucleo.permisos import es_pastoral, ministerios_que_lidera
from nucleo.vistas import DeMiIglesiaMixin, leer_id, rango_de_fechas

from .models import AvisoInasistencia, Evento, Puesto
from .serializers import AvisoSerializer, EventoPublicoSerializer, EventoSerializer, PuestoSerializer


def _responsables_de(evento):
    """Quién debe enterarse de lo que pasa en un evento: pastores y líderes del ministerio."""
    filtro = Q(rol__in=[Usuario.Rol.PASTOR, Usuario.Rol.COPASTOR])
    if evento.ministerio_id:
        lideres = Membresia.objects.filter(ministerio_id=evento.ministerio_id, rol=Membresia.Rol.LIDER)
        filtro |= Q(id__in=lideres.values("usuario_id"))
    return Usuario.objects.filter(filtro, iglesia_id=evento.iglesia_id, aprobado=True).distinct()


class EventoViewSet(DeMiIglesiaMixin, viewsets.ReadOnlyModelViewSet):
    """GET /api/eventos/?desde=2026-11-30&hasta=2026-12-06 — el calendario."""

    queryset = Evento.objects.select_related("ministerio").prefetch_related(
        Prefetch("puestos", queryset=Puesto.objects.select_related("asignado")),
        "turnos_ayuno__usuario",
    )
    serializer_class = EventoSerializer
    pagination_class = None

    def get_queryset(self):
        consulta = super().get_queryset()
        if self.action == "list":
            desde, hasta = rango_de_fechas(self.request)
            consulta = consulta.filter(inicio__date__gte=desde, inicio__date__lte=hasta)
        return consulta

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        contexto["lidera"] = ministerios_que_lidera(self.request.user)
        return contexto


class PuestoViewSet(DeMiIglesiaMixin, viewsets.GenericViewSet):
    """Acciones sobre un puesto del culto.

    POST /api/puestos/{id}/confirmar/     — la persona asignada confirma
    POST /api/puestos/{id}/pedir-cambio/  — la persona asignada pide cambio
    POST /api/puestos/{id}/reasignar/     — pastor o líder: {"persona": id o null}
    """

    queryset = Puesto.objects.select_related("evento", "asignado")
    serializer_class = PuestoSerializer
    campo_iglesia = "evento__iglesia"

    def _solo_la_persona_asignada(self, puesto):
        if puesto.asignado_id != self.request.user.id:
            raise PermissionDenied("Este puesto no está asignado a ti.")

    @action(detail=True, methods=["post"])
    def confirmar(self, request, pk=None):
        puesto = self.get_object()
        self._solo_la_persona_asignada(puesto)
        puesto.estado = Puesto.Estado.CONFIRMADO
        puesto.save(update_fields=["estado"])
        return Response(self.get_serializer(puesto).data)

    @action(detail=True, methods=["post"], url_path="pedir-cambio")
    def pedir_cambio(self, request, pk=None):
        puesto = self.get_object()
        self._solo_la_persona_asignada(puesto)
        puesto.estado = Puesto.Estado.CAMBIO_SOLICITADO
        puesto.save(update_fields=["estado"])
        enviar(
            _responsables_de(puesto.evento),
            "Piden cambio de puesto",
            f"{request.user} pidió cambio en «{puesto.nombre}» de {puesto.evento.titulo}.",
        )
        return Response(self.get_serializer(puesto).data)

    @action(detail=True, methods=["post"])
    def reasignar(self, request, pk=None):
        puesto = self.get_object()
        usuario = request.user
        if not (es_pastoral(usuario) or puesto.evento.ministerio_id in ministerios_que_lidera(usuario)):
            raise PermissionDenied("Solo el pastor, el copastor o el líder del ministerio pueden reasignar.")
        persona_id = request.data.get("persona")
        nueva = None
        if persona_id not in (None, ""):
            nueva = Usuario.objects.filter(
                pk=leer_id(persona_id, "persona"), iglesia=usuario.iglesia, aprobado=True
            ).first()
            if nueva is None:
                raise ValidationError({"persona": "No encontramos a esa persona en tu iglesia."})
        puesto.asignado = nueva
        puesto.estado = Puesto.Estado.PENDIENTE
        puesto.save(update_fields=["asignado", "estado"])
        if nueva:
            enviar(
                [nueva],
                "Tienes un puesto nuevo",
                f"{puesto.nombre} en {puesto.evento.titulo}, {timezone.localtime(puesto.evento.inicio):%d/%m %H:%M}.",
            )
        return Response(self.get_serializer(puesto).data)


class AvisoViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    """Avisos de que alguien no podrá asistir.

    POST /api/avisos/ — cualquier miembro avisa de un evento (y su puesto).
    GET  /api/avisos/ — cada quien ve los suyos; pastores y líderes del
                        ministerio que organiza ven también los de su evento.
    """

    serializer_class = AvisoSerializer

    def get_queryset(self):
        usuario = self.request.user
        consulta = AvisoInasistencia.objects.filter(evento__iglesia=usuario.iglesia).select_related(
            "usuario", "evento", "puesto"
        )
        if es_pastoral(usuario):
            return consulta
        return consulta.filter(Q(usuario=usuario) | Q(evento__ministerio_id__in=ministerios_que_lidera(usuario)))

    def perform_create(self, serializer):
        aviso = serializer.save(usuario=self.request.user)
        if aviso.puesto_id:
            aviso.puesto.estado = Puesto.Estado.NO_ASISTIRA
            aviso.puesto.save(update_fields=["estado"])
        # La notificación no lleva el motivo: ese solo se ve dentro de la app.
        texto = f"{aviso.usuario} avisó que no podrá asistir a {aviso.evento.titulo}."
        if aviso.pedir_cubrir and aviso.puesto_id:
            texto += f" Pide que alguien cubra «{aviso.puesto.nombre}»."
        enviar(_responsables_de(aviso.evento).exclude(pk=aviso.usuario_id), "Aviso de inasistencia", texto)


class CumpleanosView(APIView):
    """GET /api/cumpleanos/?desde=…&hasta=… — solo de quienes decidieron mostrarlo."""

    def get(self, request):
        desde, hasta = rango_de_fechas(request)
        personas = Usuario.objects.filter(
            iglesia=request.user.iglesia, aprobado=True, mostrar_cumpleanos=True, fecha_nacimiento__isnull=False
        )
        resultado = []
        for persona in personas:
            dia = desde
            while dia <= hasta:
                nacimiento = persona.fecha_nacimiento
                if (dia.month, dia.day) == (nacimiento.month, nacimiento.day) or (
                    # Quien nació un 29 de febrero celebra el 28 en años no bisiestos.
                    (nacimiento.month, nacimiento.day) == (2, 29)
                    and (dia.month, dia.day) == (2, 28)
                    and not _es_bisiesto(dia.year)
                ):
                    resultado.append(
                        {
                            "persona": PersonaBreveSerializer(persona).data,
                            "fecha": dia,
                            "anio_nacimiento": nacimiento.year if persona.mostrar_anio_nacimiento else None,
                        }
                    )
                dia += timedelta(days=1)
        resultado.sort(key=lambda r: r["fecha"])
        return Response(resultado)


def _es_bisiesto(anio):
    try:
        date(anio, 2, 29)
    except ValueError:
        return False
    return True


class AgendaPublicaView(APIView):
    """GET /api/publico/{código}/agenda/ — lo que ve un oyente, sin cuenta.

    Devuelve los próximos 60 días de eventos marcados como visibles y los
    anuncios para oyentes. Nunca incluye puestos ni nombres de personas.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def get(self, request, codigo):
        iglesia = get_object_or_404(Iglesia, codigo=codigo.strip().upper())
        hoy = timezone.localdate()
        eventos = Evento.objects.filter(
            iglesia=iglesia,
            visible_oyentes=True,
            inicio__date__gte=hoy,
            inicio__date__lte=hoy + timedelta(days=60),
        )
        anuncios = Anuncio.objects.filter(
            iglesia=iglesia, visible_oyentes=True, para_toda_la_iglesia=True, vence__gte=hoy
        ).order_by("vence", "-creado")  # igual que en /api/anuncios/: lo más urgente primero
        return Response(
            {
                "iglesia": iglesia.nombre,
                "eventos": EventoPublicoSerializer(eventos, many=True).data,
                "anuncios": AnuncioPublicoSerializer(anuncios, many=True, context={"request": request}).data,
            },
            status=status.HTTP_200_OK,
        )
