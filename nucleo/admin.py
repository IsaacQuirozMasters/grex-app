"""Base para el admin de Django, que sirve de panel web para los pastores.

El admin es el panel de la Fase 1 (decisión D-001): ahí se dan de alta
miembros, ministerios, cultos y puestos mientras se construyen las pantallas
de líderes en la app. Cada pastor solo ve y edita lo de su propia iglesia;
el superusuario (el administrador técnico) ve todas.
"""

from django.contrib import admin


class DeMiIglesiaAdmin(admin.ModelAdmin):
    campo_iglesia = "iglesia"

    def _iglesia(self, request):
        return getattr(request.user, "iglesia", None)

    def get_queryset(self, request):
        consulta = super().get_queryset(request)
        if request.user.is_superuser:
            return consulta
        return consulta.filter(**{self.campo_iglesia: self._iglesia(request)})

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            modelo = db_field.related_model
            if db_field.name == "iglesia":
                # Un pastor solo puede elegir su propia iglesia (ya viene marcada).
                kwargs["queryset"] = modelo._default_manager.filter(pk=getattr(self._iglesia(request), "pk", None))
                kwargs["initial"] = self._iglesia(request)
            elif any(campo.name == "iglesia" for campo in modelo._meta.get_fields()):
                # Personas, ministerios y eventos: solo los de su iglesia.
                kwargs["queryset"] = modelo._default_manager.filter(iglesia=self._iglesia(request))
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            modelo = db_field.related_model
            if any(campo.name == "iglesia" for campo in modelo._meta.get_fields()):
                kwargs["queryset"] = modelo._default_manager.filter(iglesia=self._iglesia(request))
        return super().formfield_for_manytomany(db_field, request, **kwargs)


class DeMiIglesiaInline(admin.TabularInline):
    """Lo mismo que DeMiIglesiaAdmin, para las tablas dentro de otra (inlines)."""

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            modelo = db_field.related_model
            if any(campo.name == "iglesia" for campo in modelo._meta.get_fields()):
                kwargs["queryset"] = modelo._default_manager.filter(iglesia=getattr(request.user, "iglesia", None))
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
