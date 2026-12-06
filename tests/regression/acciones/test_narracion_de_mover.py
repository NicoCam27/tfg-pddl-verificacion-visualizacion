"""Pruebas del mensaje que registra un dron al moverse.

Los drones narran lo que hacen con ``logging``. El mensaje de ``Mover`` dice
además lo que lleva el dron, en singular o en plural. Las pruebas lo leen del
registrador del dron, sin pasar por la terminal.
"""

from __future__ import annotations

import unittest

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    MEDICINA,
)
from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    Mover,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Dron,
    Transportador,
)


class TestMensajeDeRegistroDeMover(unittest.TestCase):
    """El mensaje que registra un dron cuando se mueve dice lo que lleva."""

    def test_mensaje_sin_llevar_nada(self) -> None:
        """Comprueba que un dron que se mueve sin llevar nada registra un solo mensaje.

        Solo nombra el origen y el destino, sin la parte de lo que lleva.
        """
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])

        acciones = [Mover(dron, DEPOSITO, LOCALIZACION1, inicio_sim=0, duracion_sim=1)]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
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
            [f"El dron dron1 se ha movido de {DEPOSITO} a {LOCALIZACION1}"],
        )

    def test_mensaje_con_cajas_y_un_transportador(self) -> None:
        """Comprueba que un dron con dos cajas y un transportador usa plural y singular.

        El mensaje termina en ``"con 2 cajas y 1 transportador"``.
        """
        brazos = [Brazo("brazo1"), Brazo("brazo2"), Brazo("brazo3")]
        dron = Dron("dron1", DEPOSITO, brazos)
        cajas = [Caja("caja1", DEPOSITO, COMIDA), Caja("caja2", DEPOSITO, MEDICINA)]
        transportador = Transportador("transportador1", DEPOSITO, 4)

        acciones = [
            CogerCaja(dron, brazos[0], cajas[0], inicio_sim=0, duracion_sim=1),
            CogerCaja(dron, brazos[1], cajas[1], inicio_sim=0, duracion_sim=1),
            CogerTransportador(
                dron, brazos[2], transportador, inicio_sim=0, duracion_sim=1
            ),
            Mover(dron, DEPOSITO, LOCALIZACION1, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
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
            f"El dron dron1 se ha movido de {DEPOSITO} a {LOCALIZACION1} "
            "con 2 cajas y 1 transportador",
        )

    def test_mensaje_con_una_caja(self) -> None:
        """Comprueba que el mensaje de un dron con una sola caja dice ``"1 caja"``."""
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)

        acciones = [
            CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
            Mover(dron, DEPOSITO, LOCALIZACION1, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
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
            f"El dron dron1 se ha movido de {DEPOSITO} a {LOCALIZACION1} con 1 caja",
        )

    def test_mensaje_con_transportadores_y_sin_cajas(self) -> None:
        """Comprueba que un dron con dos transportadores y sin cajas usa el plural.

        El mensaje termina en ``"con 2 transportadores"``, sin la parte de las cajas.
        """
        brazos = [Brazo("brazo1"), Brazo("brazo2")]
        dron = Dron("dron1", DEPOSITO, brazos)
        transportadores = [
            Transportador("transportador1", DEPOSITO, 4),
            Transportador("transportador2", DEPOSITO, 4),
        ]

        acciones = [
            CogerTransportador(
                dron, brazos[0], transportadores[0], inicio_sim=0, duracion_sim=1
            ),
            CogerTransportador(
                dron, brazos[1], transportadores[1], inicio_sim=0, duracion_sim=1
            ),
            Mover(dron, DEPOSITO, LOCALIZACION1, inicio_sim=1, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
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
            f"El dron dron1 se ha movido de {DEPOSITO} a {LOCALIZACION1} "
            "con 2 transportadores",
        )
