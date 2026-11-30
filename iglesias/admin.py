from django.contrib import admin

from .models import Iglesia


@admin.register(Iglesia)
class IglesiaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "codigo", "zona_horaria", "creada")
    search_fields = ("nombre", "codigo")

    def get_queryset(self, request):
        consulta = super().get_queryset(request)
        if request.user.is_superuser:
            return consulta
        return consulta.filter(pk=getattr(request.user, "iglesia_id", None))

    def has_add_permission(self, request):
        # Solo el administrador técnico da de alta iglesias nuevas.
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
