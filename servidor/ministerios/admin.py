from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from nucleo.admin import DeMiIglesiaAdmin, DeMiIglesiaInline

from .models import Membresia, Ministerio


class MembresiaInline(DeMiIglesiaInline):
    model = Membresia
    extra = 1
    autocomplete_fields = ("usuario",)


@admin.register(Ministerio)
class MinisterioAdmin(DeMiIglesiaAdmin):
    list_display = ("nombre", "tipo", "iglesia")
    list_filter = ("tipo",)
    search_fields = ("nombre",)
    inlines = [MembresiaInline]


@admin.register(Membresia)
class MembresiaAdmin(DeMiIglesiaAdmin, SimpleHistoryAdmin):
    campo_iglesia = "ministerio__iglesia"
    list_display = ("usuario", "ministerio", "rol")
    list_filter = ("rol", "ministerio")
    autocomplete_fields = ("usuario",)
