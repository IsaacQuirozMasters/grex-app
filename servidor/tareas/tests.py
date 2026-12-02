from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from nucleo.pruebas import cliente_de, preparar

from .models import TurnoTarea


class TurnosTests(TestCase):
    def setUp(self):
        self.d = preparar()
        self.hoy = timezone.localdate()
        self.turno = TurnoTarea.objects.create(
            iglesia=self.d.iglesia, tipo=TurnoTarea.Tipo.LIMPIEZA, ministerio=self.d.limpieza,
            fecha=self.hoy, asignado=self.d.daniel, hecho=True,
        )

    def _turno_visto_por(self, quien):
        turnos = cliente_de(quien).get("/api/tareas/").json()
        return next(t for t in turnos if t["id"] == self.turno.id)

    def test_si_ya_se_hizo_solo_lo_ven_la_persona_su_lider_y_los_pastores(self):
        visto_por_rosa = self._turno_visto_por(self.d.rosa)
        self.assertEqual(visto_por_rosa["asignado"]["nombre"], "Daniel")  # el rol sí es público
        self.assertNotIn("hecho", visto_por_rosa)

        for quien in (self.d.daniel, self.d.carmen, self.d.pastor):
            self.assertTrue(self._turno_visto_por(quien)["hecho"])

    def test_solo_el_lider_o_los_pastores_reparten_turnos(self):
        datos = {"tipo": "limpieza", "ministerio": self.d.limpieza.id, "fecha": str(self.hoy), "asignado_id": self.d.rosa.id}
        self.assertEqual(cliente_de(self.d.daniel).post("/api/tareas/", datos, format="json").status_code, 403)
        self.assertEqual(cliente_de(self.d.carmen).post("/api/tareas/", datos, format="json").status_code, 201)
        self.assertEqual(cliente_de(self.d.pastor).post("/api/tareas/", datos, format="json").status_code, 201)

    def test_la_lider_de_limpieza_no_reparte_talentos(self):
        datos = {"tipo": "talento", "ministerio": self.d.talentos.id, "fecha": str(self.hoy)}
        self.assertEqual(cliente_de(self.d.carmen).post("/api/tareas/", datos, format="json").status_code, 403)

    def test_el_tipo_debe_coincidir_con_el_ministerio(self):
        datos = {"tipo": "talento", "ministerio": self.d.limpieza.id, "fecha": str(self.hoy)}
        self.assertEqual(cliente_de(self.d.carmen).post("/api/tareas/", datos, format="json").status_code, 400)

    def test_no_se_asigna_a_alguien_de_otra_iglesia(self):
        datos = {"tipo": "limpieza", "ministerio": self.d.limpieza.id, "fecha": str(self.hoy), "asignado_id": self.d.externo.id}
        self.assertEqual(cliente_de(self.d.carmen).post("/api/tareas/", datos, format="json").status_code, 400)

    def test_marcar_hecho(self):
        url = f"/api/tareas/{self.turno.id}/hecho/"
        self.assertEqual(cliente_de(self.d.rosa).post(url, {"hecho": False}, format="json").status_code, 403)
        respuesta = cliente_de(self.d.daniel).post(url, {"hecho": False}, format="json")
        self.assertEqual(respuesta.status_code, 200)
        self.turno.refresh_from_db()
        self.assertFalse(self.turno.hecho)
        self.assertIsNone(self.turno.hecho_en)

    def test_solo_la_persona_escribe_que_va_a_cocinar(self):
        talento = TurnoTarea.objects.create(
            iglesia=self.d.iglesia, tipo=TurnoTarea.Tipo.TALENTO, ministerio=self.d.talentos,
            fecha=self.hoy, asignado=self.d.daniel,
        )
        url = f"/api/tareas/{talento.id}/comentario/"
        self.assertEqual(cliente_de(self.d.rosa).post(url, {"comentario": "Tamales"}, format="json").status_code, 403)
        self.assertEqual(cliente_de(self.d.daniel).post(url, {"comentario": "Tamales"}, format="json").status_code, 200)
        talento.refresh_from_db()
        self.assertEqual(talento.comentario, "Tamales")

    def test_copiar_la_semana(self):
        lunes = self.hoy - timedelta(days=self.hoy.weekday())
        TurnoTarea.objects.filter(pk=self.turno.pk).update(fecha=lunes)
        TurnoTarea.objects.create(
            iglesia=self.d.iglesia, tipo=TurnoTarea.Tipo.LIMPIEZA, ministerio=self.d.limpieza,
            fecha=lunes + timedelta(days=1), asignado=self.d.rosa,
        )
        url = "/api/tareas/copiar-semana/"
        datos = {"ministerio": self.d.limpieza.id, "semana": str(lunes)}
        self.assertEqual(cliente_de(self.d.daniel).post(url, datos, format="json").status_code, 403)

        respuesta = cliente_de(self.d.carmen).post(url, datos, format="json")
        self.assertEqual(respuesta.json()["copiados"], 2)
        copiados = TurnoTarea.objects.filter(fecha__gte=lunes + timedelta(days=7))
        self.assertEqual(sorted(t.fecha for t in copiados), [lunes + timedelta(days=7), lunes + timedelta(days=8)])
        self.assertFalse(any(t.hecho for t in copiados))

        # Una segunda vez no duplica nada.
        self.assertEqual(cliente_de(self.d.carmen).post(url, datos, format="json").json()["copiados"], 0)

    def test_copiar_semana_con_datos_invalidos_da_400(self):
        url = "/api/tareas/copiar-semana/"
        carmen = cliente_de(self.d.carmen)
        self.assertEqual(carmen.post(url, {"ministerio": "abc"}, format="json").status_code, 400)
        datos = {"ministerio": self.d.limpieza.id, "semana": "2026-02-30"}
        self.assertEqual(carmen.post(url, datos, format="json").status_code, 400)
