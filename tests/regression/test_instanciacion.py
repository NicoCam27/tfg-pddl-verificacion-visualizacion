"""Pruebas de que se puede instanciar ``Mundo``.

Construyen un ``Mundo`` y comprueban que conserva sus listas y que las devuelve
como copias de solo lectura. Las pruebas de los objetos, las acciones y los
objetivos están en ``objetos/``, ``acciones/`` y ``objetivos/``.
"""

import unittest

from simulador_pddl import Mundo
from simulador_pddl.acciones import (
    CogerCaja,
)
from simulador_pddl.objetivos import (
    DronEnLocalizacion,
)
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)

# Los contenidos de las pruebas de este módulo. Un contenido no cambia,
# así que todas las pruebas pueden compartirlos.
COMIDA = Contenido("comida")


class TestMundoInstanciable(unittest.TestCase):
    """Un ``Mundo`` deja leer las listas que recibió, como copias."""

    def setUp(self) -> None:
        """Crea un problema con un objeto de cada tipo, una acción y un objetivo."""
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)
        self.listas: dict[str, list[object]] = {
            "acciones": [CogerCaja(dron, brazo, caja, inicio_sim=0)],
            "localizaciones": [deposito],
            "drones": [dron],
            "cajas": [caja],
            "personas": [Persona("persona1", deposito, COMIDA)],
            "contenidos": [COMIDA],
            "transportadores": [Transportador("transportador1", deposito, 4)],
            "objetivos": [DronEnLocalizacion(dron, deposito)],
        }
        self.mundo = Mundo(**self.listas)  # type: ignore[arg-type]

    def test_mundo_conserva_sus_listas(self) -> None:
        """Comprueba que cada propiedad da la lista que se pasó con su nombre."""
        for nombre, lista in self.listas.items():
            with self.subTest(nombre=nombre):
                self.assertEqual(getattr(self.mundo, nombre), lista)

    def test_sin_transportadores_ni_objetivos_da_listas_vacias(self) -> None:
        """Comprueba que ``None`` en las dos listas opcionales se lee como ``[]``."""
        listas = {**self.listas, "transportadores": None, "objetivos": None}
        mundo = Mundo(**listas)  # type: ignore[arg-type]

        self.assertEqual(mundo.transportadores, [])
        self.assertEqual(mundo.objetivos, [])

    def test_cambiar_las_listas_devueltas_no_cambia_el_mundo(self) -> None:
        """Comprueba que cada propiedad devuelve una lista nueva en cada llamada."""
        for nombre, lista in self.listas.items():
            with self.subTest(nombre=nombre):
                getattr(self.mundo, nombre).clear()

                self.assertEqual(getattr(self.mundo, nombre), lista)

    def test_las_listas_del_mundo_son_de_solo_lectura(self) -> None:
        """Comprueba que las propiedades no se pueden escribir."""
        for nombre in self.listas:
            with self.subTest(nombre=nombre), self.assertRaises(AttributeError):
                setattr(self.mundo, nombre, [])


if __name__ == "__main__":
    unittest.main()
