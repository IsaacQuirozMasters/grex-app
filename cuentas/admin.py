from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils import timezone
from simple_history.admin import SimpleHistoryAdmin

from nucleo.admin import DeMiIglesiaAdmin

from .forms import UsuarioCambioForm, UsuarioCreacionForm
from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(DeMiIglesiaAdmin, SimpleHistoryAdmin, UserAdmin):
    form = UsuarioCambioForm
    add_form = UsuarioCreacionForm
    ordering = ("first_name", "last_name")
    list_display = ("nombre_visible", "telefono", "rol", "aprobado", "iglesia")
    list_filter = ("aprobado", "rol")
    search_fields = ("first_name", "last_name", "telefono")
    actions = ["aprobar_cuentas"]

    fieldsets = (
        (None, {"fields": ("telefono", "password")}),
        ("Datos personales", {"fields": ("first_name", "last_name", "email", "fecha_nacimiento")}),
        ("Iglesia", {"fields": ("iglesia", "rol", "aprobado", "consentimiento_privacidad")}),
        ("Cumpleaños", {"fields": ("mostrar_cumpleanos", "mostrar_anio_nacimiento")}),
        ("Acceso al panel", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("telefono", "first_name", "last_name", "iglesia", "rol", "usable_password", "password1", "password2")}),
    )
    readonly_fields = ("consentimiento_privacidad",)

    def get_readonly_fields(self, request, obj=None):
        campos = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            # Un pastor no puede convertirse ni convertir a nadie en superusuario.
            campos += ["is_superuser", "user_permissions"]
        return campos

    @admin.action(description="Aprobar las cuentas seleccionadas")
    def aprobar_cuentas(self, request, queryset):
        actualizadas = queryset.filter(aprobado=False).update(aprobado=True)
        self.message_user(request, f"Se aprobaron {actualizadas} cuentas ({timezone.localdate():%d/%m/%Y}).")
