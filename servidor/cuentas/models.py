from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from simple_history.models import HistoricalRecords


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _crear(self, telefono, password, **extra):
        if not telefono:
            raise ValueError("El teléfono es obligatorio.")
        usuario = self.model(telefono=telefono, **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, telefono, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(telefono, password, **extra)

    def create_superuser(self, telefono, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("aprobado", True)
        return self._crear(telefono, password, **extra)


class Usuario(AbstractUser):
    """Un hermano o hermana con cuenta en la app.

    Se inicia sesión con el número de celular porque muchos hermanos no usan
    correo. Los oyentes no tienen cuenta: entran con el código de la iglesia.
    """

    class Rol(models.TextChoices):
        PASTOR = "pastor", "Pastor"
        COPASTOR = "copastor", "Copastor"
        MIEMBRO = "miembro", "Miembro"

    username = None  # usamos el teléfono en su lugar
    telefono = models.CharField(
        "teléfono",
        max_length=20,
        unique=True,
        help_text="A 10 dígitos, por ejemplo 9981234567. Se usa para iniciar sesión.",
    )
    iglesia = models.ForeignKey(
        "iglesias.Iglesia",
        on_delete=models.PROTECT,
        null=True,
        blank=True,  # solo el administrador técnico puede no tener iglesia
        related_name="usuarios",
        verbose_name="iglesia",
    )
    rol = models.CharField("rol", max_length=10, choices=Rol.choices, default=Rol.MIEMBRO)
    aprobado = models.BooleanField(
        "aprobado",
        default=False,
        help_text="Las cuentas nuevas no ven nada hasta que un pastor las aprueba.",
    )
    consentimiento_privacidad = models.DateTimeField(
        "aceptó el aviso de privacidad",
        null=True,
        blank=True,
        help_text="Los datos de fe y de salud son sensibles: se guarda cuándo dio su consentimiento.",
    )
    version_aviso_privacidad = models.CharField(
        "versión del aviso aceptado",
        max_length=20,
        blank=True,
        help_text="Qué versión del aviso de privacidad aceptó, como constancia del consentimiento.",
    )
    fecha_nacimiento = models.DateField("fecha de nacimiento", null=True, blank=True)
    mostrar_cumpleanos = models.BooleanField(
        "mostrar cumpleaños en el calendario",
        default=False,
        help_text="Cada quien decide si su cumpleaños aparece.",
    )
    mostrar_anio_nacimiento = models.BooleanField("mostrar el año", default=False)

    # Bitácora de cambios. Nunca guardamos la contraseña en el historial.
    historial = HistoricalRecords(excluded_fields=["password", "last_login"])

    USERNAME_FIELD = "telefono"
    REQUIRED_FIELDS = ["first_name"]

    objects = UsuarioManager()

    class Meta:
        verbose_name = "persona"
        verbose_name_plural = "personas"
        ordering = ["first_name", "last_name"]

    @property
    def es_pastoral(self):
        return self.rol in {self.Rol.PASTOR, self.Rol.COPASTOR}

    @property
    def nombre_visible(self):
        return self.get_full_name() or self.telefono

    def __str__(self):
        return self.nombre_visible
