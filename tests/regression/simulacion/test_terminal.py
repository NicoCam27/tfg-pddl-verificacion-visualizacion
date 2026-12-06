"""Pruebas de lo que imprime ``simulacion_texto()`` en la terminal.

La salida tiene tres partes: una primera línea con el número de acciones, una
línea por cada inicio y cada final de acción, y un final con el instante en que
terminó la ejecución, o el error, y el resumen del informe. Las pruebas comprueban
las tres en un plan que termina y en uno que falla, y que una ejecución posterior
con otro método no imprime nada.

Entre las líneas de las acciones puede aparecer además la narración de los drones,
que se escribe con ``logging``. Las pruebas la apartan: ``logging`` se configura
una sola vez por proceso, así que solo la recibe la primera prueba que ejecuta un
plan en texto.
"""

from __future__ import annotations

import contextlib
import io
from typing import TYPE_CHECKING

from regression.apoyo.escenario_de_entrega import EscenarioDeEntrega

if TYPE_CHECKING:
    from simulador_pddl import Mundo
    from simulador_pddl.simulacion import InformeVerificacion


class EscenarioDeTerminal(EscenarioDeEntrega):
    """Base de las pruebas del módulo: ejecuta un plan en texto y parte su salida.

    No tiene pruebas propias.
    """

    def ejecutar_en_texto(self, mundo: Mundo) -> InformeVerificacion:
        """Ejecuta el plan con ``simulacion_texto()`` y guarda lo que imprime.

        Deja la salida en tres atributos: ``primera_linea``, ``sucesos`` (las
        líneas de los inicios y los finales de las acciones, sin la narración de
        los drones) y ``final`` (el texto desde la línea en blanco que sigue a
        los sucesos).
        """
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            informe = mundo.simulacion_texto()

        cuerpo, separador, resto = salida.getvalue().partition("\n\n")
        lineas = cuerpo.splitlines()
        self.primera_linea = lineas[0]
        self.sucesos = [linea for linea in lineas[1:] if linea.startswith("[t=")]
        self.final = separador + resto
        return informe


class TestSalidaDeUnPlanQueTermina(EscenarioDeTerminal):
    """Lo que se imprime cuando el plan llega al final."""

    def setUp(self) -> None:
        """Crea el plan de entrega, con su objetivo."""
        super().setUp()
        self.plan = self.plan_de_entrega()
        self.mundo = self.crear_mundo(self.plan, [self.persona_tiene_comida])

    def test_la_primera_linea_dice_cuantas_acciones_tiene_el_plan(self) -> None:
        """Comprueba la línea que se imprime antes de empezar."""
        self.ejecutar_en_texto(self.mundo)

        self.assertEqual(self.primera_linea, "Simulación preparada: 3 acciones")

    def test_cada_inicio_y_cada_final_tiene_su_linea(self) -> None:
        """Comprueba las líneas de las acciones, con su instante, en orden temporal.

        En t=1 y en t=3 termina una acción y empieza otra: la línea del final va
        antes que la del inicio. Cada línea nombra la acción con su ``desc``.
        """
        self.ejecutar_en_texto(self.mundo)

        coger, mover, entregar = (accion.desc for accion in self.plan)
        self.assertEqual(
            self.sucesos,
            [
                f"[t=  0.00s] INICIA  {coger}",
                f"[t=  1.00s] TERMINA {coger}",
                f"[t=  1.00s] INICIA  {mover}",
                f"[t=  3.00s] TERMINA {mover}",
                f"[t=  3.00s] INICIA  {entregar}",
                f"[t=  4.00s] TERMINA {entregar}",
            ],
        )

    def test_la_salida_acaba_con_el_instante_final_y_el_resumen(self) -> None:
        """Comprueba el final de la salida: cuándo terminó el plan y el resumen."""
        informe = self.ejecutar_en_texto(self.mundo)

        self.assertEqual(
            self.final,
            f"\n\nEjecución terminada en t=4.00s\n\n{informe.resumen()}\n",
        )

    def test_devuelve_el_mismo_informe_que_verificar(self) -> None:
        """Comprueba que el informe no depende de que el plan se imprima."""
        informe = self.ejecutar_en_texto(self.mundo)
        self.mundo.reiniciar()

        self.assertEqual(informe.veredicto, informe.VALIDO)
        self.assertEqual(informe.resumen(), self.mundo.verificar().resumen())

    def test_se_puede_ejecutar_en_texto_otra_vez_tras_reiniciar(self) -> None:
        """Comprueba que una segunda ejecución imprime las mismas líneas."""
        self.ejecutar_en_texto(self.mundo)
        primera = (self.primera_linea, self.sucesos, self.final)
        self.mundo.reiniciar()

        self.ejecutar_en_texto(self.mundo)

        self.assertEqual((self.primera_linea, self.sucesos, self.final), primera)

    def test_una_ejecucion_posterior_con_otro_metodo_no_imprime_nada(self) -> None:
        """Comprueba que imprimir el plan no deja activada la salida.

        Después de ``simulacion_texto()``, ``verificar()`` sigue sin imprimir nada.
        """
        self.ejecutar_en_texto(self.mundo)
        self.mundo.reiniciar()

        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.mundo.verificar()

        self.assertEqual(salida.getvalue(), "")


class TestSalidaDeUnPlanQueFalla(EscenarioDeTerminal):
    """Lo que se imprime cuando falla una acción.

    La acción que falla tiene su línea, ``NO INICIA`` o ``NO TERMINA``, en el
    instante del fallo. Después van el error y el resumen.
    """

    def test_una_accion_que_no_puede_empezar(self) -> None:
        """Comprueba la línea ``NO INICIA`` y que la salida acaba con el error.

        La acción siguiente del plan no se imprime, porque no se llega a intentar.
        """
        plan = self.plan_que_falla_al_empezar()

        informe = self.ejecutar_en_texto(self.crear_mundo(plan))

        coger, entregar = plan[0].desc, plan[1].desc
        self.assertEqual(
            self.sucesos,
            [
                f"[t=  0.00s] INICIA  {coger}",
                f"[t=  1.00s] TERMINA {coger}",
                f"[t=  1.00s] NO INICIA {entregar}",
            ],
        )
        self.assertEqual(
            self.final,
            f"\n\nError en la simulación: {informe.error}\n\n{informe.resumen()}\n",
        )

    def test_una_accion_que_no_puede_terminar(self) -> None:
        """Comprueba la línea ``NO TERMINA``, en el instante en que acababa la acción.

        La entrega que falla tiene su línea ``INICIA`` en t=3, porque empezó.
        """
        plan = self.plan_que_falla_al_terminar()

        informe = self.ejecutar_en_texto(self.crear_mundo(plan))

        entregar = plan[4].desc
        self.assertIn(f"[t=  3.00s] INICIA  {entregar}", self.sucesos)
        self.assertEqual(self.sucesos[-1], f"[t=  5.00s] NO TERMINA {entregar}")
        self.assertEqual(
            self.final,
            f"\n\nError en la simulación: {informe.error}\n\n{informe.resumen()}\n",
        )
