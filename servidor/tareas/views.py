from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from ministerios.models import Ministerio
from notificaciones.servicio import enviar
from nucleo.permisos import es_pastoral, ministerios_que_lidera
from nucleo.vistas import DeMiIglesiaMixin, leer_fecha, leer_id, rango_de_fechas

from .models import TurnoTarea
from .serializers import TurnoTareaSerializer

_booleano = serializers.BooleanField()


class TurnoTareaViewSet(DeMiIglesiaMixin, viewsets.ModelViewSet):
    """Turnos de limpieza y de talentos.

    GET    /api/tareas/?desde=…&hasta=…&tipo=limpieza&mios=1
    POST   /api/tareas/                     — el líder reparte un turno
    PATCH  /api/tareas/{id}/                — el líder cambia fecha o persona
    DELETE /api/tareas/{id}/
    POST   /api/tareas/{id}/hecho/          — {"hecho": true}  persona o líder
    POST   /api/tareas/{id}/comentario/     — {"comentario": "Pozole"}  la persona
    POST   /api/tareas/copiar-semana/       — {"ministerio": id, "semana": "2026-11-30"}
    """

    queryset = TurnoTarea.objects.select_related("asignado", "ministerio")
    serializer_class = TurnoTareaSerializer
    pagination_class = None

    def get_queryset(self):
        consulta = super().get_queryset()
        if self.action == "list":
            desde, hasta = rango_de_fechas(self.request)
            consulta = consulta.filter(fecha__gte=desde, fecha__lte=hasta)
            if tipo := self.request.query_params.get("tipo"):
                consulta = consulta.filter(tipo=tipo)
            if self.request.query_params.get("mios") in {"1", "true", "si"}:
                consulta = consulta.filter(asignado=self.request.user)
        return consulta

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        contexto["lidera"] = ministerios_que_lidera(self.request.user)
        return contexto

    def _puede_administrar(self, ministerio_id):
        usuario = self.request.user
        return es_pastoral(usuario) or ministerio_id in ministerios_que_lidera(usuario)

    def _exigir_administrar(self, ministerio_id):
        if not self._puede_administrar(ministerio_id):
            raise PermissionDenied("Solo el líder de este ministerio o los pastores pueden repartir turnos.")

    def perform_create(self, serializer):
        self._exigir_administrar(serializer.validated_data["ministerio"].id)
        turno = serializer.save(iglesia=self.request.user.iglesia, creado_por=self.request.user)
        self._avisar(turno)

    def perform_update(self, serializer):
        self._exigir_administrar(serializer.instance.ministerio_id)
        nuevo_ministerio = serializer.validated_data.get("ministerio")
        if nuevo_ministerio:
            self._exigir_administrar(nuevo_ministerio.id)
        asignado_antes = serializer.instance.asignado_id
        turno = serializer.save()
        if turno.asignado_id != asignado_antes:
            self._avisar(turno)

    def perform_destroy(self, instance):
        self._exigir_administrar(instance.ministerio_id)
        instance.delete()

    def _avisar(self, turno):
        if turno.asignado:
            enviar(
                [turno.asignado],
                f"Te toca {turno.get_tipo_display().lower()}",
                f"El {turno.fecha:%d/%m}. Sin hora fija.",
            )

    @action(detail=True, methods=["post"])
    def hecho(self, request, pk=None):
        turno = self.get_object()
        if turno.asignado_id != request.user.id and not self._puede_administrar(turno.ministerio_id):
            raise PermissionDenied("Solo la persona asignada o su líder pueden marcarlo.")
        valor = _booleano.to_internal_value(request.data.get("hecho", True))
        turno.hecho = valor
        turno.hecho_en = timezone.now() if valor else None
        turno.save(update_fields=["hecho", "hecho_en"])
        return Response(self.get_serializer(turno).data)

    @action(detail=True, methods=["post"])
    def comentario(self, request, pk=None):
        turno = self.get_object()
        if turno.asignado_id != request.user.id:
            raise PermissionDenied("Solo la persona asignada puede escribir el comentario.")
        texto = str(request.data.get("comentario", "")).strip()
        if len(texto) > 200:
            raise ValidationError({"comentario": "Máximo 200 caracteres."})
        turno.comentario = texto
        turno.save(update_fields=["comentario"])
        return Response(self.get_serializer(turno).data)

    @action(detail=False, methods=["post"], url_path="copiar-semana")
    def copiar_semana(self, request):
        """Copia el rol de una semana (de lunes a domingo) a la siguiente.

        Es lo que hace la casilla «Repetir este rol cada semana». No pisa los
        días que ya tienen turno en la semana siguiente.
        """
        ministerio = Ministerio.objects.filter(
            pk=leer_id(request.data.get("ministerio"), "ministerio"), iglesia=request.user.iglesia
        ).first()
        if ministerio is None:
            raise ValidationError({"ministerio": "No encontramos ese ministerio en tu iglesia."})
        self._exigir_administrar(ministerio.id)
        semana = request.data.get("semana")
        dia = leer_fecha(str(semana)) if semana else timezone.localdate()
        lunes = dia - timedelta(days=dia.weekday())
        domingo = lunes + timedelta(days=6)

        origen = TurnoTarea.objects.filter(ministerio=ministerio, fecha__gte=lunes, fecha__lte=domingo)
        ocupados = set(
            TurnoTarea.objects.filter(
                ministerio=ministerio, fecha__gte=lunes + timedelta(days=7), fecha__lte=domingo + timedelta(days=7)
            ).values_list("fecha", flat=True)
        )
        nuevos = []
        with transaction.atomic():
            for turno in origen:
                fecha_nueva = turno.fecha + timedelta(days=7)
                if fecha_nueva in ocupados:
                    continue
                nuevos.append(
                    TurnoTarea.objects.create(
                        iglesia=turno.iglesia,
                        tipo=turno.tipo,
                        ministerio=ministerio,
                        fecha=fecha_nueva,
                        asignado=turno.asignado,
                        creado_por=request.user,
                    )
                )
        return Response({"copiados": len(nuevos), "turnos": self.get_serializer(nuevos, many=True).data})
