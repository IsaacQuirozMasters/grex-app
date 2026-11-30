"""Formularios del admin adaptados a nuestro usuario (sin nombre de usuario)."""

from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import Usuario


class UsuarioCreacionForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = Usuario
        fields = ("telefono", "first_name", "last_name", "iglesia", "rol")


class UsuarioCambioForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Usuario
        fields = "__all__"
