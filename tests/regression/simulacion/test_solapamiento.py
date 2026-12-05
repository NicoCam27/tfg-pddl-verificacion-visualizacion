"""Pruebas de la regla de solapamiento entre las acciones de un dron.

La regla se aplica al ejecutar, cuando empieza cada acción: un movimiento ocupa el
dron entero, y cualquier otra acción solo el brazo que usa. Una acción que la
incumple deja el plan como ``"NO EJECUTABLE"``.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING, Any

from simulador_pddl.acciones import (
    CogerCaja,
    Mover,
    MoverTransportador,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Transportador,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from simulador_pddl.acciones import Accion

# Los contenidos y las localizaciones de los problemas de este módulo. Ni un
# contenido ni una localización cambian al ejecutar un plan, así que todas las
# pruebas pueden compartirlos.
COMIDA = Contenido("comida")
CONTENIDOS = (COMIDA,)
DEPOSITO = Localizacion("deposito")
LOCALIZACION1 = Localizacion("localizacion1")


class TestSolapamientoDentroDeUnDron(unittest.TestCase):
    """Un movimiento ocupa el dron entero, y cualquier otra acción solo su brazo."""

    def setUp(self) -> None:
        """Crea un dron con dos brazos, dos cajas y un transportador."""
        self.izquierda = Brazo("izquierda")
        self.derecha = Brazo("derecha")
        self.dron = Dron("dron1", DEPOSITO, [self.izquierda, self.derecha])
        self.caja_a = Caja("cajaA", DEPOSITO, COMIDA)
        self.caja_b = Caja("cajaB", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 2)

    def _objetos(self) -> dict[str, list[Any]]:
        """Devuelve los objetos del problema, con su transportador."""
        return {
            "localizaciones": [DEPOSITO, LOCALIZACION1],
            "drones": [self.dron],
            "cajas": [self.caja_a, self.caja_b],
            "personas": [],
            "contenidos": list(CONTENIDOS),
            "transportadores": [self.transportador],
        }

    def _comprobar_rechazo(self, acciones: Sequence[Accion], mensaje: str) -> None:
        """Comprueba que la segunda acción no empieza porque choca con la primera.

        El plan se ejecuta y se detiene al empezar la segunda acción, con
        ``mensaje`` como error.
        """
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, informe.NO_EJECUTABLE)
        self.assertEqual(informe.error, mensaje)
        self.assertFalse(acciones[1].iniciada)

    def test_coger_durante_un_mover_del_mismo_dron_se_rechaza(self) -> None:
        """Comprueba que un dron no puede coger una caja mientras se mueve.

        ``CogerCaja`` usa un brazo que el movimiento no nombra, así que solo la regla
        de que un movimiento ocupa el dron entero puede rechazarla.
        """
        acciones = [
            Mover(
                self.dron,
                DEPOSITO,
                LOCALIZACION1,
                inicio_sim=0,
                duracion_sim=2,
            ),
            CogerCaja(
                self.dron, self.izquierda, self.caja_a, inicio_sim=1, duracion_sim=1
            ),
        ]

        self._comprobar_rechazo(
            acciones,
            f"el dron dron1 no puede empezar {acciones[1].desc!r} en t=1 antes de "
            f"terminar {acciones[0].desc!r} en t=2",
        )

    def test_mover_durante_un_coger_del_mismo_dron_se_rechaza(self) -> None:
        """Comprueba que un dron no puede empezar a moverse mientras coge una caja."""
        acciones = [
            CogerCaja(
                self.dron, self.izquierda, self.caja_a, inicio_sim=0, duracion_sim=2
            ),
            Mover(
                self.dron,
                DEPOSITO,
                LOCALIZACION1,
                inicio_sim=1,
                duracion_sim=1,
            ),
        ]

        self._comprobar_rechazo(
            acciones,
            f"el dron dron1 no puede empezar {acciones[1].desc!r} en t=1 antes de "
            f"terminar {acciones[0].desc!r} en t=2",
        )

    def test_coger_durante_un_mover_transportador_del_mismo_dron_se_rechaza(
        self,
    ) -> None:
        """Comprueba que ``MoverTransportador`` ocupa el dron entero, como ``Mover``.

        ``CogerCaja`` usa el brazo que no sujeta el transportador.
        """
        acciones = [
            MoverTransportador(
                self.dron,
                self.izquierda,
                self.transportador,
                DEPOSITO,
                LOCALIZACION1,
                inicio_sim=0,
                duracion_sim=2,
            ),
            CogerCaja(
                self.dron, self.derecha, self.caja_a, inicio_sim=1, duracion_sim=1
            ),
        ]

        self._comprobar_rechazo(
            acciones,
            f"el dron dron1 no puede empezar {acciones[1].desc!r} en t=1 antes de "
            f"terminar {acciones[0].desc!r} en t=2",
        )

    def test_dos_brazos_de_un_dron_pueden_coger_a_la_vez(self) -> None:
        """Comprueba que se aceptan dos ``CogerCaja`` solapados con brazos distintos."""
        acciones = [
            CogerCaja(
                self.dron, self.izquierda, self.caja_a, inicio_sim=0, duracion_sim=1
            ),
            CogerCaja(
                self.dron, self.derecha, self.caja_b, inicio_sim=0, duracion_sim=1
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIs(self.izquierda.caja, self.caja_a)
        self.assertIs(self.derecha.caja, self.caja_b)

    def test_un_brazo_no_puede_coger_dos_cajas_a_la_vez(self) -> None:
        """Comprueba que se rechazan dos ``CogerCaja`` solapados con el mismo brazo."""
        acciones = [
            CogerCaja(
                self.dron, self.izquierda, self.caja_a, inicio_sim=0, duracion_sim=2
            ),
            CogerCaja(
                self.dron, self.izquierda, self.caja_b, inicio_sim=1, duracion_sim=1
            ),
        ]

        self._comprobar_rechazo(
            acciones,
            f"el brazo izquierda del dron dron1 no puede empezar {acciones[1].desc!r} "
            f"en t=1 antes de terminar {acciones[0].desc!r} en t=2",
        )
