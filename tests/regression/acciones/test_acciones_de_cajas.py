"""Pruebas de principio a fin de las acciones que cogen, entregan y sueltan cajas.

Cada prueba ejecuta un plan corto y comprueba el estado que dejan las fases
``at start`` y ``at end`` de ``CogerCaja``, ``EntregarCaja`` y ``Soltar``, o el
error con que falla el plan cuando incumple una regla del dominio.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING, Any

from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    Mover,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetivos import PersonaTieneContenido
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)

if TYPE_CHECKING:
    from simulador_pddl.simulacion import InformeVerificacion

# Los contenidos y las localizaciones de los problemas de este módulo. Ni un
# contenido ni una localización cambian al ejecutar un plan, así que todas las
# pruebas pueden compartirlos.
COMIDA = Contenido("comida")
MEDICINA = Contenido("medicina")
AGUA = Contenido("agua")
CONTENIDOS = (COMIDA, MEDICINA, AGUA)
DEPOSITO = Localizacion("deposito")


class TestEntregarCajaAPersona(unittest.TestCase):
    """``CogerCaja`` y ``EntregarCaja``: una caja se entrega a una persona."""

    def test_coger_y_entregar_entrega_la_caja(self) -> None:
        """Comprueba que coger y entregar la caja da ``"VÁLIDO"`` y libera el brazo."""
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)
        persona = Persona("persona1", deposito, necesidades=COMIDA)

        objetivos = [PersonaTieneContenido(persona, COMIDA)]

        acciones = [
            CogerCaja(dron=dron, brazo=brazo, caja=caja, inicio_sim=0, duracion_sim=1),
            EntregarCaja(
                dron=dron,
                brazo=brazo,
                caja=caja,
                persona=persona,
                inicio_sim=1,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA],
            objetivos=objetivos,
        )
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(informe.veredicto, informe.VALIDO)
        self.assertIsNone(brazo.caja)

    def test_segunda_entrega_solapada_de_un_contenido_se_rechaza(self) -> None:
        """Comprueba que una persona no recibe dos veces el mismo contenido a la vez.

        Las dos acciones ``EntregarCaja`` empiezan mientras la persona todavía
        necesita la comida, ya que la necesidad solo se quita cuando termina una
        entrega. La primera en terminar entrega su caja y la segunda falla entonces.
        Su caja se queda en el brazo de su dron.
        """
        deposito = Localizacion("deposito")
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", deposito, [brazo1])
        dron2 = Dron("dron2", deposito, [brazo2])
        caja1 = Caja("caja1", deposito, COMIDA)
        caja2 = Caja("caja2", deposito, COMIDA)
        persona = Persona("persona1", deposito, necesidades=COMIDA)

        acciones = [
            CogerCaja(dron1, brazo1, caja1, inicio_sim=0, duracion_sim=1),
            CogerCaja(dron2, brazo2, caja2, inicio_sim=0, duracion_sim=1),
            EntregarCaja(dron1, brazo1, caja1, persona, inicio_sim=1, duracion_sim=2),
            EntregarCaja(dron2, brazo2, caja2, persona, inicio_sim=2, duracion_sim=2),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron1, dron2],
            cajas=[caja1, caja2],
            personas=[persona],
            contenidos=[COMIDA],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertEqual(
            informe.error,
            "la caja caja2 no se puede entregar a la persona persona1: tiene "
            "'comida', y la persona no necesita nada",
        )
        self.assertIn(caja1, persona.cajas_poseidas)
        self.assertNotIn(caja2, persona.cajas_poseidas)
        self.assertIs(brazo2.caja, caja2)
        self.assertIs(caja2.propietario_actual, dron2)

    def test_entregar_un_contenido_que_la_persona_no_necesita_falla_al_empezar(
        self,
    ) -> None:
        """Comprueba que el error dice qué tiene la caja y qué necesita la persona."""
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, MEDICINA)
        persona = Persona("persona1", deposito, necesidades=[COMIDA, AGUA])

        acciones = [
            CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
            EntregarCaja(dron, brazo, caja, persona, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=CONTENIDOS,
        )
        informe = mundo.verificar()

        self.assertEqual(
            informe.error,
            "la caja caja1 no se puede entregar a la persona persona1: tiene "
            "'medicina', y la persona necesita 'comida' y 'agua'",
        )
        self.assertFalse(acciones[1].iniciada)
        self.assertIs(brazo.caja, caja)
        self.assertEqual(persona.necesidades, [COMIDA, AGUA])

    def test_entregar_una_caja_que_el_brazo_no_sujeta_falla_al_empezar(
        self,
    ) -> None:
        """Comprueba que el error dice que el brazo no sujeta la caja que se entrega."""
        localizacion1 = Localizacion("localizacion1")
        localizacion2 = Localizacion("localizacion2")
        brazo = Brazo("brazo")
        dron = Dron("dron1", localizacion1, [brazo])
        caja = Caja("caja1", localizacion2, COMIDA)
        persona = Persona("persona1", localizacion1, necesidades=COMIDA)

        acciones = [
            EntregarCaja(dron, brazo, caja, persona, inicio_sim=0, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[localizacion1, localizacion2],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA],
        )
        informe = mundo.verificar()

        self.assertEqual(
            informe.error, "el brazo brazo no sujeta la caja caja1, está vacío"
        )
        self.assertFalse(acciones[0].iniciada)

    def test_caja_ya_entregada_no_se_puede_volver_a_entregar(self) -> None:
        """Comprueba que entregar una caja que la persona ya tiene falla al empezar.

        La primera entrega cubre la necesidad, y una persona no puede necesitar
        dos veces el mismo contenido, así que el segundo ``EntregarCaja`` falla
        porque la persona ya no lo necesita. El brazo también está vacío, pero
        la necesidad se comprueba antes. Nada cambia después del error.
        """
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)
        persona = Persona("persona1", deposito, necesidades=COMIDA)

        acciones = [
            CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
            EntregarCaja(dron, brazo, caja, persona, inicio_sim=1, duracion_sim=1),
            EntregarCaja(dron, brazo, caja, persona, inicio_sim=2, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA],
        )
        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, informe.NO_EJECUTABLE)
        self.assertEqual(
            informe.error,
            "la caja caja1 no se puede entregar a la persona persona1: tiene "
            "'comida', y la persona no necesita nada",
        )
        self.assertEqual(persona.cajas_poseidas, [caja])
        self.assertEqual(persona.necesidades, [])
        self.assertIs(caja.propietario_actual, persona)
        self.assertIsNone(brazo.caja)


class TestSoltar(unittest.TestCase):
    """``Soltar``: una caja se deja en la localización del dron."""

    def test_coger_mover_soltar_deja_la_caja_en_la_nueva_localizacion(self) -> None:
        """Comprueba que una caja soltada queda disponible en la nueva localización."""
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)

        acciones = [
            CogerCaja(dron=dron, brazo=brazo, caja=caja, inicio_sim=0, duracion_sim=1),
            Mover(
                dron=dron,
                origen=deposito,
                destino=localizacion1,
                inicio_sim=1,
                duracion_sim=1,
            ),
            Soltar(dron=dron, brazo=brazo, caja=caja, inicio_sim=2, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(caja.localizacion, localizacion1)
        self.assertEqual(caja.estado, Caja.DISPONIBLE)
        self.assertIsNone(caja.propietario_actual)
        self.assertIsNone(brazo.caja)

    def test_coger_por_otro_dron_durante_soltar_se_rechaza(self) -> None:
        """Comprueba que una caja no se puede coger mientras se está soltando.

        El dron conserva la caja hasta el final de ``Soltar``. Si otro dron
        intenta cogerla mientras tanto, el plan no es ejecutable.
        """
        deposito = Localizacion("deposito")
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", deposito, [brazo1])
        dron2 = Dron("dron2", deposito, [brazo2])
        caja = Caja("caja1", deposito, COMIDA)

        acciones = [
            CogerCaja(
                dron=dron1, brazo=brazo1, caja=caja, inicio_sim=0, duracion_sim=1
            ),
            Soltar(dron=dron1, brazo=brazo1, caja=caja, inicio_sim=1, duracion_sim=1),
            CogerCaja(
                dron=dron2, brazo=brazo2, caja=caja, inicio_sim=1.5, duracion_sim=1
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron1, dron2],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[2])
        self.assertEqual(
            informe.error,
            "la caja caja1 no se puede coger, pertenece al dron dron1",
        )

    def test_la_caja_sigue_en_el_brazo_hasta_que_termina_soltar(self) -> None:
        """Comprueba que ``Soltar`` suelta la caja cuando termina, no cuando empieza."""
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)

        acciones = [
            CogerCaja(dron=dron, brazo=brazo, caja=caja, inicio_sim=0, duracion_sim=1),
            Soltar(dron=dron, brazo=brazo, caja=caja, inicio_sim=1, duracion_sim=2),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )

        # A mitad de Soltar.
        mundo.avanzar_hasta(2.0)

        self.assertIs(brazo.caja, caja)
        self.assertEqual(caja.estado, Caja.TRANSPORTADA)
        self.assertIs(caja.propietario_actual, dron)

        mundo.avanzar_hasta(math.inf)

        self.assertIsNone(brazo.caja)
        self.assertEqual(caja.estado, Caja.DISPONIBLE)
        self.assertIsNone(caja.propietario_actual)


class TestCogerCajaQueYaEsDelDron(unittest.TestCase):
    """``CogerCaja`` de una caja que ya es del mismo dron, con otro brazo."""

    def setUp(self) -> None:
        """Crea un dron con dos brazos, una caja y un transportador en el depósito."""
        self.izquierdo = Brazo("izquierdo")
        self.derecho = Brazo("derecho")
        self.dron = Dron("dron1", DEPOSITO, [self.izquierdo, self.derecho])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

    def ejecutar(self, acciones: list[Any]) -> InformeVerificacion:
        """Ejecuta las acciones como un plan y devuelve su informe."""
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[self.transportador],
        )
        return mundo.verificar()

    def test_cogerla_mientras_la_coge_con_otro_brazo_falla_al_empezar(self) -> None:
        """Comprueba que coger una caja que ya se está cogiendo falla al empezar."""
        acciones = [
            CogerCaja(
                self.dron, self.izquierdo, self.caja, inicio_sim=0, duracion_sim=2
            ),
            CogerCaja(
                self.dron, self.derecho, self.caja, inicio_sim=0.5, duracion_sim=1
            ),
        ]
        informe = self.ejecutar(acciones)

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no puede coger la caja caja1, ya la está cogiendo o "
            "sacando de un transportador con otro brazo",
            informe.error or "",
        )
        self.assertFalse(acciones[1].iniciada)

    def test_cogerla_cuando_ya_la_sujeta_con_otro_brazo_falla_al_empezar(
        self,
    ) -> None:
        """Comprueba que el error nombra el brazo que ya sujeta la caja."""
        acciones = [
            CogerCaja(
                self.dron, self.izquierdo, self.caja, inicio_sim=0, duracion_sim=1
            ),
            CogerCaja(self.dron, self.derecho, self.caja, inicio_sim=1, duracion_sim=1),
        ]
        informe = self.ejecutar(acciones)

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no puede coger la caja caja1, "
            "ya la sujeta con el brazo izquierdo",
            informe.error or "",
        )
        self.assertIs(self.izquierdo.caja, self.caja)
        self.assertIsNone(self.derecho.caja)

    def test_cogerla_mientras_la_saca_de_un_transportador_falla_al_empezar(
        self,
    ) -> None:
        """Comprueba que coger una caja que ya se está sacando falla al empezar."""
        acciones = [
            CogerCaja(
                self.dron, self.izquierdo, self.caja, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron,
                self.izquierdo,
                self.caja,
                self.transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                self.dron,
                self.izquierdo,
                self.caja,
                self.transportador,
                inicio_sim=2,
                duracion_sim=2,
            ),
            CogerCaja(self.dron, self.derecho, self.caja, inicio_sim=3, duracion_sim=1),
        ]
        informe = self.ejecutar(acciones)

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no puede coger la caja caja1, ya la está cogiendo o "
            "sacando de un transportador con otro brazo",
            informe.error or "",
        )
        self.assertFalse(acciones[3].iniciada)


class TestBrazoOcupado(unittest.TestCase):
    """Un brazo que ya sujeta algo no puede coger otra cosa hasta soltarlo."""

    def setUp(self) -> None:
        """Crea un dron con dos brazos, dos cajas y un transportador en el depósito."""
        self.izquierdo = Brazo("izquierdo")
        self.derecho = Brazo("derecho")
        self.dron = Dron("dron1", DEPOSITO, [self.izquierdo, self.derecho])
        self.caja1 = Caja("caja1", DEPOSITO, COMIDA)
        self.caja2 = Caja("caja2", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

    def ejecutar(self, acciones: list[Any]) -> InformeVerificacion:
        """Ejecuta las acciones como un plan y devuelve su informe."""
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja1, self.caja2],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[self.transportador],
        )
        return mundo.verificar()

    def test_un_brazo_con_una_caja_no_puede_coger_otra(self) -> None:
        """Comprueba que un brazo no coge una segunda caja sin soltar la primera.

        Las dos acciones ``CogerCaja`` no se solapan, así que no las rechaza la regla
        de solapamiento: lo hace la comprobación de que el brazo está libre.
        """
        acciones = [
            CogerCaja(
                self.dron, self.izquierdo, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            CogerCaja(
                self.dron, self.izquierdo, self.caja2, inicio_sim=2, duracion_sim=1
            ),
        ]
        informe = self.ejecutar(acciones)

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[1])
        self.assertIn("el brazo izquierdo ya sujeta la caja caja1", informe.error or "")
        self.assertIs(self.izquierdo.caja, self.caja1)
        self.assertIsNone(self.caja2.propietario_actual)

    def test_un_brazo_con_un_transportador_no_puede_coger_una_caja(self) -> None:
        """Comprueba que un brazo que lleva un transportador no coge una caja."""
        acciones = [
            CogerTransportador(
                self.dron,
                self.izquierdo,
                self.transportador,
                inicio_sim=0,
                duracion_sim=1,
            ),
            CogerCaja(
                self.dron, self.izquierdo, self.caja1, inicio_sim=2, duracion_sim=1
            ),
        ]
        informe = self.ejecutar(acciones)

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[1])
        self.assertIn(
            "el brazo izquierdo ya está reservado para llevar el transportador "
            "transportador1",
            informe.error or "",
        )
        self.assertIs(self.izquierdo.transportador, self.transportador)
        self.assertIsNone(self.caja1.propietario_actual)


class TestExclusividadDeCajaEntreDrones(unittest.TestCase):
    """Una caja solo la puede manejar un dron a la vez."""

    def setUp(self) -> None:
        """Crea dos drones y una caja en la misma localización."""
        self.brazo1 = Brazo("brazo1")
        self.brazo2 = Brazo("brazo2")
        self.dron1 = Dron("dron1", DEPOSITO, [self.brazo1])
        self.dron2 = Dron("dron2", DEPOSITO, [self.brazo2])
        self.caja6 = Caja("caja6", DEPOSITO, COMIDA)

    def _objetos(self) -> dict[str, list[Any]]:
        """Devuelve los objetos del problema, sin lista de transportadores."""
        return {
            "localizaciones": [DEPOSITO],
            "drones": [self.dron1, self.dron2],
            "cajas": [self.caja6],
            "personas": [],
            "contenidos": list(CONTENIDOS),
        }

    def test_coger_solapado_la_misma_caja_se_rechaza(self) -> None:
        """Comprueba que una caja no se puede coger mientras otro dron aún la tiene.

        ``dron2`` empieza a coger ``caja6`` en t=2.1, mientras ``dron1`` todavía la
        tiene (la coge de t=2 a t=2.5, y no la suelta hasta t=2.7).
        """
        acciones = [
            CogerCaja(
                dron=self.dron1,
                brazo=self.brazo1,
                caja=self.caja6,
                inicio_sim=2,
                duracion_sim=0.5,
            ),
            Soltar(
                dron=self.dron1,
                brazo=self.brazo1,
                caja=self.caja6,
                inicio_sim=2.5,
                duracion_sim=0.2,
            ),
            CogerCaja(
                dron=self.dron2,
                brazo=self.brazo2,
                caja=self.caja6,
                inicio_sim=2.1,
                duracion_sim=0.9,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[2])
        self.assertEqual(
            informe.error, "la caja caja6 no se puede coger, pertenece al dron dron1"
        )

    def test_coger_soltar_coger_sin_solapar_sigue_funcionando(self) -> None:
        """Comprueba que una acción puede empezar en el instante en que acaba otra.

        El mismo plan, pero ``dron2`` empieza a coger ``caja6`` en t=2.7, el
        ``tiempo_fin`` exacto de ``Soltar``, que a su vez empieza justo cuando termina
        el primer ``CogerCaja`` (t=2.5). Es el caso más común en los planes de un
        planificador real, y depende de que los finales de un instante se apliquen
        antes que sus inicios (ver ``Simulacion._aplicar_suceso()``).
        """
        acciones = [
            CogerCaja(
                dron=self.dron1,
                brazo=self.brazo1,
                caja=self.caja6,
                inicio_sim=2,
                duracion_sim=0.5,
            ),
            Soltar(
                dron=self.dron1,
                brazo=self.brazo1,
                caja=self.caja6,
                inicio_sim=2.5,
                duracion_sim=0.2,
            ),
            CogerCaja(
                dron=self.dron2,
                brazo=self.brazo2,
                caja=self.caja6,
                inicio_sim=2.7,
                duracion_sim=0.9,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(self.brazo1.caja)
        self.assertIs(self.brazo2.caja, self.caja6)
        self.assertIs(self.caja6.propietario_actual, self.dron2)


class TestInstanteObjetivoDeEntrega(unittest.TestCase):
    """Un objetivo de entrega se logra al terminar ``EntregarCaja``, no al empezar."""

    def setUp(self) -> None:
        """Crea un plan cuyo ``EntregarCaja`` dura de 2 a 5."""
        deposito = Localizacion("deposito")
        self.brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [self.brazo])
        self.caja = Caja("caja1", deposito, COMIDA)
        self.persona = Persona("persona1", deposito, COMIDA)
        self.mundo = Mundo(
            acciones=[
                CogerCaja(dron, self.brazo, self.caja, 0, 1),
                EntregarCaja(dron, self.brazo, self.caja, self.persona, 2, 3),
            ],
            localizaciones=[deposito],
            drones=[dron],
            cajas=[self.caja],
            personas=[self.persona],
            contenidos=CONTENIDOS,
            objetivos=[PersonaTieneContenido(self.persona, COMIDA)],
        )

    def test_objetivo_de_entrega_se_logra_al_terminar_la_entrega(self) -> None:
        """Comprueba que el objetivo se anota en t=5, el final de ``EntregarCaja``.

        Entregar la caja a la persona es el efecto ``at end`` de ``EntregarCaja``.
        """
        informe = self.mundo.verificar()

        self.assertEqual(informe.veredicto, informe.VALIDO)
        self.assertEqual(informe.estados_objetivos[0].logrado_en, 5)

    def test_la_caja_sigue_en_el_brazo_mientras_dura_la_entrega(self) -> None:
        """Comprueba que la caja sigue en el brazo hasta que termina ``EntregarCaja``.

        En t=2.5 el dron todavía sujeta la caja, la persona todavía necesita su
        contenido y el objetivo no se cumple. Pedir un informe en ese momento no
        debe cambiar el instante que se anota después.
        """
        self.mundo.avanzar_hasta(2.5)

        self.assertIs(self.brazo.caja, self.caja)
        self.assertNotIn(self.caja, self.persona.cajas_poseidas)
        self.assertEqual(self.persona.necesidades, [COMIDA])
        estado = self.mundo._simulacion._crear_informe().estados_objetivos[0]
        self.assertFalse(estado.cumplido)
        self.assertIsNone(estado.logrado_en)

        self.mundo.avanzar_hasta(math.inf)

        self.assertIsNone(self.brazo.caja)
        self.assertIn(self.caja, self.persona.cajas_poseidas)
        self.assertEqual(
            self.mundo._simulacion._crear_informe().estados_objetivos[0].logrado_en, 5
        )


if __name__ == "__main__":
    unittest.main()
