from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from nucleo.admin import DeMiIglesiaAdmin

from .models import Anuncio


@admin.register(Anuncio)
class AnuncioAdmin(DeMiIglesiaAdmin, SimpleHistoryAdmin):
    list_display = ("titulo", "para_toda_la_iglesia", "visible_oyentes", "vence", "creado")
    list_filter = ("para_toda_la_iglesia", "visible_oyentes")
    search_fields = ("titulo",)
    filter_horizontal = ("ministerios",)

    def save_model(self, request, obj, form, change):
        if not change and not obj.publicado_por_id:
            obj.publicado_por = request.user
        super().save_model(request, obj, form, change)
