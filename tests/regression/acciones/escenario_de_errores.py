"""El problema y la comprobación comunes a las pruebas de errores de las acciones."""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    MEDICINA,
)
from regression.apoyo.estado import estado_de
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetos import Brazo, Caja, Dron, Persona, Transportador

if TYPE_CHECKING:
    from simulador_pddl.acciones import Accion


class EscenarioDeErrores(unittest.TestCase):
    """Base de las pruebas de errores de las acciones: un problema con dos drones.

    No tiene pruebas propias. ``dron1`` tiene dos brazos y ``dron2``, uno. Casi
    todo está en el depósito; los objetos "lejos" están en otra localización, para
    los planes en los que el dron no está junto a lo que usa.
    """

    def setUp(self) -> None:
        """Crea los drones, las cajas, las personas y los transportadores."""
        self.brazo1 = Brazo("brazo1")
        self.brazo2 = Brazo("brazo2")
        self.brazo3 = Brazo("brazo3")
        self.dron1 = Dron("dron1", DEPOSITO, [self.brazo1, self.brazo2])
        self.dron2 = Dron("dron2", DEPOSITO, [self.brazo3])
        self.caja1 = Caja("caja1", DEPOSITO, COMIDA)
        self.caja2 = Caja("caja2", DEPOSITO, COMIDA)
        self.caja_medicina = Caja("caja_medicina", DEPOSITO, MEDICINA)
        self.caja_lejos = Caja("caja_lejos", LOCALIZACION1, COMIDA)
        self.persona1 = Persona("persona1", DEPOSITO, COMIDA)
        self.persona_lejos = Persona("persona_lejos", LOCALIZACION1, COMIDA)
        self.transportador1 = Transportador("transportador1", DEPOSITO, 1)
        self.transportador2 = Transportador("transportador2", DEPOSITO, 1)
        self.transportador_lejos = Transportador(
            "transportador_lejos", LOCALIZACION1, 1
        )

    def crear_mundo(self, acciones: list[Accion]) -> Mundo:
        """Crea un mundo con los objetos del escenario y las acciones dadas."""
        return Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron1, self.dron2],
            cajas=[self.caja1, self.caja2, self.caja_medicina, self.caja_lejos],
            personas=[self.persona1, self.persona_lejos],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[
                self.transportador1,
                self.transportador2,
                self.transportador_lejos,
            ],
        )

    def comprobar_fallo(
        self, acciones: list[Accion], mensaje: str, *, al_terminar: bool = False
    ) -> None:
        """Comprueba que la última acción del plan falla con ``mensaje``.

        El plan se ejecuta hasta poco antes del fallo, se guarda el estado de todos
        los objetos y se sigue hasta el final. Se comprueba que el plan no es
        ejecutable, qué acción falla y en qué instante, el mensaje, que la acción no
        llega a empezar y que el estado no cambia.

        Args:
            acciones: El plan. La acción que tiene que fallar es la última.
            mensaje: El error completo que tiene que dar el informe.
            al_terminar: Si es ``True``, la acción empieza y falla al terminar.
        """
        fallida = acciones[-1]
        instante = fallida.tiempo_fin if al_terminar else fallida.inicio_sim
        objetos = [
            self.brazo1,
            self.brazo2,
            self.brazo3,
            self.dron1,
            self.dron2,
            self.caja1,
            self.caja2,
            self.caja_medicina,
            self.caja_lejos,
            self.persona1,
            self.persona_lejos,
            self.transportador1,
            self.transportador2,
            self.transportador_lejos,
        ]
        mundo = self.crear_mundo(acciones)

        # Un cuarto de segundo antes no pasa nada más en ningún plan de estas pruebas.
        mundo.avanzar_hasta(instante - 0.25)
        estado_antes = estado_de(objetos)
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, fallida)
        self.assertEqual(informe.fallo_en, instante)
        self.assertEqual(informe.error, mensaje)
        self.assertIs(fallida.iniciada, al_terminar)
        self.assertEqual(estado_de(objetos), estado_antes)
