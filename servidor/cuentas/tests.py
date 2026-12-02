from io import StringIO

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



class BorrarCuentaTests(TestCase):
    """El comando que atiende una solicitud de borrado (D-024)."""

    def setUp(self):
        from datetime import timedelta

        from django.utils import timezone

        from anuncios.models import Anuncio
        from calendario.models import AvisoInasistencia, Evento, Puesto, TurnoAyuno
        from ministerios.models import Membresia
        from notificaciones.models import Dispositivo
        from nucleo.pruebas import momento
        from tareas.models import TurnoTarea

        self.d = preparar()
        d = self.d
        hoy = timezone.localdate()
        Membresia.objects.create(usuario=d.daniel, ministerio=d.limpieza)
        culto = Evento.objects.create(iglesia=d.iglesia, titulo="Culto", inicio=momento(2), creado_por=d.daniel)
        self.puesto = Puesto.objects.create(evento=culto, nombre="Lectura", asignado=d.daniel)
        self.puesto.estado = Puesto.Estado.CONFIRMADO
        self.puesto.save()  # un cambio más en la bitácora
        self.puesto_rosa = Puesto.objects.create(evento=culto, nombre="Ofrenda", asignado=d.rosa)
        AvisoInasistencia.objects.create(usuario=d.daniel, evento=culto, puesto=self.puesto, motivo="salud", comentario="Gripa")
        self.turno = TurnoTarea.objects.create(
            iglesia=d.iglesia, tipo=TurnoTarea.Tipo.LIMPIEZA, ministerio=d.limpieza, fecha=hoy,
            asignado=d.daniel, creado_por=d.carmen,
        )
        self.turno.comentario = "Pozole"
        self.turno.save()
        ayuno = Evento.objects.create(iglesia=d.iglesia, tipo=Evento.Tipo.AYUNO, titulo="Ayuno", inicio=momento(3))
        self.turno_ayuno = TurnoAyuno.objects.create(evento=ayuno, inicio=momento(3), fin=momento(3, 12), usuario=d.daniel)
        # Daniel como líder que publicó un anuncio: el anuncio es de la iglesia y se queda.
        self.anuncio = Anuncio.objects.create(iglesia=d.iglesia, titulo="Limpieza general", vence=hoy + timedelta(days=5), publicado_por=d.daniel)
        Dispositivo.objects.create(usuario=d.daniel, token="token-de-daniel")
        d.daniel.fecha_nacimiento = hoy.replace(year=1990)
        d.daniel.save()  # copia con su cumpleaños en la bitácora
        cliente_de(d.daniel)  # crea su token de la app
        # El pastor editó su cuenta en el panel: el registro guarda «Daniel» en texto.
        from django.contrib.admin.models import CHANGE, LogEntry
        from django.contrib.contenttypes.models import ContentType

        LogEntry.objects.create(
            user=d.pastor, content_type=ContentType.objects.get_for_model(Usuario), object_id=str(d.daniel.pk),
            object_repr=str(d.daniel), action_flag=CHANGE,
        )

    def _borrar(self, telefono, **opciones):
        from django.core.management import call_command

        call_command("borrar_cuenta", telefono, si=True, stdout=StringIO(), **opciones)

    def test_no_queda_rastro_de_la_persona_en_ninguna_tabla(self):
        from django.apps import apps
        from django.db.models import ForeignKey

        uid, telefono = self.d.daniel.pk, self.d.daniel.telefono
        self._borrar(telefono)

        self.assertFalse(Usuario.objects.filter(pk=uid).exists())
        # Ninguna columna que apunte a personas, en ningún modelo ni en la bitácora,
        # guarda ya su id.
        for modelo in apps.get_models():
            for campo in modelo._meta.concrete_fields:
                if isinstance(campo, ForeignKey) and campo.related_model is Usuario:
                    with self.subTest(tabla=modelo._meta.label, campo=campo.name):
                        self.assertFalse(modelo.objects.filter(**{campo.attname: uid}).exists())
        # Ni sus datos personales en las copias de la bitácora.
        self.assertFalse(Usuario.historial.filter(telefono=telefono).exists())
        self.assertFalse(Usuario.historial.filter(id=uid).exists())
        self.assertFalse(TurnoTarea_historial().filter(comentario="Pozole").exists())
        from django.contrib.admin.models import LogEntry

        self.assertFalse(LogEntry.objects.filter(object_id=str(uid)).exists())

    def test_lo_de_la_iglesia_se_queda_y_queda_libre(self):
        from anuncios.models import Anuncio
        from calendario.models import AvisoInasistencia, Puesto

        self._borrar(self.d.daniel.telefono)
        self.puesto.refresh_from_db()
        self.assertIsNone(self.puesto.asignado)
        self.assertEqual(self.puesto.estado, Puesto.Estado.PENDIENTE)  # se nota que hay que reasignarlo
        self.turno.refresh_from_db()
        self.assertIsNone(self.turno.asignado)
        self.assertEqual(self.turno.comentario, "")
        self.turno_ayuno.refresh_from_db()
        self.assertIsNone(self.turno_ayuno.usuario)  # el turno de ayuno queda libre
        self.assertTrue(Anuncio.objects.filter(pk=self.anuncio.pk, publicado_por=None).exists())
        self.assertFalse(AvisoInasistencia.objects.exists())  # su motivo de salud se fue con la cuenta

    def test_no_toca_los_datos_de_los_demas(self):
        rosa = self.d.rosa
        copias_de_rosa = Usuario.historial.filter(id=rosa.pk).count()
        self._borrar(self.d.daniel.telefono)
        self.assertEqual(Usuario.historial.filter(id=rosa.pk).count(), copias_de_rosa)
        self.puesto_rosa.refresh_from_db()
        self.assertEqual(self.puesto_rosa.asignado, rosa)
        # El turno sigue diciendo quién lo repartió (Carmen), también en la bitácora.
        self.assertTrue(TurnoTarea_historial().filter(id=self.turno.pk, creado_por_id=self.d.carmen.pk).exists())

    def test_no_borra_superusuarios_ni_inventa_cuentas(self):
        from django.core.management.base import CommandError

        admin = Usuario.objects.create_superuser(telefono="3000000001", password=CLAVE)
        with self.assertRaises(CommandError):
            self._borrar(admin.telefono)
        with self.assertRaises(CommandError):
            self._borrar("0000000000")

    def test_si_no_confirma_no_borra_nada(self):
        from unittest import mock

        from django.core.management import call_command
        from django.core.management.base import CommandError

        with mock.patch("builtins.input", return_value="otro número"), self.assertRaises(CommandError):
            call_command("borrar_cuenta", self.d.daniel.telefono, stdout=StringIO())
        self.assertTrue(Usuario.objects.filter(pk=self.d.daniel.pk).exists())


def TurnoTarea_historial():  # noqa: N802  atajo para la bitácora de turnos
    from tareas.models import TurnoTarea

    return TurnoTarea.historial
