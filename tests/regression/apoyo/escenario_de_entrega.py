"""El problema y los planes que comparten las pruebas del informe y de la terminal."""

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
    Mover,
    Mundo,
    Persona,
    PersonaTieneContenido,
)

if TYPE_CHECKING:
    from simulador_pddl import Accion, Objetivo


class EscenarioDeEntrega(unittest.TestCase):
    """Base de las pruebas de una ejecución: un dron lleva una caja a una persona.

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
