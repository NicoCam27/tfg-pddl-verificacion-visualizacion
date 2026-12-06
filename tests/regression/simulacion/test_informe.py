"""Pruebas del ``InformeVerificacion`` que devuelve una ejecución.

El informe dice cómo terminó la ejecución de un plan. Las pruebas comprueban, por
este orden: que el veredicto es el que corresponde a cada situación, los datos de
la ejecución (cuántas acciones terminaron, qué acción falló y cuándo, qué objetivos
se cumplen), los instantes en que se logró y se rompió cada objetivo, que un
informe no cambia cuando su simulación sigue o se reinicia, el texto del resumen y
que el informe es de solo lectura.

Casi todas usan el mismo problema: un dron con dos brazos lleva una caja del
depósito a una persona que está en otra localización.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO, LOCALIZACION1
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Dron,
    DronEnLocalizacion,
    EntregarCaja,
    InformeVerificacion,
    Mover,
    Mundo,
    Persona,
    PersonaTieneContenido,
)

if TYPE_CHECKING:
    from simulador_pddl import Accion, Objetivo
    from simulador_pddl.simulacion import EstadoObjetivo


class EscenarioDeEntrega(unittest.TestCase):
    """Base de las pruebas del módulo: un dron lleva una caja a una persona.

    No tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea el dron, dos cajas de comida, la persona y los dos objetivos."""
        self.brazo1 = Brazo("brazo1")
        self.brazo2 = Brazo("brazo2")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo1, self.brazo2])
        self.caja1 = Caja("caja1", DEPOSITO, COMIDA)
        self.caja2 = Caja("caja2", DEPOSITO, COMIDA)
        self.persona = Persona("persona1", LOCALIZACION1, COMIDA)
        # El plan de entrega cumple este objetivo.
        self.persona_tiene_comida = PersonaTieneContenido(self.persona, COMIDA)
        # Este se cumple al principio y el plan de entrega lo rompe.
        self.dron_en_el_deposito = DronEnLocalizacion(self.dron, DEPOSITO)

    def plan_de_entrega(self) -> list[Accion]:
        """Devuelve un plan que entrega la caja a la persona.

        El dron coge la caja de t=0 a t=1, va a ``localizacion1`` de t=1 a t=3 y
        entrega la caja de t=3 a t=4.
        """
        return [
            CogerCaja(self.dron, self.brazo1, self.caja1, 0, 1),
            Mover(self.dron, DEPOSITO, LOCALIZACION1, 1, 2),
            EntregarCaja(self.dron, self.brazo1, self.caja1, self.persona, 3, 1),
        ]

    def plan_que_falla_al_empezar(self) -> list[Accion]:
        """Devuelve un plan cuya segunda acción no puede empezar.

        El dron intenta entregar la caja en t=1 sin haber ido hasta la persona. El
        movimiento que venía después no se llega a intentar.
        """
        return [
            CogerCaja(self.dron, self.brazo1, self.caja1, 0, 1),
            EntregarCaja(self.dron, self.brazo1, self.caja1, self.persona, 1, 1),
            Mover(self.dron, DEPOSITO, LOCALIZACION1, 2, 2),
        ]

    def plan_que_falla_al_terminar(self) -> list[Accion]:
        """Devuelve un plan cuya última acción empieza y no puede terminar.

        Dos entregas de comida a la misma persona empiezan en t=3. La que acaba en
        t=4 le quita la necesidad, así que la que acaba en t=5 falla.
        """
        return [
            CogerCaja(self.dron, self.brazo1, self.caja1, 0, 1),
            CogerCaja(self.dron, self.brazo2, self.caja2, 0, 1),
            Mover(self.dron, DEPOSITO, LOCALIZACION1, 1, 2),
            EntregarCaja(self.dron, self.brazo1, self.caja1, self.persona, 3, 1),
            EntregarCaja(self.dron, self.brazo2, self.caja2, self.persona, 3, 2),
        ]

    def crear_mundo(
        self, acciones: list[Accion], objetivos: list[Objetivo] | None = None
    ) -> Mundo:
        """Crea un mundo con los objetos del escenario, las acciones y los objetivos."""
        return Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
            cajas=[self.caja1, self.caja2],
            personas=[self.persona],
            contenidos=[COMIDA],
            objetivos=objetivos,
        )


class TestVeredictos(EscenarioDeEntrega):
    """El veredicto que corresponde a cada situación.

    Primero, los cinco veredictos. Después, cuál prevalece cuando se dan dos
    situaciones a la vez.
    """

    def test_valido(self) -> None:
        """Comprueba que un plan que termina y logra sus objetivos es ``"VÁLIDO"``."""
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)
        self.assertTrue(informe.ejecutable)
        self.assertTrue(informe.completado)
        self.assertTrue(informe.es_valido)

    def test_no_resuelve(self) -> None:
        """Comprueba que basta un objetivo sin cumplir para ``"NO RESUELVE"``.

        El plan termina sin errores y entrega la caja, pero el dron no acaba en el
        depósito, que es el otro objetivo.
        """
        mundo = self.crear_mundo(
            self.plan_de_entrega(),
            [self.persona_tiene_comida, self.dron_en_el_deposito],
        )

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.NO_RESUELVE)
        self.assertTrue(informe.ejecutable)
        self.assertTrue(informe.completado)
        self.assertFalse(informe.es_valido)

    def test_ejecutable(self) -> None:
        """Comprueba que un plan que termina, sin objetivos, es ``"EJECUTABLE"``.

        Sin objetivos no se puede decir que el plan resuelve el problema, así que
        no es válido.
        """
        mundo = self.crear_mundo(self.plan_de_entrega())

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.EJECUTABLE)
        self.assertTrue(informe.ejecutable)
        self.assertTrue(informe.completado)
        self.assertFalse(informe.es_valido)

    def test_incompleto(self) -> None:
        """Comprueba que una ejecución que no llega al final es ``"INCOMPLETO"``."""
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        informe = mundo.avanzar_hasta(1.5)

        self.assertEqual(informe.veredicto, InformeVerificacion.INCOMPLETO)
        self.assertTrue(informe.ejecutable)
        self.assertFalse(informe.completado)
        self.assertFalse(informe.es_valido)

    def test_no_ejecutable(self) -> None:
        """Comprueba que un plan con una acción que falla es ``"NO EJECUTABLE"``."""
        mundo = self.crear_mundo(
            self.plan_que_falla_al_empezar(), [self.persona_tiene_comida]
        )

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.NO_EJECUTABLE)
        self.assertFalse(informe.ejecutable)
        self.assertFalse(informe.es_valido)

    def test_incompleto_aunque_los_objetivos_ya_se_cumplan(self) -> None:
        """Comprueba que ``"INCOMPLETO"`` prevalece sobre los objetivos cumplidos.

        El plan entrega la caja en t=4 y sigue con un movimiento. En t=4.5 el
        objetivo ya se cumple, pero queda una acción: hasta que el plan termina no se
        sabe si alguna de las que quedan falla o deshace el objetivo.
        """
        plan = [
            *self.plan_de_entrega(),
            Mover(self.dron, LOCALIZACION1, DEPOSITO, 4, 1),
        ]
        mundo = self.crear_mundo(plan, [self.persona_tiene_comida])

        informe = mundo.avanzar_hasta(4.5)

        self.assertEqual(informe.objetivos_no_cumplidos, [])
        self.assertEqual(informe.veredicto, InformeVerificacion.INCOMPLETO)

    def test_la_misma_ejecucion_terminada_es_valida(self) -> None:
        """Comprueba que la ejecución anterior es ``"VÁLIDO"`` cuando llega al final."""
        plan = [
            *self.plan_de_entrega(),
            Mover(self.dron, LOCALIZACION1, DEPOSITO, 4, 1),
        ]
        mundo = self.crear_mundo(plan, [self.persona_tiene_comida])
        mundo.avanzar_hasta(4.5)

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)

    def test_no_ejecutable_aunque_el_plan_no_haya_terminado(self) -> None:
        """Comprueba que ``"NO EJECUTABLE"`` prevalece sobre ``"INCOMPLETO"``.

        La ejecución se detiene en t=1.5, a mitad del plan: sin errores, sería
        ``"INCOMPLETO"``, como en ``test_incompleto()``. Pero la segunda acción ha
        fallado en t=1, y el veredicto es el del error.
        """
        mundo = self.crear_mundo(self.plan_que_falla_al_empezar())

        informe = mundo.avanzar_hasta(1.5)

        self.assertFalse(informe.completado)
        self.assertEqual(informe.veredicto, InformeVerificacion.NO_EJECUTABLE)

    def test_un_plan_vacio_sin_objetivos_es_ejecutable(self) -> None:
        """Comprueba que un plan sin acciones termina sin hacer nada."""
        informe = self.crear_mundo([]).verificar()

        self.assertTrue(informe.completado)
        self.assertEqual(informe.veredicto, InformeVerificacion.EJECUTABLE)

    def test_un_plan_vacio_con_un_objetivo_ya_cumplido_es_valido(self) -> None:
        """Comprueba que los objetivos se miran también en el estado inicial."""
        informe = self.crear_mundo([], [self.dron_en_el_deposito]).verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)


class TestDatosDelInforme(EscenarioDeEntrega):
    """Los datos de la ejecución que acompañan al veredicto."""

    def test_acciones_totales_y_terminadas(self) -> None:
        """Comprueba la cuenta de acciones a mitad del plan y al final."""
        mundo = self.crear_mundo(self.plan_de_entrega())

        a_mitad = mundo.avanzar_hasta(1.5)
        al_final = mundo.verificar()

        self.assertEqual(
            (a_mitad.acciones_terminadas, a_mitad.acciones_totales), (1, 3)
        )
        self.assertEqual(
            (al_final.acciones_terminadas, al_final.acciones_totales), (3, 3)
        )

    def test_objetivos_cumplidos_y_no_cumplidos(self) -> None:
        """Comprueba que el informe separa los objetivos que se cumplen de los que no.

        Los estados van en el orden en que se dieron los objetivos.
        """
        objetivos: list[Objetivo] = [
            self.dron_en_el_deposito,
            self.persona_tiene_comida,
        ]
        mundo = self.crear_mundo(self.plan_de_entrega(), objetivos)

        informe = mundo.verificar()

        self.assertTrue(informe.tiene_objetivos)
        self.assertEqual(
            [estado.objetivo for estado in informe.estados_objetivos], objetivos
        )
        self.assertEqual(
            [estado.objetivo for estado in informe.objetivos_cumplidos],
            [self.persona_tiene_comida],
        )
        self.assertEqual(
            [estado.objetivo for estado in informe.objetivos_no_cumplidos],
            [self.dron_en_el_deposito],
        )

    def test_sin_objetivos(self) -> None:
        """Comprueba que un informe sin objetivos lo dice y no tiene estados."""
        informe = self.crear_mundo(self.plan_de_entrega()).verificar()

        self.assertFalse(informe.tiene_objetivos)
        self.assertEqual(informe.estados_objetivos, [])
        self.assertEqual(informe.objetivos_cumplidos, [])
        self.assertEqual(informe.objetivos_no_cumplidos, [])

    def test_sin_fallo_no_hay_datos_de_fallo(self) -> None:
        """Comprueba que un plan que no falla no tiene datos de ningún fallo.

        ``error``, ``accion_fallida`` y ``fallo_en`` son ``None``.
        """
        informe = self.crear_mundo(self.plan_de_entrega()).verificar()

        self.assertIsNone(informe.error)
        self.assertIsNone(informe.accion_fallida)
        self.assertIsNone(informe.fallo_en)

    def test_accion_que_falla_al_empezar(self) -> None:
        """Comprueba la acción fallida, su instante y su error si no puede empezar.

        La acción es la misma del plan, no una copia, y ``fallo_en`` es su
        ``inicio_sim``. El reloj se queda en ese instante.
        """
        plan = self.plan_que_falla_al_empezar()

        informe = self.crear_mundo(plan).verificar()

        self.assertIs(informe.accion_fallida, plan[1])
        self.assertEqual(informe.fallo_en, plan[1].inicio_sim)
        self.assertEqual(informe.instante, 1)
        self.assertEqual(informe.acciones_terminadas, 1)
        self.assertEqual(
            informe.error,
            "el dron dron1 está en la localización deposito, pero la persona "
            "persona1 está en la localización localizacion1",
        )

    def test_accion_que_falla_al_terminar(self) -> None:
        """Comprueba la acción fallida y su instante si empieza y no puede terminar.

        ``fallo_en`` es su ``tiempo_fin``.
        """
        plan = self.plan_que_falla_al_terminar()

        informe = self.crear_mundo(plan).verificar()

        self.assertIs(informe.accion_fallida, plan[4])
        self.assertTrue(plan[4].iniciada)
        self.assertEqual(informe.fallo_en, plan[4].tiempo_fin)
        self.assertEqual(informe.instante, 5)
        self.assertEqual(
            informe.error,
            "la caja caja2 no se puede entregar a la persona persona1: tiene "
            "'comida', y la persona no necesita nada",
        )


class TestPeriodosDeObjetivos(EscenarioDeEntrega):
    """``logrado_en`` y ``roto_en`` describen el último periodo en que se cumple."""

    def estado_del_dron_en_el_deposito(
        self, movimientos: list[Accion]
    ) -> EstadoObjetivo:
        """Ejecuta los movimientos y devuelve el estado del objetivo del depósito."""
        mundo = self.crear_mundo(movimientos, [self.dron_en_el_deposito])
        return mundo.verificar().estados_objetivos[0]

    def test_objetivo_que_nunca_se_cumple(self) -> None:
        """Comprueba que un objetivo que no se ha cumplido no tiene instantes.

        Su estado explica por qué no se cumple.
        """
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        estado = mundo.avanzar_hasta(1.5).estados_objetivos[0]

        self.assertFalse(estado.cumplido)
        self.assertIsNone(estado.logrado_en)
        self.assertIsNone(estado.roto_en)
        self.assertEqual(
            estado.explicacion_fallo, "la persona persona1 no posee ninguna caja"
        )

    def test_objetivo_que_se_cumple_desde_el_principio(self) -> None:
        """Comprueba que un objetivo que ya se cumple al empezar se logra en t=0."""
        estado = self.estado_del_dron_en_el_deposito([])

        self.assertTrue(estado.cumplido)
        self.assertEqual(estado.logrado_en, 0)
        self.assertIsNone(estado.roto_en)
        self.assertIsNone(estado.explicacion_fallo)

    def test_objetivo_de_entrega_se_logra_al_terminar_la_entrega(self) -> None:
        """Comprueba que el objetivo se anota al final de ``EntregarCaja``, en t=4.

        Dar la caja a la persona es el efecto ``at end`` de la entrega, que va de
        t=3 a t=4: a su mitad el objetivo aún no se cumple.
        """
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        a_mitad = mundo.avanzar_hasta(3.5).estados_objetivos[0]
        al_final = mundo.verificar().estados_objetivos[0]

        self.assertFalse(a_mitad.cumplido)
        self.assertIsNone(a_mitad.logrado_en)
        self.assertTrue(al_final.cumplido)
        self.assertEqual(al_final.logrado_en, 4)

    def test_objetivo_que_se_rompe(self) -> None:
        """Comprueba que ``roto_en`` es el instante en que deja de cumplirse.

        El dron está en el depósito desde t=0 y lo deja en t=1.
        """
        estado = self.estado_del_dron_en_el_deposito(
            [Mover(self.dron, DEPOSITO, LOCALIZACION1, 0, 1)]
        )

        self.assertFalse(estado.cumplido)
        self.assertEqual((estado.logrado_en, estado.roto_en), (0, 1))

    def test_objetivo_que_se_rompe_y_se_vuelve_a_cumplir(self) -> None:
        """Comprueba que ``logrado_en`` es el inicio del último periodo.

        Se cumple desde t=0, se rompe en t=1 y se vuelve a cumplir desde t=2. El
        instante en que se rompió ya no cuenta.
        """
        estado = self.estado_del_dron_en_el_deposito(
            [
                Mover(self.dron, DEPOSITO, LOCALIZACION1, 0, 1),
                Mover(self.dron, LOCALIZACION1, DEPOSITO, 1, 1),
            ]
        )

        self.assertTrue(estado.cumplido)
        self.assertEqual(estado.logrado_en, 2)
        self.assertIsNone(estado.roto_en)

    def test_objetivo_roto_tras_cumplirse_dos_veces(self) -> None:
        """Comprueba que ``logrado_en`` y ``roto_en`` son los del último periodo.

        Se cumple de t=0 a t=1 y de t=2 a t=3. Después queda roto.
        """
        estado = self.estado_del_dron_en_el_deposito(
            [
                Mover(self.dron, DEPOSITO, LOCALIZACION1, 0, 1),
                Mover(self.dron, LOCALIZACION1, DEPOSITO, 1, 1),
                Mover(self.dron, DEPOSITO, LOCALIZACION1, 2, 1),
            ]
        )

        self.assertFalse(estado.cumplido)
        self.assertEqual((estado.logrado_en, estado.roto_en), (2, 3))


class TestInformeNoSigueALaSimulacion(EscenarioDeEntrega):
    """Un informe conserva lo que decía cuando se creó."""

    def test_un_informe_no_cambia_al_reiniciar(self) -> None:
        """Comprueba que ``reiniciar()`` no cambia un informe ya devuelto.

        El informe tiene un objetivo cumplido y otro roto, con su explicación. Su
        resumen, que lo contiene todo, es el mismo texto antes y después.
        """
        mundo = self.crear_mundo(
            self.plan_de_entrega(),
            [self.persona_tiene_comida, self.dron_en_el_deposito],
        )
        informe = mundo.verificar()
        resumen = informe.resumen()

        mundo.reiniciar()

        self.assertEqual(informe.resumen(), resumen)
        self.assertEqual(informe.instante, 4)
        self.assertEqual(informe.acciones_terminadas, 3)
        self.assertEqual(informe.estados_objetivos[0].logrado_en, 4)
        self.assertEqual(informe.estados_objetivos[1].roto_en, 3)

    def test_un_informe_anterior_no_sigue_la_ejecucion(self) -> None:
        """Comprueba que un informe tomado a mitad no cambia cuando el plan sigue."""
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])
        a_mitad = mundo.avanzar_hasta(1.5)

        mundo.verificar()

        self.assertEqual(a_mitad.veredicto, InformeVerificacion.INCOMPLETO)
        self.assertEqual(a_mitad.instante, 1.5)
        self.assertEqual(a_mitad.acciones_terminadas, 1)
        self.assertFalse(a_mitad.estados_objetivos[0].cumplido)
        self.assertIsNone(a_mitad.estados_objetivos[0].logrado_en)

    def test_un_informe_conserva_su_fallo_al_reiniciar(self) -> None:
        """Comprueba que ``reiniciar()`` no cambia la acción fallida de un informe.

        Tampoco su instante ni su error, aunque la acción ya no conste como
        empezada. Un informe nuevo, tras reiniciar, no tiene fallo.
        """
        plan = self.plan_que_falla_al_terminar()
        mundo = self.crear_mundo(plan)
        informe = mundo.verificar()
        error = informe.error

        mundo.reiniciar()
        nuevo = mundo.avanzar_hasta(0)

        self.assertFalse(plan[4].iniciada)
        self.assertIs(informe.accion_fallida, plan[4])
        self.assertEqual(informe.fallo_en, 5)
        self.assertEqual(informe.error, error)
        self.assertIsNone(nuevo.accion_fallida)
        self.assertIsNone(nuevo.fallo_en)
        self.assertIsNone(nuevo.error)

    def test_una_nueva_ejecucion_da_otro_informe(self) -> None:
        """Comprueba que ejecutar de nuevo tras reiniciar da un informe distinto.

        Los dos dicen lo mismo, pero no comparten los estados de sus objetivos.
        """
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])
        primero = mundo.verificar()
        mundo.reiniciar()

        segundo = mundo.verificar()

        self.assertIsNot(primero, segundo)
        self.assertEqual(segundo.resumen(), primero.resumen())
        self.assertIsNot(primero.estados_objetivos[0], segundo.estados_objetivos[0])


class TestResumen(EscenarioDeEntrega):
    """El texto de ``resumen()``, completo, en cada veredicto."""

    def test_resumen_de_un_plan_valido(self) -> None:
        """Comprueba el resumen con el plan terminado y su objetivo cumplido."""
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        self.assertEqual(
            mundo.verificar().resumen(),
            "Veredicto: VÁLIDO\n"
            "Ejecución: 3/3 acciones terminadas sin errores\n"
            "Objetivos: 1 de 1 cumplidos\n"
            "  [OK] la persona persona1 posee una caja con el contenido 'comida'  "
            "(cumplido desde t=4.00s)",
        )

    def test_resumen_de_un_plan_que_no_resuelve(self) -> None:
        """Comprueba que el resumen explica el objetivo que no se cumple.

        Dice cuándo se cumplió y cuándo se rompió y, debajo, por qué no se cumple.
        """
        mundo = self.crear_mundo(
            self.plan_de_entrega(),
            [self.persona_tiene_comida, self.dron_en_el_deposito],
        )

        self.assertEqual(
            mundo.verificar().resumen(),
            "Veredicto: NO RESUELVE\n"
            "Ejecución: 3/3 acciones terminadas sin errores\n"
            "Objetivos: 1 de 2 cumplidos\n"
            "  [OK] la persona persona1 posee una caja con el contenido 'comida'  "
            "(cumplido desde t=4.00s)\n"
            "  [--] el dron dron1 está en la localización deposito  "
            "(se cumplió en t=0.00s y se rompió en t=3.00s)\n"
            "       el dron dron1 está en la localización localizacion1, no en la "
            "localización deposito",
        )

    def test_resumen_de_un_plan_sin_objetivos(self) -> None:
        """Comprueba que el resumen avisa de que solo se ha comprobado la ejecución."""
        mundo = self.crear_mundo(self.plan_de_entrega())

        self.assertEqual(
            mundo.verificar().resumen(),
            "Veredicto: EJECUTABLE\n"
            "Ejecución: 3/3 acciones terminadas sin errores\n"
            "Objetivos: no se han definido\n"
            "Aviso: solo se ha comprobado que el plan se ejecuta entero sin errores",
        )

    def test_resumen_de_una_ejecucion_sin_terminar(self) -> None:
        """Comprueba que el resumen avisa de que el plan no ha terminado.

        El objetivo, que aún no se ha cumplido, consta como «nunca se cumplió».
        """
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])

        self.assertEqual(
            mundo.avanzar_hasta(1.5).resumen(),
            "Veredicto: INCOMPLETO\n"
            "Ejecución: 1/3 acciones terminadas sin errores\n"
            "Aviso: el plan no llegó a terminar, así que las acciones pendientes y "
            "el estado final no se han comprobado\n"
            "Objetivos: 0 de 1 cumplidos\n"
            "  [--] la persona persona1 posee una caja con el contenido 'comida'  "
            "(nunca se cumplió)\n"
            "       la persona persona1 no posee ninguna caja",
        )

    def test_resumen_de_un_plan_que_falla(self) -> None:
        """Comprueba que el resumen da el error en lugar de la cuenta de acciones."""
        mundo = self.crear_mundo(
            self.plan_que_falla_al_empezar(), [self.persona_tiene_comida]
        )

        self.assertEqual(
            mundo.verificar().resumen(),
            "Veredicto: NO EJECUTABLE\n"
            "Ejecución: interrumpida -> el dron dron1 está en la localización "
            "deposito, pero la persona persona1 está en la localización "
            "localizacion1\n"
            "Objetivos: 0 de 1 cumplidos\n"
            "  [--] la persona persona1 posee una caja con el contenido 'comida'  "
            "(nunca se cumplió)\n"
            "       la persona persona1 no posee ninguna caja",
        )

    def test_str_del_informe_es_su_resumen(self) -> None:
        """Comprueba que ``str(informe)`` devuelve el mismo texto que ``resumen()``."""
        informe = self.crear_mundo(self.plan_de_entrega()).verificar()

        self.assertEqual(str(informe), informe.resumen())


class TestInformeDeSoloLectura(EscenarioDeEntrega):
    """El usuario lee el informe, pero no lo puede cambiar."""

    def setUp(self) -> None:
        """Crea el informe de un plan válido."""
        super().setUp()
        mundo = self.crear_mundo(self.plan_de_entrega(), [self.persona_tiene_comida])
        self.informe = mundo.verificar()

    def test_las_propiedades_del_informe_no_se_pueden_cambiar(self) -> None:
        """Comprueba que escribir una propiedad del informe lanza ``AttributeError``."""
        propiedades = (
            "ejecutable",
            "completado",
            "instante",
            "error",
            "accion_fallida",
            "fallo_en",
            "estados_objetivos",
            "acciones_totales",
            "acciones_terminadas",
            "tiene_objetivos",
            "objetivos_cumplidos",
            "objetivos_no_cumplidos",
            "veredicto",
            "es_valido",
        )
        for propiedad in propiedades:
            with self.subTest(propiedad), self.assertRaises(AttributeError):
                setattr(self.informe, propiedad, None)

    def test_las_propiedades_de_un_estado_no_se_pueden_cambiar(self) -> None:
        """Comprueba lo mismo con el estado de un objetivo."""
        estado = self.informe.estados_objetivos[0]
        propiedades = (
            "objetivo",
            "cumplido",
            "logrado_en",
            "roto_en",
            "explicacion_fallo",
        )
        for propiedad in propiedades:
            with self.subTest(propiedad), self.assertRaises(AttributeError):
                setattr(estado, propiedad, None)

    def test_las_listas_del_informe_son_copias(self) -> None:
        """Comprueba que cambiar una lista que devuelve el informe no lo cambia."""
        self.informe.estados_objetivos.clear()
        self.informe.objetivos_cumplidos.clear()

        self.assertEqual(len(self.informe.estados_objetivos), 1)
        self.assertEqual(len(self.informe.objetivos_cumplidos), 1)
