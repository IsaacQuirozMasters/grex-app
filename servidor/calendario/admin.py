from datetime import timedelta

from django.contrib import admin
from django.db import transaction
from simple_history.admin import SimpleHistoryAdmin

from nucleo.admin import DeMiIglesiaAdmin, DeMiIglesiaInline

from .models import AvisoInasistencia, Evento, Puesto, TurnoAyuno


class PuestoInline(DeMiIglesiaInline):
    model = Puesto
    extra = 0
    fields = ("orden", "nombre", "asignado", "estado")
    autocomplete_fields = ("asignado",)


class TurnoAyunoInline(DeMiIglesiaInline):
    model = TurnoAyuno
    extra = 0
    autocomplete_fields = ("usuario",)


@admin.register(Evento)
class EventoAdmin(DeMiIglesiaAdmin, SimpleHistoryAdmin):
    list_display = ("titulo", "tipo", "inicio", "visible_oyentes")
    list_filter = ("tipo", "visible_oyentes")
    search_fields = ("titulo",)
    date_hierarchy = "inicio"
    inlines = [PuestoInline, TurnoAyunoInline]
    actions = ["copiar_a_la_semana_siguiente"]

    def save_model(self, request, obj, form, change):
        if not change and not obj.creado_por_id:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Copiar a la semana siguiente (con sus puestos)")
    def copiar_a_la_semana_siguiente(self, request, queryset):
        """Así se repiten los cultos semanales sin reglas complicadas.

        Se copian los puestos con las mismas personas pero en estado
        «pendiente», para que cada quien vuelva a confirmar.
        """
        copias = 0
        with transaction.atomic():
            for evento in queryset.prefetch_related("puestos"):
                puestos = list(evento.puestos.all())
                evento.pk = None
                evento._state.adding = True
                evento.inicio += timedelta(days=7)
                if evento.fin:
                    evento.fin += timedelta(days=7)
                evento.creado_por = request.user
                evento.save()
                Puesto.objects.bulk_create(
                    [
                        Puesto(evento=evento, nombre=p.nombre, orden=p.orden, asignado=p.asignado)
                        for p in puestos
                    ]
                )
                copias += 1
        self.message_user(request, f"Se copiaron {copias} eventos a la semana siguiente.")


@admin.register(AvisoInasistencia)
class AvisoInasistenciaAdmin(DeMiIglesiaAdmin):
    campo_iglesia = "evento__iglesia"
    list_display = ("usuario", "evento", "puesto", "motivo", "pedir_cubrir", "creado")
    list_filter = ("motivo", "pedir_cubrir")
    readonly_fields = ("usuario", "evento", "puesto", "motivo", "comentario", "pedir_cubrir", "creado")

    def has_add_permission(self, request):
        # Los avisos solo los envía la persona desde la app.
        return False
