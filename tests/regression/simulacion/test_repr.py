"""Pruebas de ``repr()`` del mundo, la simulación, la instantánea y el informe."""

from __future__ import annotations

import unittest

from regression.apoyo.contenidos_y_localizaciones import DEPOSITO, LOCALIZACION1
from simulador_pddl import (
    Brazo,
    Dron,
    DronEnLocalizacion,
    Mover,
    Mundo,
)


class TestReprMundoSimulacionInstantaneaEInforme(unittest.TestCase):
    """``repr()`` del mundo, su simulación, su instantánea y su informe."""

    def setUp(self) -> None:
        """Crea un mundo con una acción y un objetivo."""
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.mundo = Mundo(
            acciones=[Mover(dron, DEPOSITO, LOCALIZACION1, 0, 1)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            objetivos=[DronEnLocalizacion(dron, LOCALIZACION1)],
        )

    def test_mundo(self) -> None:
        """Comprueba que el mundo muestra cuántas acciones y objetivos tiene."""
        self.assertEqual(repr(self.mundo), "Mundo(acciones=1, objetivos=1)")

    def test_simulacion(self) -> None:
        """Comprueba que la simulación muestra sus acciones, objetivos y tiempo."""
        self.assertEqual(
            repr(self.mundo._simulacion),
            "Simulacion(acciones=1, objetivos=1, tiempo_simulacion=0.0)",
        )

    def test_instantanea(self) -> None:
        """Comprueba que la instantánea muestra cuántos objetos capturó."""
        # Un dron y su brazo: el mundo no tiene cajas, personas ni transportadores.
        self.assertEqual(
            repr(self.mundo._simulacion._instantanea_inicial),
            "InstantaneaMundo(objetos=2)",
        )

    def test_informe_y_estado_de_objetivo(self) -> None:
        """Comprueba que el informe muestra su veredicto y cada estado, su objetivo.

        Antes de terminar el plan y después.
        """
        antes = self.mundo.avanzar_hasta(0)
        self.assertEqual(repr(antes), "InformeVerificacion(veredicto='INCOMPLETO')")
        self.assertEqual(
            repr(antes.estados_objetivos),
            "[EstadoObjetivo(DronEnLocalizacion(Dron('dron1'), "
            "Localizacion('localizacion1')), cumplido=False)]",
        )

        despues = self.mundo.verificar()
        self.assertEqual(repr(despues), "InformeVerificacion(veredicto='VÁLIDO')")
        self.assertEqual(
            repr(despues.estados_objetivos[0]),
            "EstadoObjetivo(DronEnLocalizacion(Dron('dron1'), "
            "Localizacion('localizacion1')), cumplido=True)",
        )
