"""Pruebas de ``repr()`` de las acciones, los objetivos, el mundo y los informes.

Comprueban ``repr()`` de los objetivos y las acciones, que es lo que muestra una
lista de ellos, y del mundo, la simulación, la instantánea y el informe. Las
pruebas de ``str()`` de los objetos están en ``objetos/test_objetos.py``.
"""

from __future__ import annotations

import logging
import unittest

from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Contenido,
    Dron,
    DronEnLocalizacion,
    Localizacion,
    Mover,
    MoverTransportador,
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


class TestReprAcciones(unittest.TestCase):
    """``repr()`` de las acciones: la llamada que construye cada una."""

    def setUp(self) -> None:
        """Crea los objetos que usan las acciones."""
        self.deposito = Localizacion("deposito")
        self.loc1 = Localizacion("loc1")
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", self.deposito, [self.brazo])
        self.caja = Caja("caja1", self.deposito, COMIDA)
        self.transportador = Transportador("transportador1", self.deposito, 2)

    def test_objetos_en_el_orden_de_los_argumentos(self) -> None:
        """Comprueba que los objetos aparecen como se pasan y después los tiempos."""
        accion = MoverTransportador(
            self.dron, self.brazo, self.transportador, self.deposito, self.loc1, 2, 1.5
        )
        self.assertEqual(
            repr(accion),
            "MoverTransportador(Dron('dron1'), Brazo('brazo'), "
            "Transportador('transportador1'), Localizacion('deposito'), "
            "Localizacion('loc1'), "
            "inicio_sim=2, duracion_sim=1.5)",
        )

    def test_desc_no_se_muestra(self) -> None:
        """Comprueba que una descripción dada por el usuario no cambia ``repr()``."""
        accion = CogerCaja(self.dron, self.brazo, self.caja, 0, desc="(load d1 b1)")
        self.assertEqual(
            repr(accion),
            "CogerCaja(Dron('dron1'), Brazo('brazo'), Caja('caja1'), "
            "inicio_sim=0, duracion_sim=1.0)",
        )
        self.assertEqual(accion.desc, "(load d1 b1)")

    def test_una_lista_de_acciones_muestra_cada_accion(self) -> None:
        """Comprueba que imprimir un plan no muestra direcciones de memoria."""
        plan = [Mover(self.dron, self.deposito, self.loc1, 0, 1)]
        self.assertEqual(
            str(plan),
            "[Mover(Dron('dron1'), Localizacion('deposito'), Localizacion('loc1'), "
            "inicio_sim=0, duracion_sim=1)]",
        )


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
