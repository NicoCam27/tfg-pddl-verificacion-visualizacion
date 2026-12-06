"""Pruebas de lo que imprime ``simulacion_texto()`` en la terminal."""

from __future__ import annotations

import contextlib
import io
import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import COMIDA
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Dron,
    EntregarCaja,
    Localizacion,
    Mover,
    Mundo,
    Persona,
)

if TYPE_CHECKING:
    from simulador_pddl import Accion


def crear_mundo_que_falla(*, al_terminar: bool) -> Mundo:
    """Crea un mundo cuyo plan falla al empezar o al terminar una acción.

    Al empezar: el dron va del depósito a loc1 de t=0 a t=1, y en t=1 intenta
    volver a salir del depósito. Al terminar: dos entregas de comida a la misma
    persona empiezan en t=1, y la que acaba en t=3 falla porque la persona ya
    recibió la comida en t=2.
    """
    deposito = Localizacion("deposito")
    loc1 = Localizacion("loc1")
    izquierdo = Brazo("izquierdo")
    derecho = Brazo("derecho")
    dron = Dron("dron1", deposito, [izquierdo, derecho])
    caja1 = Caja("caja1", deposito, COMIDA)
    caja2 = Caja("caja2", deposito, COMIDA)
    persona = Persona("persona1", deposito, COMIDA)

    if al_terminar:
        acciones: list[Accion] = [
            CogerCaja(dron, izquierdo, caja1, 0, 1),
            CogerCaja(dron, derecho, caja2, 0, 1),
            EntregarCaja(dron, izquierdo, caja1, persona, 1, 2),
            EntregarCaja(dron, derecho, caja2, persona, 1, 1),
        ]
    else:
        acciones = [
            Mover(dron, deposito, loc1, 0, 1),
            Mover(dron, deposito, loc1, 1, 1),
        ]
    return Mundo(
        acciones=acciones,
        localizaciones=[deposito, loc1],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona],
        contenidos=[COMIDA],
    )


class TestSalidaDeUnPlanQueFalla(unittest.TestCase):
    """La salida de texto nombra la acción que falla."""

    def test_la_salida_de_texto_nombra_la_accion_que_fallo(self) -> None:
        """Comprueba que la salida nombra la acción que falla, justo antes del error.

        La línea dice ``NO INICIA`` o ``NO TERMINA`` y va en el instante en que falla
        la acción: su inicio o su final.
        """
        casos = {
            False: (
                "[t=  1.00s] NO INICIA Mover(dron=dron1, origen=deposito, "
                "destino=loc1, inicio_sim=1, duracion_sim=1)"
            ),
            True: (
                "[t=  3.00s] NO TERMINA EntregarCaja(dron=dron1, brazo=izquierdo, "
                "caja=caja1, persona=persona1, inicio_sim=1, duracion_sim=2)"
            ),
        }
        for al_terminar, linea in casos.items():
            with self.subTest(al_terminar=al_terminar):
                mundo = crear_mundo_que_falla(al_terminar=al_terminar)
                salida = io.StringIO()
                with contextlib.redirect_stdout(salida):
                    informe = mundo.simulacion_texto()

                lineas = salida.getvalue().splitlines()
                error = f"Error en la simulación: {informe.error}"
                # Entre la línea y el error hay una línea en blanco.
                self.assertEqual(lineas[lineas.index(error) - 2], linea)
