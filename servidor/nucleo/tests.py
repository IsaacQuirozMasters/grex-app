from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from cuentas.models import Usuario


class CargarDemoTests(TestCase):
    def test_pastor_y_copastor_quedan_en_el_grupo_pastores(self):
        # Las pruebas corren con DEBUG=False, por eso va --forzar.
        call_command("cargar_demo", forzar=True, stdout=StringIO())
        for telefono in ["5500000001", "5500000002"]:
            persona = Usuario.objects.get(telefono=telefono)
            self.assertTrue(persona.is_staff)
            self.assertTrue(persona.groups.filter(name="Pastores").exists())
        # Los demás no entran al panel.
        daniel = Usuario.objects.get(telefono="5500000003")
        self.assertFalse(daniel.groups.exists())
