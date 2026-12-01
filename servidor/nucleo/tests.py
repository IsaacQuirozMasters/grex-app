from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from anuncios.models import Anuncio
from calendario.models import AvisoInasistencia, Evento, Puesto, TurnoAyuno
from cuentas.models import Usuario
from iglesias.models import Iglesia
from nucleo.pruebas import cliente_de
from tareas.models import TurnoTarea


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


class CargarRealistaTests(TestCase):
    def setUp(self):
        call_command("cargar_realista", forzar=True, stdout=StringIO())
        self.iglesia = Iglesia.objects.get(nombre="Iglesia de prueba realista")

    def test_los_datos_pasan_las_validaciones_de_los_modelos(self):
        # clean() revisa, por ejemplo, que un aviso sea de quien tiene el puesto.
        for modelo in [Evento, Puesto, TurnoAyuno, AvisoInasistencia, TurnoTarea, Anuncio]:
            for objeto in modelo.objects.all():
                objeto.full_clean()

    def test_hay_de_todos_los_tipos_y_estados(self):
        eventos = Evento.objects.filter(iglesia=self.iglesia)
        self.assertEqual(set(eventos.values_list("tipo", flat=True)), set(Evento.Tipo.values))
        estados = Puesto.objects.filter(evento__iglesia=self.iglesia).values_list("estado", flat=True)
        self.assertEqual(set(estados), set(Puesto.Estado.values))
        self.assertEqual(set(AvisoInasistencia.objects.values_list("motivo", flat=True)), set(AvisoInasistencia.Motivo.values))

    def test_no_ve_los_datos_de_la_demo(self):
        call_command("cargar_demo", forzar=True, stdout=StringIO())
        andres = Usuario.objects.get(telefono="5510000003")
        titulos = {e["titulo"] for e in cliente_de(andres).get("/api/eventos/").json()}
        self.assertIn("Culto dominical", titulos)
        self.assertNotIn("Culto general", titulos)  # es de la iglesia de la demo

    def test_reiniciar_la_vuelve_a_crear(self):
        call_command("cargar_realista", forzar=True, reiniciar=True, stdout=StringIO())
        self.assertEqual(Iglesia.objects.filter(nombre="Iglesia de prueba realista").count(), 1)
        self.assertEqual(Usuario.objects.filter(telefono__startswith="55100000").count(), 21)
