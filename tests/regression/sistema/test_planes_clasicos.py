"""Pruebas de que un plan clásico se simula como una secuencia de pasos.

Un planificador clásico devuelve una secuencia de pasos sin tiempos. Se escribe
numerando los pasos desde 0: la acción del paso ``i`` empieza en ``i`` y dura 1.
Como las acciones no se solapan, entre el inicio y el final de una acción no
ocurre nada más, así que aplicar sus efectos en dos fases produce el mismo
estado que aplicarlos a la vez, como en PDDL clásico.

Por tanto, un plan clásico que resuelve el problema es ``"VÁLIDO"``, un paso
imposible hace que el plan sea ``"NO EJECUTABLE"`` justo en ese paso, y el
veredicto no depende de la duración elegida para los pasos.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    LOCALIZACION2,
    MEDICINA,
)
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Dron,
    EntregarCaja,
    InformeVerificacion,
    Mover,
    Mundo,
    Persona,
    PersonaTieneContenido,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from simulador_pddl import Accion

# Duraciones de paso distintas de la convención (1), con las que se repite cada
# plan.
OTRAS_DURACIONES_PASO = (5, 0.5)


def construir_mundo(duracion_paso: float, *, omitir_regreso: bool = False) -> Mundo:
    """Construye el mundo de un plan clásico de dos entregas.

    El dron entrega ``comida`` a ``persona1`` en ``localizacion1``, vuelve al
    depósito y entrega ``medicina`` a ``persona2`` en ``localizacion2``: siete
    pasos. El paso ``i`` empieza en ``i * duracion_paso`` y dura ``duracion_paso``.

    Args:
        duracion_paso: La duración de cada paso del plan.
        omitir_regreso: Si es ``True``, se quita el paso 3 (el regreso al
            depósito), así que en el nuevo paso 3 el dron intenta coger una caja
            que está en otra localización.
    """
    brazo = Brazo("brazo")
    dron = Dron("dron1", DEPOSITO, [brazo])
    caja1 = Caja("caja1", DEPOSITO, COMIDA)
    caja2 = Caja("caja2", DEPOSITO, MEDICINA)
    persona1 = Persona("persona1", LOCALIZACION1, COMIDA)
    persona2 = Persona("persona2", LOCALIZACION2, MEDICINA)

    # Los pasos del plan clásico, en orden y sin tiempos: cada uno construye su
    # acción a partir del inicio y la duración que le corresponden.
    pasos: list[Callable[[float, float], Accion]] = [
        lambda i, d: CogerCaja(dron, brazo, caja1, i, d),
        lambda i, d: Mover(dron, DEPOSITO, LOCALIZACION1, i, d),
        lambda i, d: EntregarCaja(dron, brazo, caja1, persona1, i, d),
        lambda i, d: Mover(dron, LOCALIZACION1, DEPOSITO, i, d),
        lambda i, d: CogerCaja(dron, brazo, caja2, i, d),
        lambda i, d: Mover(dron, DEPOSITO, LOCALIZACION2, i, d),
        lambda i, d: EntregarCaja(dron, brazo, caja2, persona2, i, d),
    ]
    if omitir_regreso:
        del pasos[3]

    acciones = [
        paso(numero * duracion_paso, duracion_paso) for numero, paso in enumerate(pasos)
    ]
    return Mundo(
        acciones=acciones,
        localizaciones=[DEPOSITO, LOCALIZACION1, LOCALIZACION2],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona1, persona2],
        contenidos=[COMIDA, MEDICINA],
        objetivos=[
            PersonaTieneContenido(persona1, COMIDA),
            PersonaTieneContenido(persona2, MEDICINA),
        ],
    )


class TestPlanesClasicos(unittest.TestCase):
    """Un plan clásico, escrito con un paso por unidad de tiempo."""

    def test_plan_clasico_que_resuelve_el_problema_es_valido(self) -> None:
        """Comprueba que un plan clásico que resuelve el problema es ``"VÁLIDO"``."""
        informe = construir_mundo(1).verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)
        self.assertEqual(informe.acciones_terminadas, 7)

    def test_duracion_por_defecto_basta_para_un_plan_clasico(self) -> None:
        """Comprueba que basta con dar el inicio: la duración vale 1 por defecto.

        Es la forma más corta de escribir un plan clásico:
        ``CogerCaja(dron, brazo, caja, 0)``.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        persona = Persona("persona1", LOCALIZACION1, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, 0),
                Mover(dron, DEPOSITO, LOCALIZACION1, 1),
                EntregarCaja(dron, brazo, caja, persona, 2),
            ],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA],
            objetivos=[PersonaTieneContenido(persona, COMIDA)],
        )

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)
        self.assertEqual(informe.estados_objetivos[0].logrado_en, 3)

    def test_paso_imposible_falla_en_ese_paso(self) -> None:
        """Comprueba que un paso imposible da ``"NO EJECUTABLE"`` en ese paso.

        Sin el regreso al depósito, el paso 3 intenta coger ``caja2`` desde
        ``localizacion1``: terminan los pasos 0, 1 y 2, y la ejecución se detiene ahí.
        """
        informe = construir_mundo(1, omitir_regreso=True).verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.NO_EJECUTABLE)
        self.assertEqual(informe.acciones_terminadas, 3)
        self.assertIsNotNone(informe.error)
        self.assertIn("caja2", informe.error or "")


class TestDuracionDelPaso(unittest.TestCase):
    """Un plan clásico da lo mismo con otra duración de los pasos que con 1."""

    def test_plan_que_resuelve_el_problema_es_valido_con_cualquier_duracion(
        self,
    ) -> None:
        """Comprueba que el plan es ``"VÁLIDO"`` con otras duraciones de paso.

        Cada objetivo se logra al final de la misma entrega, así que su instante
        es el número de pasos transcurridos multiplicado por la duración.
        """
        for duracion in OTRAS_DURACIONES_PASO:
            with self.subTest(duracion_paso=duracion):
                informe = construir_mundo(duracion).verificar()

                self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)
                logrados = [e.logrado_en for e in informe.estados_objetivos]
                self.assertEqual(logrados, [3 * duracion, 7 * duracion])

    def test_paso_imposible_falla_en_el_mismo_paso_con_cualquier_duracion(
        self,
    ) -> None:
        """Comprueba que el error es el mismo que con duración 1, en el mismo paso."""
        esperado = construir_mundo(1, omitir_regreso=True).verificar().error

        for duracion in OTRAS_DURACIONES_PASO:
            with self.subTest(duracion_paso=duracion):
                informe = construir_mundo(duracion, omitir_regreso=True).verificar()

                self.assertEqual(informe.veredicto, InformeVerificacion.NO_EJECUTABLE)
                self.assertEqual(informe.acciones_terminadas, 3)
                # El mensaje no incluye tiempos, así que es el mismo.
                self.assertEqual(informe.error, esperado)
