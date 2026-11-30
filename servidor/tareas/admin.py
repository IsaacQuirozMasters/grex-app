from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from nucleo.admin import DeMiIglesiaAdmin

from .models import TurnoTarea


@admin.register(TurnoTarea)
class TurnoTareaAdmin(DeMiIglesiaAdmin, SimpleHistoryAdmin):
    list_display = ("fecha", "tipo", "asignado", "hecho", "comentario")
    list_filter = ("tipo", "hecho", "ministerio")
    date_hierarchy = "fecha"
    autocomplete_fields = ("asignado",)
    readonly_fields = ("hecho_en",)

    def save_model(self, request, obj, form, change):
        if not change and not obj.creado_por_id:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)
