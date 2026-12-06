"""Pruebas de ``reiniciar()``: el mundo vuelve al principio de la ejecución.

Reiniciar hace dos cosas. Devuelve los objetos al estado que tenían al construir el
mundo, que la simulación guardó entonces en una instantánea. Y olvida lo que pasó
en la ejecución: el reloj, qué acciones empezaron o terminaron, el error y cuándo
se cumplió cada objetivo. Las pruebas comprueban las dos, en ese orden.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO, LOCALIZACION1
from regression.apoyo.escenario_de_entrega import EscenarioDeEntrega
from regression.apoyo.estado import estado_de
from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    Mover,
    MoverTransportador,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
    SoltarTransportador,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetivos import PersonaTieneContenido
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Dron,
    Persona,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion

if TYPE_CHECKING:
    from simulador_pddl.acciones import Accion


# Los instantes en que se reinicia el plan de las nueve acciones, que duran un
# segundo y empiezan en segundos enteros: separados por medio segundo, unos caen en
# mitad de una acción y otros en el relevo entre dos. El último es el final del plan.
INSTANTES = [*(i / 2 for i in range(22)), math.inf]


def mundo_con_todas_las_acciones(*, falla: bool) -> tuple[Mundo, list[object]]:
    """Devuelve un mundo cuyo plan usa los nueve tipos de acción, y sus objetos.

    El dron lleva una caja al transportador, coge otra y el transportador y
    vuela con todo al destino. Allí suelta el transportador, saca la caja y la
    entrega, suelta la otra y vuelve al depósito con el transportador. Si
    ``falla`` es ``True``, el dron intenta soltar la caja que ya entregó, y el
    plan falla en la penúltima acción. El objetivo es que la persona tenga comida.
    Los objetos devueltos son los que una ejecución puede cambiar: los del problema,
    salvo las localizaciones y el contenido, y las acciones del plan.
    """
    izquierdo = Brazo("izquierdo")
    derecho = Brazo("derecho")
    dron = Dron("dron1", DEPOSITO, [izquierdo, derecho])
    caja1 = Caja("caja1", DEPOSITO, COMIDA)
    caja2 = Caja("caja2", DEPOSITO, COMIDA)
    persona = Persona("persona1", LOCALIZACION1, COMIDA)
    transportador = Transportador("transportador1", DEPOSITO, capacidad=2)
    caja_soltada = caja1 if falla else caja2

    acciones: list[Accion] = [
        CogerCaja(dron, izquierdo, caja1, inicio_sim=0),
        PonerCajaEnTransportador(dron, izquierdo, caja1, transportador, 1),
        CogerCaja(dron, izquierdo, caja2, inicio_sim=2),
        CogerTransportador(dron, derecho, transportador, inicio_sim=3),
        Mover(dron, DEPOSITO, LOCALIZACION1, inicio_sim=4),
        SoltarTransportador(dron, derecho, transportador, inicio_sim=5),
        SacarCajaDeTransportador(dron, derecho, caja1, transportador, 6),
        EntregarCaja(dron, derecho, caja1, persona, inicio_sim=7),
        Soltar(dron, izquierdo, caja_soltada, inicio_sim=8),
        MoverTransportador(dron, izquierdo, transportador, LOCALIZACION1, DEPOSITO, 9),
    ]
    mundo = Mundo(
        acciones=acciones,
        localizaciones=[DEPOSITO, LOCALIZACION1],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona],
        contenidos=[COMIDA],
        transportadores=[transportador],
        objetivos=[PersonaTieneContenido(persona, COMIDA)],
    )
    objetos: list[object] = [
        dron,
        izquierdo,
        derecho,
        caja1,
        caja2,
        persona,
        transportador,
        *acciones,
    ]
    return mundo, objetos


class TestReiniciarRestauraLosObjetos(unittest.TestCase):
    """``reiniciar()`` devuelve los objetos a su estado inicial, en cualquier instante.

    Las dos pruebas usan un plan con los nueve tipos de acción y una segunda versión
    que falla, para reiniciar también después de un fallo.
    """

    def test_cada_objeto_recupera_todos_sus_atributos(self) -> None:
        """Comprueba que tras reiniciar todo está como al construir el mundo.

        Se miran todos los atributos de cada objeto que la ejecución puede cambiar y
        de cada acción, también los que no tienen propiedad pública, como las cajas
        que están entrando en un transportador. A mitad de una acción, sus efectos
        ``at start`` están aplicados y los ``at end`` no: reiniciar los deshace.
        """
        for falla in (False, True):
            with self.subTest(falla=falla):
                mundo, objetos = mundo_con_todas_las_acciones(falla=falla)
                inicial = estado_de(objetos)
                for instante in INSTANTES:
                    mundo.avanzar_hasta(instante)
                    mundo.reiniciar()
                    # Objeto a objeto, para que un fallo diga cuál no se recupera.
                    estados = zip(objetos, inicial, estado_de(objetos), strict=True)
                    for objeto, antes, despues in estados:
                        self.assertEqual(
                            despues, antes, f"{objeto!r} tras reiniciar en t={instante}"
                        )

    def test_el_plan_se_vuelve_a_ejecutar_con_el_mismo_resultado(self) -> None:
        """Comprueba que una ejecución tras reiniciar da el mismo informe.

        Si reiniciar dejara algo reservado (un brazo, un hueco de un transportador),
        la nueva ejecución fallaría donde la primera no falló.
        """
        for falla in (False, True):
            with self.subTest(falla=falla):
                mundo, _ = mundo_con_todas_las_acciones(falla=falla)
                esperado = mundo.verificar().resumen()
                for instante in INSTANTES:
                    mundo.reiniciar()
                    mundo.avanzar_hasta(instante)
                    mundo.reiniciar()
                    self.assertEqual(
                        mundo.verificar().resumen(), esperado, f"t={instante}"
                    )


class TestReiniciarOlvidaLaEjecucion(EscenarioDeEntrega):
    """``reiniciar()`` olvida lo que pasó: el informe siguiente es el del principio."""

    def test_el_reloj_vuelve_a_cero(self) -> None:
        """Comprueba que tras reiniciar el informe siguiente es de t=0.

        No consta ninguna acción terminada, y el plan está sin terminar.
        """
        mundo = self.crear_mundo(self.plan_de_entrega())
        mundo.verificar()

        mundo.reiniciar()
        informe = mundo.avanzar_hasta(0)

        self.assertEqual(informe.instante, 0)
        self.assertEqual(informe.acciones_terminadas, 0)
        self.assertEqual(informe.veredicto, InformeVerificacion.INCOMPLETO)

    def test_las_acciones_vuelven_a_estar_sin_empezar(self) -> None:
        """Comprueba que ninguna acción consta como empezada ni terminada."""
        plan = self.plan_de_entrega()
        mundo = self.crear_mundo(plan)
        mundo.verificar()

        mundo.reiniciar()

        for accion in plan:
            self.assertFalse(accion.iniciada, accion.desc)
            self.assertFalse(accion.terminada, accion.desc)

    def test_olvida_el_error(self) -> None:
        """Comprueba que tras reiniciar un plan que falló no consta ningún fallo.

        El plan se puede volver a ejecutar, y falla otra vez en el mismo sitio.
        """
        plan = self.plan_que_falla_al_terminar()
        mundo = self.crear_mundo(plan)
        primero = mundo.verificar()

        mundo.reiniciar()
        informe = mundo.avanzar_hasta(0)

        self.assertTrue(informe.ejecutable)
        self.assertIsNone(informe.error)
        self.assertIsNone(informe.accion_fallida)
        self.assertIsNone(informe.fallo_en)
        self.assertEqual(mundo.verificar().resumen(), primero.resumen())

    def test_olvida_cuando_se_cumplio_un_objetivo(self) -> None:
        """Comprueba que un objetivo logrado vuelve a constar como nunca cumplido.

        El plan entrega la caja en t=4. Tras reiniciar, el objetivo no se cumple y
        no tiene instantes: ni el de haberse logrado ni el de haberse roto.
        """
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])
        mundo.verificar()

        mundo.reiniciar()
        estado = mundo.avanzar_hasta(0).estados_objetivos[0]

        self.assertFalse(estado.cumplido)
        self.assertIsNone(estado.logrado_en)
        self.assertIsNone(estado.roto_en)

    def test_vuelve_a_mirar_los_objetivos_en_el_estado_inicial(self) -> None:
        """Comprueba que un objetivo que se cumple al principio vuelve a cumplirse.

        El dron empieza en el depósito y el plan lo saca de allí en t=2, así que el
        objetivo acaba roto. Tras reiniciar se cumple otra vez desde t=0. El plan no
        tiene ninguna acción en t=0, para que sea el reinicio, y no el inicio de una
        acción, lo que vuelve a mirar el objetivo.
        """
        plan: list[Accion] = [Mover(self.dron, DEPOSITO, LOCALIZACION1, 1, 1)]
        mundo = self.crear_mundo(plan, [self.dron_en_el_deposito])
        roto = mundo.verificar().estados_objetivos[0]

        mundo.reiniciar()
        estado = mundo.avanzar_hasta(0).estados_objetivos[0]

        self.assertEqual((roto.logrado_en, roto.roto_en), (0, 2))
        self.assertTrue(estado.cumplido)
        self.assertEqual(estado.logrado_en, 0)
        self.assertIsNone(estado.roto_en)

    def test_reiniciar_sin_haber_ejecutado_no_cambia_nada(self) -> None:
        """Comprueba que se puede reiniciar un mundo que aún no se ha ejecutado.

        Reiniciarlo, incluso dos veces seguidas, lo deja como estaba: el plan se
        ejecuta después y es válido.
        """
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        mundo.reiniciar()
        mundo.reiniciar()

        self.assertEqual(mundo.verificar().veredicto, InformeVerificacion.VALIDO)
