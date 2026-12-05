"""Pruebas de ``repr()`` de los objetivos, el mundo y los informes.

Comprueban ``repr()`` de los objetivos, que es lo que muestra una lista de ellos,
y del mundo, la simulación, la instantánea y el informe. Las pruebas de los textos
de los objetos están en ``objetos/test_objetos.py`` y las de las acciones, en
``acciones/test_acciones.py``.
"""

from __future__ import annotations

import logging
import unittest

from simulador_pddl import (
    Brazo,
    Contenido,
    Dron,
    DronEnLocalizacion,
    Localizacion,
    Mover,
    Mundo,
    Persona,
    PersonaTieneContenido,
    Transportador,
    TransportadorEnLocalizacion,
)

# Los contenidos de los problemas de este módulo. Un contenido no cambia al
# ejecutar un plan, así que todas las pruebas pueden compartirlos.
COMIDA = Contenido("comida")


class TestReprObjetivos(unittest.TestCase):
    """``repr()`` de cada tipo de objetivo."""

    def setUp(self) -> None:
        """Crea los objetos a los que se refieren los objetivos."""
        self.deposito = Localizacion("deposito")
        self.dron = Dron("dron1", self.deposito, [Brazo("brazo")])
        self.persona = Persona("persona1", self.deposito, COMIDA)
        self.transportador = Transportador("transportador1", self.deposito, 2)

    def test_persona_tiene_contenido(self) -> None:
        """Comprueba que el objetivo muestra su persona y su contenido.

        ``repr()`` muestra la llamada que lo construye, y ``str()``, su descripción.
        """
        objetivo = PersonaTieneContenido(self.persona, COMIDA)
        self.assertEqual(
            repr(objetivo),
            "PersonaTieneContenido(Persona('persona1'), Contenido('comida'))",
        )
        self.assertEqual(str(objetivo), objetivo._describir())

    def test_dron_en_localizacion(self) -> None:
        """Comprueba que el objetivo muestra su dron y su localización."""
        objetivo = DronEnLocalizacion(self.dron, self.deposito)
        self.assertEqual(
            repr(objetivo),
            "DronEnLocalizacion(Dron('dron1'), Localizacion('deposito'))",
        )

    def test_transportador_en_localizacion(self) -> None:
        """Comprueba que el objetivo muestra su transportador y su localización."""
        objetivo = TransportadorEnLocalizacion(self.transportador, self.deposito)
        self.assertEqual(
            repr(objetivo),
            "TransportadorEnLocalizacion(Transportador('transportador1'), "
            "Localizacion('deposito'))",
        )

    def test_una_lista_de_objetivos_muestra_cada_objetivo(self) -> None:
        """Comprueba que una lista de objetivos no muestra direcciones de memoria."""
        objetivos = [
            PersonaTieneContenido(self.persona, COMIDA),
            DronEnLocalizacion(self.dron, self.deposito),
        ]
        self.assertEqual(
            str(objetivos),
            "[PersonaTieneContenido(Persona('persona1'), Contenido('comida')), "
            "DronEnLocalizacion(Dron('dron1'), Localizacion('deposito'))]",
        )
        self.assertEqual(str(objetivos[0]), objetivos[0]._describir())


class TestReprMundoSimulacionInstantaneaEInforme(unittest.TestCase):
    """``repr()`` del mundo, su simulación, su instantánea y su informe."""

    def setUp(self) -> None:
        """Silencia el registro y crea un mundo con una acción y un objetivo."""
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        deposito = Localizacion("deposito")
        loc1 = Localizacion("loc1")
        dron = Dron("dron1", deposito, [Brazo("brazo")])
        self.mundo = Mundo(
            acciones=[Mover(dron, deposito, loc1, 0, 1)],
            localizaciones=[deposito, loc1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            objetivos=[DronEnLocalizacion(dron, loc1)],
        )

    def test_mundo_y_simulacion(self) -> None:
        """Comprueba ``repr()`` del mundo y de su simulación.

        Ambos cuentan acciones y objetivos. La simulación muestra además su tiempo.
        """
        self.assertEqual(repr(self.mundo), "Mundo(acciones=1, objetivos=1)")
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

        ``str()`` de cada estado lleva además una marca: ``[OK]`` si el objetivo se
        cumple y ``[--]`` si no.
        """
        antes = self.mundo._simulacion._crear_informe()
        self.assertEqual(repr(antes), "InformeVerificacion(veredicto='INCOMPLETO')")
        self.assertEqual(
            repr(antes.estados_objetivos),
            "[EstadoObjetivo(DronEnLocalizacion(Dron('dron1'), Localizacion('loc1')), "
            "cumplido=False)]",
        )

        despues = self.mundo.verificar()
        self.assertEqual(repr(despues), "InformeVerificacion(veredicto='VÁLIDO')")
        self.assertEqual(
            repr(despues.estados_objetivos[0]),
            "EstadoObjetivo(DronEnLocalizacion(Dron('dron1'), Localizacion('loc1')), "
            "cumplido=True)",
        )
        # str() de un informe es su resumen.
        self.assertEqual(str(despues), despues.resumen())

        self.assertEqual(
            str(antes.estados_objetivos[0]),
            "[--] el dron dron1 está en la localización loc1",
        )
        self.assertEqual(
            str(despues.estados_objetivos[0]),
            "[OK] el dron dron1 está en la localización loc1",
        )


if __name__ == "__main__":
    unittest.main()
