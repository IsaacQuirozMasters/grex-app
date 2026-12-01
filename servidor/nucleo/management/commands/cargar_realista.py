"""Carga una iglesia de prueba con datos parecidos a los de una iglesia real.

A diferencia de `cargar_demo` (una sola semana, como el mockup), aquí hay
siete semanas (dos pasadas y cuatro por venir), veinte personas, todos los
tipos de evento, puestos en todos sus estados, avisos de inasistencia,
turnos hechos y pendientes, cumpleaños y anuncios vigentes y vencidos:

    python manage.py cargar_realista
    python manage.py cargar_realista --reiniciar   # la borra y la vuelve a crear

Es otra iglesia, con sus propias cuentas (celulares 55100000xx), así que
también sirve para comprobar que una iglesia no ve los datos de otra.
Solo corre con DEBUG=True, para no meter datos falsos en el servidor real.

Reglas que respeta, igual que la app: no hay menores, no se registra dinero de
los talentos y cada quien decide si muestra su cumpleaños.
"""

from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from anuncios.models import Anuncio
from calendario.models import AvisoInasistencia, Evento, Puesto, TurnoAyuno
from cuentas.models import Usuario
from iglesias.models import Iglesia
from ministerios.models import Membresia, Ministerio
from tareas.models import TurnoTarea

NOMBRE_IGLESIA = "Iglesia de prueba realista"
CLAVE = "demo-iglesia-2026"
SEMANAS = range(-2, 5)  # dos semanas pasadas, la actual y cuatro por venir

# Orden del culto dominical. Cada lista dice quién tiene el puesto en cada
# semana, de la -2 a la 4 (siete semanas). None = puesto sin asignar.
PUESTOS_DEL_CULTO = [
    ("Dirección", ["miguel", "andres", "hector", "raul", "miguel", "hector", "raul"]),
    ("Alabanza", ["gabriel", "sofia", "samuel", "gabriel", "sofia", "samuel", "gabriel"]),
    ("Lectura", ["rebeca", "tomas", "andres", "claudia", "veronica", "alejandra", None]),
    ("Oración", ["patricia", "veronica", "rebeca", "patricia", "claudia", "veronica", "patricia"]),
    ("Ofrenda", ["raul", "hector", "miguel", "andres", "raul", "miguel", "hector"]),
    ("Predicación", ["pastor", "pastor", "pastor", "copastora", "pastor", "jorge", "pastor"]),
    ("Ujieres", ["fernando", "samuel", "fernando", "tomas", "fernando", "andres", None]),
]

# Estados de la semana actual y la siguiente, puesto por puesto, para que se
# vean todos los casos. Las semanas pasadas quedan confirmadas y las
# siguientes, pendientes.
P, C, X, N = (
    Puesto.Estado.PENDIENTE,
    Puesto.Estado.CONFIRMADO,
    Puesto.Estado.CAMBIO_SOLICITADO,
    Puesto.Estado.NO_ASISTIRA,
)
ESTADOS_POR_SEMANA = {
    0: [C, C, P, X, C, C, N],
    1: [C, P, C, P, P, C, P],
}


def _en(dia, hora, minuto=0):
    return timezone.make_aware(datetime.combine(dia, time(hora, minuto)))


def _proximo(hoy, mes, dia):
    """La próxima vez que cae esa fecha, contando hoy."""
    fecha = date(hoy.year, mes, dia)
    return fecha if fecha >= hoy else date(hoy.year + 1, mes, dia)


class Command(BaseCommand):
    help = "Crea una iglesia de prueba con siete semanas de datos parecidos a los reales."

    def add_arguments(self, parser):
        parser.add_argument("--forzar", action="store_true", help="Correrlo aunque DEBUG sea False.")
        parser.add_argument("--reiniciar", action="store_true", help="Borra esta iglesia de prueba y la vuelve a crear.")

    @transaction.atomic
    def handle(self, *args, **opciones):
        if not settings.DEBUG and not opciones["forzar"]:
            raise CommandError("Solo se corre con DEBUG=True (o con --forzar si estás seguro).")
        anterior = Iglesia.objects.filter(nombre=NOMBRE_IGLESIA).first()
        if anterior:
            if not opciones["reiniciar"]:
                raise CommandError("La iglesia de prueba realista ya existe. Usa --reiniciar para crearla de nuevo.")
            # Las personas protegen a su iglesia (on_delete=PROTECT): se borran primero.
            Usuario.objects.filter(iglesia=anterior).delete()
            anterior.delete()

        self.iglesia = Iglesia.objects.create(nombre=NOMBRE_IGLESIA)
        self.hoy = timezone.localdate()
        self.lunes = self.hoy - timedelta(days=self.hoy.weekday())

        self._personas()
        self._ministerios()
        self._cultos_dominicales()
        self._oracion_y_ensayos()
        self._vigilias_y_ayuno()
        self._campana_y_especiales()
        self._turnos()
        self._anuncios()
        self._resumen()

    # ------------------------------------------------------------------ personas

    def _personas(self):
        def cumple_en(dias, anio):
            fecha = self.hoy + timedelta(days=dias)
            if (fecha.month, fecha.day) == (2, 29):
                fecha -= timedelta(days=1)
            return fecha.replace(year=anio)

        # (clave, nombre, apellido, rol, datos extra). Todos son mayores de edad.
        lista = [
            ("pastor", "Roberto", "Méndez", Usuario.Rol.PASTOR, {"is_staff": True}),
            ("copastora", "Elena", "Castillo", Usuario.Rol.COPASTOR, {"is_staff": True}),
            ("andres", "Andrés", "Ruiz", Usuario.Rol.MIEMBRO, {}),
            ("lucia", "Lucía", "Hernández", Usuario.Rol.MIEMBRO, {}),
            ("marisol", "Marisol", "Vega", Usuario.Rol.MIEMBRO,
             {"fecha_nacimiento": cumple_en(5, 1968), "mostrar_cumpleanos": True}),
            ("gabriel", "Gabriel", "Torres", Usuario.Rol.MIEMBRO, {}),
            ("patricia", "Patricia", "Ramos", Usuario.Rol.MIEMBRO, {}),
            ("jorge", "Jorge", "Salinas", Usuario.Rol.MIEMBRO, {}),
            ("daniela", "Daniela", "Ortiz", Usuario.Rol.MIEMBRO,
             {"fecha_nacimiento": cumple_en(12, 2001), "mostrar_cumpleanos": True, "mostrar_anio_nacimiento": True}),
            ("fernando", "Fernando", "Aguilar", Usuario.Rol.MIEMBRO, {}),
            ("sofia", "Sofía", "Navarro", Usuario.Rol.MIEMBRO, {}),
            ("miguel", "Miguel Ángel", "Cruz", Usuario.Rol.MIEMBRO, {}),
            ("rebeca", "Rebeca", "Flores", Usuario.Rol.MIEMBRO, {}),
            ("tomas", "Tomás", "Jiménez", Usuario.Rol.MIEMBRO, {}),
            ("alejandra", "Alejandra", "Morales", Usuario.Rol.MIEMBRO, {}),
            # Raúl tiene fecha de nacimiento pero no quiere mostrarla: no debe aparecer.
            ("raul", "Raúl", "Domínguez", Usuario.Rol.MIEMBRO,
             {"fecha_nacimiento": cumple_en(8, 1975), "mostrar_cumpleanos": False}),
            ("veronica", "Verónica", "Silva", Usuario.Rol.MIEMBRO,
             {"fecha_nacimiento": cumple_en(20, 1980), "mostrar_cumpleanos": True}),
            ("hector", "Héctor", "Peña", Usuario.Rol.MIEMBRO, {}),
            ("claudia", "Claudia", "Reyes", Usuario.Rol.MIEMBRO, {}),
            ("samuel", "Samuel", "Ibarra", Usuario.Rol.MIEMBRO, {}),
        ]
        self.p = {}
        for numero, (clave, nombre, apellido, rol, extra) in enumerate(lista, start=1):
            self.p[clave] = Usuario.objects.create_user(
                telefono=f"55100000{numero:02d}",
                password=CLAVE,
                first_name=nombre,
                last_name=apellido,
                iglesia=self.iglesia,
                rol=rol,
                aprobado=True,
                consentimiento_privacidad=timezone.now(),
                **extra,
            )
        # Una solicitud nueva que espera aprobación del pastor.
        Usuario.objects.create_user(
            telefono="5510000021", password=CLAVE, first_name="Laura", last_name="Campos",
            iglesia=self.iglesia, consentimiento_privacidad=timezone.now(),
        )
        # Igual que cargar_demo: sin el grupo, los pastores verían el panel vacío.
        call_command("preparar_grupos", stdout=self.stdout)
        Group.objects.get(name="Pastores").user_set.add(self.p["pastor"], self.p["copastora"])

    def _ministerios(self):
        def ministerio(nombre, tipo, lider, miembros):
            m = Ministerio.objects.create(iglesia=self.iglesia, nombre=nombre, tipo=tipo)
            Membresia.objects.create(usuario=self.p[lider], ministerio=m, rol=Membresia.Rol.LIDER)
            for clave in miembros:
                Membresia.objects.create(usuario=self.p[clave], ministerio=m)
            return m

        T = Ministerio.Tipo
        self.m = {
            "limpieza": ministerio("Limpieza", T.LIMPIEZA, "lucia",
                                   ["sofia", "rebeca", "andres", "claudia", "alejandra", "veronica", "hector", "raul"]),
            "talentos": ministerio("Talentos", T.TALENTOS, "marisol",
                                   ["sofia", "andres", "veronica", "alejandra", "claudia", "rebeca"]),
            "alabanza": ministerio("Alabanza", T.ALABANZA, "gabriel", ["sofia", "samuel"]),
            "intercesion": ministerio("Intercesión", T.INTERCESION, "patricia", ["veronica", "rebeca", "claudia"]),
            "damas": ministerio("Damas", T.DAMAS, "alejandra",
                                ["lucia", "marisol", "patricia", "sofia", "rebeca", "veronica", "claudia"]),
            # Jóvenes: solo adultos jóvenes. En la app no hay menores.
            "jovenes": ministerio("Jóvenes", T.JOVENES, "daniela", ["samuel", "tomas", "sofia"]),
            "evangelismo": ministerio("Evangelismo", T.EVANGELISMO, "jorge", ["andres", "miguel", "hector"]),
            "ujieres": ministerio("Ujieres", T.OTRO, "fernando", ["samuel", "tomas", "andres"]),
        }

    # ------------------------------------------------------------------ eventos

    def _evento(self, tipo, titulo, inicio, fin=None, ministerio=None, visible=True, descripcion=""):
        return Evento.objects.create(
            iglesia=self.iglesia, tipo=tipo, titulo=titulo, descripcion=descripcion, inicio=inicio, fin=fin,
            ministerio=self.m.get(ministerio), visible_oyentes=visible, creado_por=self.p["pastor"],
        )

    def _aviso(self, clave, evento, puesto=None, motivo="", comentario="", pedir_cubrir=False):
        AvisoInasistencia.objects.create(
            usuario=self.p[clave], evento=evento, puesto=puesto,
            motivo=motivo, comentario=comentario, pedir_cubrir=pedir_cubrir,
        )

    def _cultos_dominicales(self):
        M = AvisoInasistencia.Motivo
        for indice, semana in enumerate(SEMANAS):
            domingo = self.lunes + timedelta(weeks=semana, days=6)
            culto = self._evento(Evento.Tipo.CULTO, "Culto dominical", _en(domingo, 10), _en(domingo, 12))
            for orden, (nombre, quienes) in enumerate(PUESTOS_DEL_CULTO):
                clave = quienes[indice]
                if semana < 0:
                    estado = C
                elif semana in ESTADOS_POR_SEMANA:
                    estado = ESTADOS_POR_SEMANA[semana][orden]
                else:
                    estado = P
                # Hace dos domingos Tomás avisó que no podría leer.
                if semana == -1 and nombre == "Lectura":
                    estado = N
                puesto = Puesto.objects.create(
                    evento=culto, nombre=nombre, orden=orden,
                    asignado=self.p[clave] if clave else None, estado=estado,
                )
                if estado == N:
                    if semana == -1:
                        self._aviso(clave, culto, puesto, motivo=M.SALUD)
                    else:
                        self._aviso(clave, culto, puesto, motivo=M.TRABAJO,
                                    comentario="Me tocó turno doble en el trabajo.", pedir_cubrir=True)

    def _oracion_y_ensayos(self):
        M = AvisoInasistencia.Motivo
        quien_dirige = ["patricia", "veronica", "rebeca", "claudia"]
        for indice, semana in enumerate(SEMANAS):
            miercoles = self.lunes + timedelta(weeks=semana, days=2)
            oracion = self._evento(Evento.Tipo.ORACION, "Culto de oración", _en(miercoles, 19), _en(miercoles, 20, 30),
                                   ministerio="intercesion")
            Puesto.objects.create(
                evento=oracion, nombre="Dirige la oración", asignado=self.p[quien_dirige[indice % 4]],
                estado=C if semana < 1 else P,
            )
            if semana == -1:
                self._aviso("hector", oracion, motivo=M.VIAJE, comentario="Estaré en Puebla con mi familia.")
            if semana == 0:
                self._aviso("alejandra", oracion, motivo=M.NO_DECIR)
            if semana == 1:
                # Andrés es la cuenta principal de prueba: así ve uno de sus propios avisos.
                self._aviso("andres", oracion, motivo=M.TRABAJO, comentario="Salgo tarde del trabajo ese día.")

            # Ensayo de alabanza los jueves, solo para el ministerio. No en la
            # semana de la campaña, que usa el jueves, ni en Nochebuena o fin de año.
            jueves = self.lunes + timedelta(weeks=semana, days=3)
            dias_de_fiesta = (_proximo(self.hoy, 12, 24), _proximo(self.hoy, 12, 31))
            if semana >= 0 and semana != 1 and jueves not in dias_de_fiesta:
                self._evento(Evento.Tipo.ESPECIAL, "Ensayo de alabanza", _en(jueves, 19), _en(jueves, 21),
                             ministerio="alabanza", visible=False)

    def _vigilias_y_ayuno(self):
        for semana in (-2, 2):
            viernes = self.lunes + timedelta(weeks=semana, days=4)
            self._evento(Evento.Tipo.VIGILIA, "Vigilia de oración", _en(viernes, 22),
                         _en(viernes + timedelta(days=1), 2), ministerio="intercesion")

        # Cadena de ayuno el sábado después de la vigilia. Sin nombres públicos (D-008).
        sabado = self.lunes + timedelta(weeks=2, days=5)
        ayuno = self._evento(Evento.Tipo.AYUNO, "Cadena de ayuno por las familias", _en(sabado, 6), _en(sabado, 18),
                             ministerio="intercesion", visible=False,
                             descripcion="Turnos de dos horas. Escoge el tuyo con la hermana Patricia.")
        for i, clave in enumerate(["patricia", "veronica", "andres", None, "pastor", None]):
            TurnoAyuno.objects.create(
                evento=ayuno, inicio=_en(sabado, 6 + 2 * i), fin=_en(sabado, 8 + 2 * i),
                usuario=self.p[clave] if clave else None,
            )

    def _campana_y_especiales(self):
        # Campaña evangelística: jueves, viernes y sábado de la semana que entra.
        inicio_campana = self.lunes + timedelta(weeks=1, days=3)
        for noche in range(3):
            dia = inicio_campana + timedelta(days=noche)
            hora = 17 if noche == 2 else 19
            campana = self._evento(Evento.Tipo.CAMPANA, f"Campaña evangelística · Noche {noche + 1}",
                                   _en(dia, hora), _en(dia, hora + 2), ministerio="evangelismo",
                                   descripcion="En la explanada frente al templo. Invita a tus vecinos.")
            Puesto.objects.create(evento=campana, nombre="Predicación", asignado=self.p["jorge"],
                                  estado=C if noche == 0 else P)
            Puesto.objects.create(evento=campana, nombre="Alabanza", orden=1, asignado=self.p["gabriel"], estado=C)

        for semana in (0, 3):
            sabado = self.lunes + timedelta(weeks=semana, days=5)
            self._evento(Evento.Tipo.ESPECIAL, "Reunión de jóvenes", _en(sabado, 18), _en(sabado, 20),
                         ministerio="jovenes")

        martes = self.lunes + timedelta(weeks=1, days=1)
        self._evento(Evento.Tipo.ESPECIAL, "Reunión de damas", _en(martes, 18), _en(martes, 19, 30),
                     ministerio="damas", visible=False)

        navidad = _proximo(self.hoy, 12, 24)
        self._evento(Evento.Tipo.ESPECIAL, "Cena de Nochebuena", _en(navidad, 19), _en(navidad, 22),
                     descripcion="Trae un platillo para compartir.")
        fin_de_anio = _proximo(self.hoy, 12, 31)
        self._evento(Evento.Tipo.ESPECIAL, "Culto de fin de año", _en(fin_de_anio, 22),
                     _en(fin_de_anio + timedelta(days=1), 0, 30))

    # ------------------------------------------------------------------ turnos

    def _turnos(self):
        # Limpieza los miércoles y sábados, antes de cada culto.
        rotacion = ["lucia", "sofia", "rebeca", "andres", "claudia", "andres",
                    "veronica", "hector", "raul", "lucia", "sofia", "rebeca", "alejandra", None]
        dias = [self.lunes + timedelta(weeks=s, days=d) for s in SEMANAS for d in (2, 5)]
        for dia, clave in zip(dias, rotacion):
            # Lo pasado quedó hecho, salvo un turno de Rebeca que nadie marcó.
            hecho = dia < self.hoy and not (clave == "rebeca" and dia < self.lunes)
            TurnoTarea.objects.create(
                iglesia=self.iglesia, tipo=TurnoTarea.Tipo.LIMPIEZA, ministerio=self.m["limpieza"], fecha=dia,
                asignado=self.p[clave] if clave else None, hecho=hecho,
                hecho_en=_en(dia, 17) if hecho else None, creado_por=self.p["lucia"],
            )

        # Talentos: cada domingo alguien cocina para vender después del culto.
        # Solo se anota qué va a cocinar; el dinero no se registra (D-015).
        talentos = [("marisol", "Tamales verdes"), ("sofia", "Arroz con pollo"), ("andres", ""),
                    ("veronica", "Chiles rellenos"), ("alejandra", ""), ("claudia", "Pozole rojo"), (None, "")]
        for semana, (clave, platillo) in zip(SEMANAS, talentos):
            domingo = self.lunes + timedelta(weeks=semana, days=6)
            hecho = domingo < self.hoy
            TurnoTarea.objects.create(
                iglesia=self.iglesia, tipo=TurnoTarea.Tipo.TALENTO, ministerio=self.m["talentos"], fecha=domingo,
                asignado=self.p[clave] if clave else None, comentario=platillo, hecho=hecho,
                hecho_en=_en(domingo, 13) if hecho else None, creado_por=self.p["marisol"],
            )

    # ------------------------------------------------------------------ anuncios

    def _anuncios(self):
        def anuncio(titulo, vence, cuerpo="", fecha=None, ministerios=(), oyentes=False):
            a = Anuncio.objects.create(
                iglesia=self.iglesia, titulo=titulo, cuerpo=cuerpo, fecha_evento=fecha, vence=vence,
                para_toda_la_iglesia=not ministerios, visible_oyentes=oyentes, publicado_por=self.p["pastor"],
            )
            a.ministerios.set([self.m[c] for c in ministerios])

        jueves_campana = self.lunes + timedelta(weeks=1, days=3)
        sabado_ayuno = self.lunes + timedelta(weeks=2, days=5)
        navidad = _proximo(self.hoy, 12, 24)
        fin_de_anio = _proximo(self.hoy, 12, 31)

        anuncio("Campaña evangelística", jueves_campana + timedelta(days=2), fecha=_en(jueves_campana, 19),
                cuerpo="Tres noches de predicación y alabanza. Invita a tus vecinos.", oyentes=True)
        anuncio("Cena de Nochebuena", navidad, fecha=_en(navidad, 19),
                cuerpo="Trae un platillo para compartir. El intercambio de regalos es opcional.", oyentes=True)
        anuncio("Culto de fin de año", fin_de_anio, fecha=_en(fin_de_anio, 22), oyentes=True)
        anuncio("Limpieza general del templo", self.lunes + timedelta(days=5),
                cuerpo="Este sábado a las 9:00. Trae guantes si tienes.")
        anuncio("Vigilia y cadena de ayuno", sabado_ayuno, ministerios=["intercesion"],
                cuerpo="Vigilia el viernes y ayuno el sábado. Escoge tu turno con la hermana Patricia.")
        anuncio("Reunión de damas", self.lunes + timedelta(weeks=1, days=1), ministerios=["damas"],
                fecha=_en(self.lunes + timedelta(weeks=1, days=1), 18))
        anuncio("Retiro de jóvenes", self.lunes + timedelta(weeks=4, days=6), ministerios=["jovenes"],
                cuerpo="Estamos viendo fechas para enero. Aparta tu lugar con Daniela.")
        # Ya venció: no debe aparecer en la app.
        anuncio("Inscripción a bautizos", self.lunes - timedelta(days=3))

    def _resumen(self):
        self.stdout.write(self.style.SUCCESS(f"{NOMBRE_IGLESIA} lista."))
        self.stdout.write(f"  Código para oyentes: {self.iglesia.codigo}")
        self.stdout.write(f"  Contraseña de todas las cuentas: {CLAVE}")
        self.stdout.write("  Pastor Roberto: 5510000001 · Copastora Elena: 5510000002")
        self.stdout.write("  Andrés (miembro con más cosas): 5510000003 · Lucía (líder de limpieza): 5510000004")
        self.stdout.write("  Patricia (líder de intercesión, ve los nombres del ayuno): 5510000007")
        self.stdout.write("  Laura (solicitud por aprobar): 5510000021")
