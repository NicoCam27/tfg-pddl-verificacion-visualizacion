"""Pruebas de ``Mover``.

El origen de un movimiento es una condición ``at start``: si no es donde está el
dron, el plan falla al empezar la acción. Las demás pruebas comprueban el mensaje
que registra el dron al moverse, que dice lo que lleva.
"""

from __future__ import annotations

import unittest

from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    Mover,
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

# Los contenidos de los problemas de este módulo. Un contenido no cambia al
# ejecutar un plan, así que todas las pruebas pueden compartirlos.
COMIDA = Contenido("comida")
MEDICINA = Contenido("medicina")


class TestOrigenDeMover(unittest.TestCase):
    """``Mover``: el origen es una condición ``at start``."""

    def test_origen_incorrecto_falla_al_empezar(self) -> None:
        """Comprueba que un ``Mover`` desde donde no está el dron falla al empezar."""
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        localizacion2 = Localizacion("localizacion2")
        dron = Dron("dron1", deposito, [Brazo("brazo")])

        acciones = [
            Mover(dron, localizacion1, localizacion2, inicio_sim=0, duracion_sim=3)
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1, localizacion2],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no está en la localización localizacion1, "
            "está en la localización deposito",
            informe.error or "",
        )
        self.assertFalse(acciones[0].iniciada)
        self.assertEqual(dron.localizacion, deposito)


class TestMensajeDeRegistroDeMover(unittest.TestCase):
    """El mensaje que registra un dron cuando se mueve dice lo que lleva."""

    def test_mensaje_sin_llevar_nada(self) -> None:
        """Comprueba que un dron que se mueve sin llevar nada registra un solo mensaje.

        Solo nombra el origen y el destino, sin la parte de lo que lleva.
        """
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        dron = Dron("dron1", deposito, [Brazo("brazo")])

        acciones = [Mover(dron, deposito, localizacion1, inicio_sim=0, duracion_sim=1)]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
        )
        with self.assertLogs("simulador_pddl.objetos.dron", level="INFO") as registros:
            informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(
            [registro.getMessage() for registro in registros.records],
            [f"El dron dron1 se ha movido de {deposito} a {localizacion1}"],
        )

    def test_mensaje_con_cajas_y_un_transportador(self) -> None:
        """Comprueba que un dron con dos cajas y un transportador usa plural y singular.

        El mensaje termina en ``"con 2 cajas y 1 transportador"``.
        """
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        brazos = [Brazo("brazo1"), Brazo("brazo2"), Brazo("brazo3")]
        dron = Dron("dron1", deposito, brazos)
        cajas = [Caja("caja1", deposito, COMIDA), Caja("caja2", deposito, MEDICINA)]
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerCaja(dron, brazos[0], cajas[0], inicio_sim=0, duracion_sim=1),
            CogerCaja(dron, brazos[1], cajas[1], inicio_sim=0, duracion_sim=1),
            CogerTransportador(
                dron, brazos[2], transportador, inicio_sim=0, duracion_sim=1
            ),
            Mover(dron, deposito, localizacion1, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=cajas,
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[transportador],
        )
        with self.assertLogs("simulador_pddl.objetos.dron", level="INFO") as registros:
            informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(
            registros.records[-1].getMessage(),
            f"El dron dron1 se ha movido de {deposito} a {localizacion1} "
            "con 2 cajas y 1 transportador",
        )

    def test_mensaje_con_una_caja(self) -> None:
        """Comprueba que el mensaje de un dron con una sola caja dice ``"1 caja"``."""
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)

        acciones = [
            CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
            Mover(dron, deposito, localizacion1, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )
        with self.assertLogs("simulador_pddl.objetos.dron", level="INFO") as registros:
            informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(
            registros.records[-1].getMessage(),
            f"El dron dron1 se ha movido de {deposito} a {localizacion1} con 1 caja",
        )

    def test_mensaje_con_transportadores_y_sin_cajas(self) -> None:
        """Comprueba que un dron con dos transportadores y sin cajas usa el plural.

        El mensaje termina en ``"con 2 transportadores"``, sin la parte de las cajas.
        """
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        brazos = [Brazo("brazo1"), Brazo("brazo2")]
        dron = Dron("dron1", deposito, brazos)
        transportadores = [
            Transportador("transportador1", deposito, 4),
            Transportador("transportador2", deposito, 4),
        ]

        acciones = [
            CogerTransportador(
                dron, brazos[0], transportadores[0], inicio_sim=0, duracion_sim=1
            ),
            CogerTransportador(
                dron, brazos[1], transportadores[1], inicio_sim=0, duracion_sim=1
            ),
            Mover(dron, deposito, localizacion1, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=transportadores,
        )
        with self.assertLogs("simulador_pddl.objetos.dron", level="INFO") as registros:
            informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(
            registros.records[-1].getMessage(),
            f"El dron dron1 se ha movido de {deposito} a {localizacion1} "
            "con 2 transportadores",
        )
