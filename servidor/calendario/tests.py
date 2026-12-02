import json

from django.test import TestCase

from nucleo.pruebas import cliente_de, momento, preparar

from .models import AvisoInasistencia, Evento, Puesto, TurnoAyuno


class CalendarioTests(TestCase):
    def setUp(self):
        self.d = preparar()
        self.culto = Evento.objects.create(
            iglesia=self.d.iglesia, tipo=Evento.Tipo.CULTO, titulo="Culto general", inicio=momento(2), fin=momento(2, 11)
        )
        self.lectura = Puesto.objects.create(evento=self.culto, nombre="Lectura", asignado=self.d.daniel)
        self.ofrenda = Puesto.objects.create(evento=self.culto, nombre="Ofrenda", asignado=self.d.rosa)
        self.privado = Evento.objects.create(
            iglesia=self.d.iglesia, tipo=Evento.Tipo.ESPECIAL, titulo="Reunión de líderes",
            inicio=momento(3), visible_oyentes=False,
        )

    # --- Oyentes ---------------------------------------------------------

    def test_el_oyente_ve_horarios_pero_nunca_nombres(self):
        respuesta = cliente_de().get(f"/api/publico/{self.d.iglesia.codigo}/agenda/")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual([e["titulo"] for e in datos["eventos"]], ["Culto general"])
        self.assertNotIn("puestos", datos["eventos"][0])
        texto = json.dumps(datos)
        for nombre in ("Daniel", "Rosa", "Pastor"):
            self.assertNotIn(nombre, texto)

    def test_el_codigo_no_distingue_mayusculas(self):
        respuesta = cliente_de().get(f"/api/publico/{self.d.iglesia.codigo.lower()}/agenda/")
        self.assertEqual(respuesta.status_code, 200)

    def test_codigo_invalido(self):
        self.assertEqual(cliente_de().get("/api/publico/NOEXISTE/agenda/").status_code, 404)

    # --- Miembros e iglesias --------------------------------------------

    def test_el_miembro_ve_los_puestos_con_nombres(self):
        eventos = cliente_de(self.d.daniel).get("/api/eventos/").json()
        culto = next(e for e in eventos if e["id"] == self.culto.id)
        puestos = {p["nombre"]: p for p in culto["puestos"]}
        self.assertEqual(puestos["Lectura"]["asignado"]["nombre"], "Daniel")
        self.assertTrue(puestos["Lectura"]["es_mio"])
        self.assertFalse(puestos["Ofrenda"]["es_mio"])

    def test_otra_iglesia_no_ve_nada(self):
        externo = cliente_de(self.d.externo)
        self.assertEqual(externo.get("/api/eventos/").json(), [])
        self.assertEqual(externo.get(f"/api/eventos/{self.culto.id}/").status_code, 404)
        self.assertEqual(externo.post(f"/api/puestos/{self.lectura.id}/confirmar/").status_code, 404)

    # --- Puestos --------------------------------------------------------

    def test_solo_la_persona_asignada_confirma_su_puesto(self):
        self.assertEqual(cliente_de(self.d.rosa).post(f"/api/puestos/{self.lectura.id}/confirmar/").status_code, 403)
        respuesta = cliente_de(self.d.daniel).post(f"/api/puestos/{self.lectura.id}/confirmar/")
        self.assertEqual(respuesta.status_code, 200)
        self.lectura.refresh_from_db()
        self.assertEqual(self.lectura.estado, Puesto.Estado.CONFIRMADO)

    def test_confirmar_queda_en_la_bitacora(self):
        antes = self.lectura.historial.count()
        cliente_de(self.d.daniel).post(f"/api/puestos/{self.lectura.id}/confirmar/")
        self.assertEqual(self.lectura.historial.count(), antes + 1)

    def test_pedir_cambio(self):
        cliente_de(self.d.daniel).post(f"/api/puestos/{self.lectura.id}/pedir-cambio/")
        self.lectura.refresh_from_db()
        self.assertEqual(self.lectura.estado, Puesto.Estado.CAMBIO_SOLICITADO)

    def test_reasignar_solo_pastores_o_lider_del_ministerio(self):
        url = f"/api/puestos/{self.lectura.id}/reasignar/"
        self.assertEqual(cliente_de(self.d.daniel).post(url, {"persona": self.d.rosa.id}).status_code, 403)
        respuesta = cliente_de(self.d.pastor).post(url, {"persona": self.d.rosa.id})
        self.assertEqual(respuesta.status_code, 200)
        self.lectura.refresh_from_db()
        self.assertEqual(self.lectura.asignado, self.d.rosa)
        self.assertEqual(self.lectura.estado, Puesto.Estado.PENDIENTE)

    def test_no_se_reasigna_a_alguien_de_otra_iglesia(self):
        respuesta = cliente_de(self.d.pastor).post(
            f"/api/puestos/{self.lectura.id}/reasignar/", {"persona": self.d.externo.id}
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_reasignar_con_persona_que_no_es_numero_da_400(self):
        respuesta = cliente_de(self.d.pastor).post(
            f"/api/puestos/{self.lectura.id}/reasignar/", {"persona": "abc"}, format="json"
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_fechas_invalidas_en_el_calendario_dan_400(self):
        cliente = cliente_de(self.d.daniel)
        for consulta in ["desde=ayer", "desde=2026-02-30", "hasta=xx", "desde=2026-12-10&hasta=2026-12-01"]:
            with self.subTest(consulta=consulta):
                self.assertEqual(cliente.get(f"/api/eventos/?{consulta}").status_code, 400)

    # --- Avisos de inasistencia ------------------------------------------

    def _avisar(self, quien, **datos):
        return cliente_de(quien).post("/api/avisos/", {"evento": self.culto.id, **datos}, format="json")

    def test_el_aviso_marca_el_puesto_como_no_asistira(self):
        respuesta = self._avisar(self.d.daniel, puesto=self.lectura.id, motivo="trabajo", pedir_cubrir=True)
        self.assertEqual(respuesta.status_code, 201)
        self.lectura.refresh_from_db()
        self.assertEqual(self.lectura.estado, Puesto.Estado.NO_ASISTIRA)

    def test_no_se_puede_avisar_por_el_puesto_de_otro(self):
        respuesta = self._avisar(self.d.daniel, puesto=self.ofrenda.id)
        self.assertEqual(respuesta.status_code, 400)

    def test_el_aviso_solo_lo_ven_la_persona_su_lider_y_los_pastores(self):
        self.culto.ministerio = self.d.intercesion  # su líder es Rosa
        self.culto.save()
        self._avisar(self.d.daniel, motivo="salud", comentario="Estoy en cama")
        self.assertEqual(AvisoInasistencia.objects.count(), 1)

        def cuantos(quien):
            return len(cliente_de(quien).get("/api/avisos/").json()["results"])

        self.assertEqual(cuantos(self.d.daniel), 1)  # quien avisó
        self.assertEqual(cuantos(self.d.pastor), 1)  # pastor
        self.assertEqual(cuantos(self.d.rosa), 1)  # líder del ministerio que organiza
        self.assertEqual(cuantos(self.d.carmen), 0)  # otra líder, de otro ministerio
        self.assertEqual(cuantos(self.d.externo), 0)  # otra iglesia

    def test_no_se_avisa_de_eventos_de_otra_iglesia(self):
        respuesta = cliente_de(self.d.externo).post("/api/avisos/", {"evento": self.culto.id}, format="json")
        self.assertEqual(respuesta.status_code, 400)

    # --- Ayunos ----------------------------------------------------------

    def test_en_el_ayuno_los_miembros_solo_ven_cuantos_turnos_hay(self):
        ayuno = Evento.objects.create(
            iglesia=self.d.iglesia, tipo=Evento.Tipo.AYUNO, titulo="Cadena de ayuno",
            ministerio=self.d.intercesion, inicio=momento(4, 6), fin=momento(4, 12),
        )
        TurnoAyuno.objects.create(evento=ayuno, inicio=momento(4, 6), fin=momento(4, 8), usuario=self.d.carmen)
        TurnoAyuno.objects.create(evento=ayuno, inicio=momento(4, 8), fin=momento(4, 10), usuario=self.d.daniel)
        TurnoAyuno.objects.create(evento=ayuno, inicio=momento(4, 10), fin=momento(4, 12))

        def ayuno_visto_por(quien):
            eventos = cliente_de(quien).get("/api/eventos/").json()
            return next(e for e in eventos if e["id"] == ayuno.id)["ayuno"]

        visto_por_daniel = ayuno_visto_por(self.d.daniel)
        self.assertEqual((visto_por_daniel["cubiertos"], visto_por_daniel["total"]), (2, 3))
        self.assertNotIn("turnos", visto_por_daniel)
        self.assertEqual(len(visto_por_daniel["mis_turnos"]), 1)
        self.assertNotIn("Carmen", json.dumps(visto_por_daniel))

        self.assertIn("turnos", ayuno_visto_por(self.d.pastor))
        self.assertIn("turnos", ayuno_visto_por(self.d.rosa))  # líder de intercesión
