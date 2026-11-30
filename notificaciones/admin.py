from django.contrib import admin

from nucleo.admin import DeMiIglesiaAdmin

from .models import Dispositivo


@admin.register(Dispositivo)
class DispositivoAdmin(DeMiIglesiaAdmin):
    campo_iglesia = "usuario__iglesia"
    list_display = ("usuario", "creado", "ultimo_uso")
    readonly_fields = ("usuario", "token", "creado", "ultimo_uso")

    def has_add_permission(self, request):
        return False
