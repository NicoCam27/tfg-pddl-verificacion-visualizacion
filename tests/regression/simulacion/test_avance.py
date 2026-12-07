"""Pruebas del avance de la simulación: ``avanzar_hasta()`` y ``verificar()``.

``avanzar_hasta()`` ejecuta el plan hasta un instante, sin imprimir nada, y
devuelve el informe de ese punto. Las pruebas comprueban dónde se detiene (a
mitad de una acción, en el instante en que empieza una, al terminar el plan o al
fallar una acción), que después se puede seguir con ``simulacion_texto()`` y qué
argumentos rechaza. ``verificar()`` ejecuta el plan hasta el final, también sin
imprimir nada.

Todas usan el plan de entrega: el dron coge la caja de t=0 a t=1, va a
``localizacion1`` de t=1 a t=3 y entrega la caja de t=3 a t=4.
"""

from __future__ import annotations

import contextlib
import io
import math

from regression.apoyo.contenidos_y_localizaciones import DEPOSITO, LOCALIZACION1
from regression.apoyo.escenario_de_entrega import EscenarioDeEntrega
from regression.apoyo.estado import estado_de
from regression.apoyo.valores_incorrectos import NO_NUMEROS
from simulador_pddl.acciones import Mover
from simulador_pddl.simulacion import InformeVerificacion


class EscenarioDeAvance(EscenarioDeEntrega):
    """Base de las pruebas del módulo: el mundo del plan de entrega, sin ejecutar.

    No tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea el plan de entrega y su mundo, con el objetivo de la persona."""
        super().setUp()
        self.coger, self.mover, self.entregar = self.plan = self.plan_de_entrega()
        self.mundo = self.crear_mundo(self.plan, [self.persona_tiene_comida])
        self.objetos = [self.brazo1, self.dron, self.caja1, self.persona, *self.plan]


class TestAvanzarHasta(EscenarioDeAvance):
    """``avanzar_hasta()`` ejecuta el plan hasta el instante pedido."""

    def test_se_detiene_en_el_instante_pedido(self) -> None:
        """Comprueba que el plan queda a mitad de una acción si se pide ese instante.

        En t=1.5 el dron ya ha cogido la caja y está a mitad del movimiento: sigue
        en el depósito, porque ``Mover`` lo lleva al terminar.
        """
        informe = self.mundo.avanzar_hasta(1.5)

        self.assertEqual(informe.instante, 1.5)
        self.assertEqual(informe.veredicto, InformeVerificacion.INCOMPLETO)
        self.assertIs(self.brazo1.caja, self.caja1)
        self.assertTrue(self.mover.iniciada)
        self.assertEqual(self.dron.localizacion, DEPOSITO)

    def test_aplica_todos_los_sucesos_del_instante_pedido(self) -> None:
        """Comprueba que se aplican todos los sucesos del instante pedido.

        En t=1 termina ``CogerCaja`` y empieza ``Mover``: los finales se aplican
        antes que los inicios, y los dos se aplican.
        """
        self.mundo.avanzar_hasta(1)

        self.assertTrue(self.coger.terminada)
        self.assertTrue(self.mover.iniciada)
        self.assertFalse(self.mover.terminada)

    def test_avanzar_dos_veces_hasta_el_mismo_instante_no_cambia_nada(self) -> None:
        """Comprueba que repetir el instante no vuelve a aplicar sus sucesos."""
        primero = self.mundo.avanzar_hasta(1)
        estado = estado_de(self.objetos)

        segundo = self.mundo.avanzar_hasta(1)

        self.assertEqual(estado_de(self.objetos), estado)
        self.assertEqual(segundo.resumen(), primero.resumen())

    def test_no_pasa_del_final_del_plan(self) -> None:
        """Comprueba que un instante posterior al plan lo lleva hasta el final.

        El informe corresponde al último suceso del plan, t=4, no al instante
        pedido.
        """
        for instante in (100, math.inf):
            with self.subTest(instante=instante):
                self.mundo.reiniciar()

                informe = self.mundo.avanzar_hasta(instante)

                self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)
                self.assertEqual(informe.instante, 4)

    def test_tras_un_fallo_la_ejecucion_no_sigue(self) -> None:
        """Comprueba que una acción que falla detiene el plan, y no se reanuda.

        Una entrega falla al terminar, en t=5, y el plan tenía después un
        movimiento en t=6. Aunque se pida avanzar hasta el final, y después otra
        vez, el informe sigue siendo el de t=5 y el movimiento no llega a empezar.
        """
        volver = Mover(self.dron, LOCALIZACION1, DEPOSITO, 6, 1)
        mundo = self.crear_mundo([*self.plan_que_falla_al_terminar(), volver])

        primero = mundo.avanzar_hasta(math.inf)
        segundo = mundo.avanzar_hasta(10)

        self.assertEqual(primero.instante, 5)
        self.assertEqual(segundo.resumen(), primero.resumen())
        self.assertFalse(volver.iniciada)

    def test_avanzar_hasta_no_imprime_nada(self) -> None:
        """Comprueba que no imprime nada."""
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.mundo.avanzar_hasta(2)
            self.mundo.avanzar_hasta(math.inf)

        self.assertEqual(salida.getvalue(), "")

    def test_se_puede_seguir_con_la_simulacion_en_texto(self) -> None:
        """Comprueba que ``simulacion_texto()`` sigue desde donde se dejó el plan."""
        self.mundo.avanzar_hasta(2)
        with contextlib.redirect_stdout(io.StringIO()):
            informe = self.mundo.simulacion_texto()

        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)


class TestExcepcionesAvanzarHasta(EscenarioDeAvance):
    """``avanzar_hasta()`` rechaza un instante al que no se puede avanzar."""

    def comprobar_error(
        self, tipo: type[Exception], instante: object, mensaje: str
    ) -> None:
        """Comprueba que avanzar hasta ``instante`` lanza ``tipo`` con ``mensaje``."""
        with self.assertRaises(tipo) as contexto:
            self.mundo.avanzar_hasta(instante)  # type: ignore[arg-type]
        self.assertEqual(str(contexto.exception), mensaje)

    def test_un_instante_que_no_es_un_numero(self) -> None:
        """Comprueba que el instante tiene que ser un número: lanza ``TypeError``."""
        for instante in NO_NUMEROS:
            with self.subTest(instante=instante):
                self.comprobar_error(
                    TypeError,
                    instante,
                    f"'instante' debe ser un número, se recibió {instante!r}",
                )

    def test_un_instante_negativo_o_nan(self) -> None:
        """Comprueba que el instante no puede ser negativo ni NaN."""
        for instante in (-1, -0.5, math.nan):
            with self.subTest(instante=instante):
                self.comprobar_error(
                    ValueError,
                    instante,
                    f"'instante' debe ser mayor o igual que 0, se recibió {instante!r}",
                )

    def test_un_instante_anterior_al_actual(self) -> None:
        """Comprueba que no se puede volver atrás, y que el error dice cómo hacerlo."""
        self.mundo.avanzar_hasta(2)

        self.comprobar_error(
            ValueError,
            1,
            "el instante 1 es anterior al tiempo actual de la simulación, 2: para "
            "volver atrás, hay que llamar antes a reiniciar()",
        )


class TestVerificar(EscenarioDeAvance):
    """``verificar()`` ejecuta el plan entero, sin imprimir nada."""

    def test_ejecuta_el_plan_hasta_el_final(self) -> None:
        """Comprueba que un mundo recién construido se ejecuta entero.

        El informe es el del último suceso del plan, t=4.
        """
        informe = self.mundo.verificar()

        self.assertTrue(informe.completado)
        self.assertEqual(informe.instante, 4)
        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)

    def test_sigue_desde_donde_se_dejo_el_plan(self) -> None:
        """Comprueba que después de ``avanzar_hasta()`` sigue hasta el final.

        El informe y el estado son los mismos que al ejecutar el plan de una vez.
        """
        de_una_vez = self.mundo.verificar().resumen()
        estado = estado_de(self.objetos)
        self.mundo.reiniciar()

        self.mundo.avanzar_hasta(2)
        informe = self.mundo.verificar()

        self.assertEqual(informe.resumen(), de_una_vez)
        self.assertEqual(estado_de(self.objetos), estado)

    def test_una_segunda_llamada_no_vuelve_a_ejecutar_el_plan(self) -> None:
        """Comprueba que una segunda llamada da el mismo informe, sin ejecutar nada.

        Los drones narran con ``logging`` cada acción que hacen: en la segunda
        llamada no narran nada.
        """
        primero = self.mundo.verificar()

        # Si alguna acción volviera a ejecutarse, el dron lo narraría.
        with self.assertNoLogs("simulador_pddl", level="INFO"):
            segundo = self.mundo.verificar()

        self.assertEqual(segundo.resumen(), primero.resumen())

    def test_verificar_no_imprime_nada(self) -> None:
        """Comprueba que no imprime nada."""
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.mundo.verificar()

        self.assertEqual(salida.getvalue(), "")
