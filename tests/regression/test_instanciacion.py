"""Pruebas de que se pueden instanciar las acciones, los objetivos y ``Mundo``.

``Accion`` es abstracta: una subclase a la que le falta ``objetos``,
``_iniciar_ejecucion()`` o ``_terminar_ejecucion()`` no se puede construir, y el
error solo aparece cuando un plan la usa. La primera prueba lo comprueba para las
nueve acciones. Las demás construyen las acciones, los tres objetivos y un
``Mundo`` y comprueban que conservan sus argumentos. Las pruebas de los objetos
están en ``objetos/test_objetos.py``.
"""

import unittest

from simulador_pddl import Mundo
from simulador_pddl.acciones import (
    Accion,
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    Mover,
    MoverTransportador,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
    SoltarTransportador,
)
from simulador_pddl.objetivos import (
    DronEnLocalizacion,
    PersonaTieneContenido,
    TransportadorEnLocalizacion,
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


TODAS_LAS_CLASES_ACCION = [
    Mover,
    CogerCaja,
    EntregarCaja,
    Soltar,
    MoverTransportador,
    CogerTransportador,
    SoltarTransportador,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
]


class TestAccionesInstanciables(unittest.TestCase):
    """Cada clase de acción implementa los miembros abstractos de ``Accion``."""

    def test_cada_clase_de_accion_implementa_los_miembros_abstractos(self) -> None:
        """Comprueba que a ninguna clase de acción le queda un miembro abstracto."""
        for cls in TODAS_LAS_CLASES_ACCION:
            with self.subTest(cls=cls.__name__):
                for miembro in ("objetos", "_iniciar_ejecucion", "_terminar_ejecucion"):
                    self.assertIn(miembro, cls.__dict__)
                self.assertEqual(cls.__abstractmethods__, frozenset())

    def test_la_lista_de_acciones_tiene_todas_las_de_la_biblioteca(self) -> None:
        """Comprueba que ``TODAS_LAS_CLASES_ACCION`` tiene todas las acciones.

        Las pruebas que recorren las acciones usan esa lista, escrita a mano. Si se
        añadiera una acción a la biblioteca sin añadirla a la lista, esas pruebas no
        la comprobarían.
        """
        self.assertEqual(set(Accion.__subclasses__()), set(TODAS_LAS_CLASES_ACCION))


class TestAccionesConservanSusArgumentos(unittest.TestCase):
    """Cada acción devuelve en sus propiedades los argumentos con que se construyó."""

    def test_cada_accion_conserva_sus_argumentos(self) -> None:
        """Comprueba cada propiedad pública de las nueve acciones.

        Cada argumento objeto se lee en la propiedad del mismo nombre y es el mismo
        objeto, no una copia. Los tiempos dan también ``tiempo_fin``.
        """
        deposito, destino = Localizacion("deposito"), Localizacion("destino")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, Contenido("comida"))
        persona = Persona("persona1", deposito, Contenido("comida"))
        transportador = Transportador("transportador1", deposito, 1)
        argumentos: dict[type, dict[str, object]] = {
            Mover: {"dron": dron, "origen": deposito, "destino": destino},
            CogerCaja: {"dron": dron, "brazo": brazo, "caja": caja},
            EntregarCaja: {
                "dron": dron,
                "brazo": brazo,
                "caja": caja,
                "persona": persona,
            },
            Soltar: {"dron": dron, "brazo": brazo, "caja": caja},
            MoverTransportador: {
                "dron": dron,
                "brazo": brazo,
                "transportador": transportador,
                "origen": deposito,
                "destino": destino,
            },
            CogerTransportador: {
                "dron": dron,
                "brazo": brazo,
                "transportador": transportador,
            },
            SoltarTransportador: {
                "dron": dron,
                "brazo": brazo,
                "transportador": transportador,
            },
            PonerCajaEnTransportador: {
                "dron": dron,
                "brazo": brazo,
                "caja": caja,
                "transportador": transportador,
            },
            SacarCajaDeTransportador: {
                "dron": dron,
                "brazo": brazo,
                "caja": caja,
                "transportador": transportador,
            },
        }
        self.assertEqual(set(argumentos), set(TODAS_LAS_CLASES_ACCION))

        for cls, objetos in argumentos.items():
            with self.subTest(cls=cls.__name__):
                accion = cls(**objetos, inicio_sim=2, duracion_sim=3)
                for nombre, objeto in objetos.items():
                    self.assertIs(getattr(accion, nombre), objeto)
                self.assertEqual(accion.inicio_sim, 2)
                self.assertEqual(accion.duracion_sim, 3)
                self.assertEqual(accion.tiempo_fin, 5)


class TestObjetivosInstanciables(unittest.TestCase):
    """Cada objetivo se puede construir y conserva sus argumentos."""

    def setUp(self) -> None:
        """Crea una localización para los objetos de los objetivos."""
        self.deposito = Localizacion("deposito")

    def test_persona_tiene_contenido_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su persona y su contenido."""
        persona = Persona("persona1", self.deposito, COMIDA)
        objetivo = PersonaTieneContenido(persona, COMIDA)

        self.assertIs(objetivo.persona, persona)
        self.assertEqual(objetivo.contenido, COMIDA)

    def test_dron_en_localizacion_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su dron y su localización."""
        dron = Dron("dron1", self.deposito, [Brazo("brazo")])
        meta = Localizacion("meta")
        objetivo = DronEnLocalizacion(dron, meta)

        self.assertIs(objetivo.dron, dron)
        self.assertEqual(objetivo.localizacion, meta)

    def test_transportador_en_localizacion_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su transportador y su localización."""
        transportador = Transportador("transportador1", self.deposito, 4)
        meta = Localizacion("meta")
        objetivo = TransportadorEnLocalizacion(transportador, meta)

        self.assertIs(objetivo.transportador, transportador)
        self.assertEqual(objetivo.localizacion, meta)

    def test_objetos_de_cada_objetivo_indexados_por_su_rol(self) -> None:
        """Comprueba que ``objetos`` da los argumentos de cada objetivo por su rol."""
        persona = Persona("persona1", self.deposito, COMIDA)
        dron = Dron("dron1", self.deposito, [Brazo("brazo")])
        transportador = Transportador("transportador1", self.deposito, 4)
        localizacion_final = Localizacion("localizacion_final")
        esperados = {
            PersonaTieneContenido(persona, COMIDA): {
                "persona": persona,
                "contenido": COMIDA,
            },
            DronEnLocalizacion(dron, localizacion_final): {
                "dron": dron,
                "localizacion": localizacion_final,
            },
            TransportadorEnLocalizacion(transportador, localizacion_final): {
                "transportador": transportador,
                "localizacion": localizacion_final,
            },
        }
        for objetivo, objetos in esperados.items():
            with self.subTest(objetivo=objetivo):
                self.assertEqual(objetivo.objetos, objetos)

    def test_cambiar_los_objetos_devueltos_no_cambia_el_objetivo(self) -> None:
        """Comprueba que ``objetos`` devuelve un diccionario nuevo en cada llamada."""
        dron = Dron("dron1", self.deposito, [Brazo("brazo")])
        localizacion_final = Localizacion("localizacion_final")
        objetivo = DronEnLocalizacion(dron, localizacion_final)

        objetivo.objetos["localizacion"] = self.deposito

        self.assertEqual(objetivo.objetos["localizacion"], localizacion_final)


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
