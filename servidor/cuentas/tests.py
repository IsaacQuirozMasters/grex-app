from django.conf import settings
from django.test import TestCase, override_settings

from nucleo.pruebas import CLAVE, cliente_de, preparar

from .models import Usuario


class RegistroYAccesoTests(TestCase):
    def setUp(self):
        self.d = preparar()

    def _registro(self, **cambios):
        datos = {
            "codigo_iglesia": self.d.iglesia.codigo,
            "telefono": "998 123 4567",
            "nombre": "Laura",
            "password": "una-clave-larga-123",
            "acepta_aviso_privacidad": True,
        }
        datos.update(cambios)
        return cliente_de().post("/api/registro/", datos, format="json")

    def test_registro_sin_consentimiento_se_rechaza(self):
        respuesta = self._registro(acepta_aviso_privacidad=False)
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(Usuario.objects.filter(telefono="9981234567").exists())

    def test_registro_queda_pendiente_y_guarda_el_consentimiento(self):
        respuesta = self._registro()
        self.assertEqual(respuesta.status_code, 201)
        nueva = Usuario.objects.get(telefono="9981234567")
        self.assertFalse(nueva.aprobado)
        self.assertIsNotNone(nueva.consentimiento_privacidad)
        # Constancia de qué texto aceptó (D-024).
        self.assertEqual(nueva.version_aviso_privacidad, settings.AVISO_PRIVACIDAD["version"])
        self.assertEqual(nueva.iglesia, self.d.iglesia)

    def test_registro_con_codigo_invalido(self):
        self.assertEqual(self._registro(codigo_iglesia="NOEXISTE").status_code, 400)

    def test_cuenta_no_aprobada_no_ve_nada(self):
        respuesta = cliente_de(self.d.pendiente).get("/api/eventos/")
        self.assertEqual(respuesta.status_code, 403)

    def test_cuenta_no_aprobada_dice_que_espera_aprobacion(self):
        respuesta = cliente_de(self.d.pendiente).get("/api/eventos/")
        self.assertIn("no ha sido aprobada", respuesta.json()["detail"])

    def test_cuenta_sin_iglesia_no_ve_nada_y_lo_dice(self):
        # El administrador técnico está aprobado pero no es de ninguna iglesia.
        admin = Usuario.objects.create_superuser(telefono="9990000000", password=CLAVE, first_name="Admin")
        respuesta = cliente_de(admin).get("/api/eventos/")
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.json()["detail"], "Esta cuenta no pertenece a ninguna iglesia.")

    def test_cuenta_no_aprobada_si_puede_ver_su_estado(self):
        respuesta = cliente_de(self.d.pendiente).get("/api/yo/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(respuesta.json()["aprobado"])

    def test_iniciar_sesion_con_telefono(self):
        respuesta = cliente_de().post(
            "/api/auth/token/", {"telefono": "100-000-0003", "password": CLAVE}, format="json"
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("token", respuesta.json())

    def test_solo_los_pastores_ven_y_aprueban_solicitudes(self):
        self.assertEqual(cliente_de(self.d.daniel).get("/api/miembros/").status_code, 403)

        pastor = cliente_de(self.d.pastor)
        pendientes = pastor.get("/api/miembros/").json()["results"]
        self.assertEqual([p["id"] for p in pendientes], [self.d.pendiente.id])

        self.assertEqual(pastor.post(f"/api/miembros/{self.d.pendiente.id}/aprobar/").status_code, 200)
        self.d.pendiente.refresh_from_db()
        self.assertTrue(self.d.pendiente.aprobado)

    def test_un_pastor_no_aprueba_cuentas_de_otra_iglesia(self):
        ajeno = Usuario.objects.create_user(
            telefono="2000000002", password=CLAVE, first_name="Ajeno", iglesia=self.d.otra_iglesia
        )
        respuesta = cliente_de(self.d.pastor).post(f"/api/miembros/{ajeno.id}/aprobar/")
        self.assertEqual(respuesta.status_code, 404)

    def test_el_historial_no_guarda_contrasenas(self):
        campos = {campo.name for campo in Usuario.historial.model._meta.get_fields()}
        self.assertNotIn("password", campos)


class AvisoDePrivacidadTests(TestCase):
    def test_el_aviso_es_publico_y_dice_su_version(self):
        respuesta = self.client.get("/privacidad/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, settings.AVISO_PRIVACIDAD["version"])
        self.assertContains(respuesta, "Sensibles")

    @override_settings(AVISO_PRIVACIDAD={"version": "x", "responsable": "R", "domicilio": "", "correo": ""})
    def test_sin_domicilio_ni_correo_se_nota_que_falta(self):
        # Que no se publique por descuido un aviso incompleto sin que se vea.
        respuesta = self.client.get("/privacidad/")
        self.assertContains(respuesta, "[PENDIENTE: domicilio]")
        self.assertContains(respuesta, "[PENDIENTE: correo]")

