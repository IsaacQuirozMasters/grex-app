from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from nucleo.pruebas import cliente_de, preparar

from .models import Anuncio


class AnunciosTests(TestCase):
    def setUp(self):
        self.d = preparar()
        self.hoy = timezone.localdate()
        self.para_damas = Anuncio.objects.create(
            iglesia=self.d.iglesia, titulo="Semana de damas", para_toda_la_iglesia=False,
            vence=self.hoy + timedelta(days=7), publicado_por=self.d.pastor,
        )
        self.para_damas.ministerios.add(self.d.damas)
        self.para_todos = Anuncio.objects.create(
            iglesia=self.d.iglesia, titulo="Campaña", vence=self.hoy + timedelta(days=7), publicado_por=self.d.pastor
        )
        self.vencido = Anuncio.objects.create(
            iglesia=self.d.iglesia, titulo="Vigilia pasada", vence=self.hoy - timedelta(days=1)
        )

    def _titulos(self, quien):
        return {a["titulo"] for a in cliente_de(quien).get("/api/anuncios/").json()["results"]}

    def test_cada_quien_ve_lo_que_le_toca(self):
        self.assertEqual(self._titulos(self.d.rosa), {"Semana de damas", "Campaña"})  # Rosa está en damas
        self.assertEqual(self._titulos(self.d.daniel), {"Campaña"})
        self.assertEqual(self._titulos(self.d.pastor), {"Semana de damas", "Campaña"})
        self.assertEqual(self._titulos(self.d.externo), set())

    def test_primero_los_que_vencen_antes(self):
        Anuncio.objects.create(
            iglesia=self.d.iglesia, titulo="Limpieza del sábado", vence=self.hoy + timedelta(days=2),
            publicado_por=self.d.pastor,
        )
        titulos = [a["titulo"] for a in cliente_de(self.d.daniel).get("/api/anuncios/").json()["results"]]
        self.assertEqual(titulos[0], "Limpieza del sábado")

    def test_los_vencidos_no_aparecen(self):
        self.assertNotIn("Vigilia pasada", self._titulos(self.d.pastor))

    def _publicar(self, quien, **datos):
        base = {"titulo": "Aviso", "vence": str(self.hoy + timedelta(days=3))}
        base.update(datos)
        return cliente_de(quien).post("/api/anuncios/", base, format="json")

    def test_un_miembro_no_publica(self):
        self.assertEqual(self._publicar(self.d.daniel).status_code, 403)

    def test_la_lider_solo_publica_para_su_ministerio(self):
        self.assertEqual(self._publicar(self.d.carmen).status_code, 403)  # para toda la iglesia
        self.assertEqual(
            self._publicar(self.d.carmen, para_toda_la_iglesia=False, ministerios=[self.d.damas.id]).status_code, 403
        )
        self.assertEqual(
            self._publicar(self.d.carmen, para_toda_la_iglesia=False, ministerios=[self.d.limpieza.id]).status_code, 201
        )

    def test_los_oyentes_solo_ven_anuncios_para_toda_la_iglesia(self):
        respuesta = self._publicar(
            self.d.pastor, para_toda_la_iglesia=False, ministerios=[self.d.damas.id], visible_oyentes=True
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_no_se_publica_con_fecha_vencida(self):
        self.assertEqual(self._publicar(self.d.pastor, vence=str(self.hoy - timedelta(days=1))).status_code, 400)

    def test_solo_el_autor_o_los_pastores_lo_cambian(self):
        respuesta = cliente_de(self.d.rosa).patch(f"/api/anuncios/{self.para_damas.id}/", {"titulo": "Otro"}, format="json")
        self.assertEqual(respuesta.status_code, 403)
