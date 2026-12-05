"""Pruebas de los objetivos.

Cada objetivo se construye con argumentos válidos y los conserva. Con argumentos
de tipo incorrecto lanza ``TypeError``, y los objetos a los que se refiere no se
pueden cambiar después (``AttributeError``). Un objetivo de entrega se cumple
cuando la persona posee una caja con su contenido, y uno de localización, cuando
su objeto está en ella. Las últimas pruebas comprueban los textos: ``repr()``
muestra la llamada que construye el objetivo y ``str()``, su descripción.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from regression.apoyo.valores_incorrectos import NO_CONTENIDOS, NO_LOCALIZACIONES
from simulador_pddl.acciones import CogerCaja, EntregarCaja, Mover
from simulador_pddl.mundo import Mundo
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

if TYPE_CHECKING:
    from simulador_pddl.objetivos import Objetivo

# Los contenidos y la localización de las pruebas de este módulo. Ni un contenido
# ni una localización cambian, así que todas las pruebas pueden compartirlos.
COMIDA = Contenido("comida")
MEDICINA = Contenido("medicina")
DEPOSITO = Localizacion("deposito")


class TestObjetivosInstanciables(unittest.TestCase):
    """Cada objetivo se puede construir y conserva sus argumentos."""

    def test_persona_tiene_contenido_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su persona y su contenido."""
        persona = Persona("persona1", DEPOSITO, COMIDA)
        objetivo = PersonaTieneContenido(persona, COMIDA)

        self.assertIs(objetivo.persona, persona)
        self.assertEqual(objetivo.contenido, COMIDA)

    def test_dron_en_localizacion_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su dron y su localización."""
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        meta = Localizacion("meta")
        objetivo = DronEnLocalizacion(dron, meta)

        self.assertIs(objetivo.dron, dron)
        self.assertEqual(objetivo.localizacion, meta)

    def test_transportador_en_localizacion_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su transportador y su localización."""
        transportador = Transportador("transportador1", DEPOSITO, 4)
        meta = Localizacion("meta")
        objetivo = TransportadorEnLocalizacion(transportador, meta)

        self.assertIs(objetivo.transportador, transportador)
        self.assertEqual(objetivo.localizacion, meta)

    def test_objetos_de_cada_objetivo_indexados_por_su_rol(self) -> None:
        """Comprueba que ``objetos`` da los argumentos de cada objetivo por su rol."""
        persona = Persona("persona1", DEPOSITO, COMIDA)
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        transportador = Transportador("transportador1", DEPOSITO, 4)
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
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        localizacion_final = Localizacion("localizacion_final")
        objetivo = DronEnLocalizacion(dron, localizacion_final)

        objetivo.objetos["localizacion"] = DEPOSITO

        self.assertEqual(objetivo.objetos["localizacion"], localizacion_final)


class TestExcepcionesObjetivos(unittest.TestCase):
    """Cada objetivo rechaza argumentos incorrectos al construirse.

    Después, los objetos a los que se refiere no se pueden cambiar.
    """

    def setUp(self) -> None:
        """Crea un objeto de cada tipo al que se puede referir un objetivo."""
        self.dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

    def test_persona_tiene_contenido_incorrecto(self) -> None:
        """Comprueba que el objetivo rechaza argumentos incorrectos.

        Una persona o un contenido de otro tipo lanzan ``TypeError``.
        """
        for persona in ("persona1", None, self.dron):
            with self.subTest(persona=persona), self.assertRaises(TypeError):
                PersonaTieneContenido(persona, COMIDA)  # type: ignore[arg-type]

        for contenido in NO_CONTENIDOS:
            with self.subTest(contenido=contenido), self.assertRaises(TypeError):
                PersonaTieneContenido(self.persona, contenido)  # type: ignore[arg-type]

    def test_dron_en_localizacion_incorrecto(self) -> None:
        """Comprueba que el objetivo rechaza argumentos incorrectos.

        Un dron o una localización de otro tipo lanzan ``TypeError``.
        """
        for dron in ("dron1", None, self.transportador):
            with self.subTest(dron=dron), self.assertRaises(TypeError):
                DronEnLocalizacion(dron, DEPOSITO)  # type: ignore[arg-type]

        for localizacion in NO_LOCALIZACIONES:
            with self.subTest(localizacion=localizacion), self.assertRaises(TypeError):
                DronEnLocalizacion(self.dron, localizacion)  # type: ignore[arg-type]

    def test_transportador_en_localizacion_incorrecto(self) -> None:
        """Comprueba que el objetivo rechaza argumentos incorrectos.

        Un transportador o una localización de otro tipo lanzan ``TypeError``.
        """
        for transportador in ("transportador1", None, self.dron):
            with (
                self.subTest(transportador=transportador),
                self.assertRaises(TypeError),
            ):
                TransportadorEnLocalizacion(transportador, DEPOSITO)  # type: ignore[arg-type]

        for localizacion in NO_LOCALIZACIONES:
            with self.subTest(localizacion=localizacion), self.assertRaises(TypeError):
                TransportadorEnLocalizacion(self.transportador, localizacion)  # type: ignore[arg-type]

    def test_atributos_de_los_objetivos_son_de_solo_lectura(self) -> None:
        """Comprueba que los objetos de un objetivo no se cambian tras construirlo.

        ``Mundo`` comprueba al construirse que cada objetivo se puede lograr, así
        que cambiarlos después se saltaría esa comprobación.
        """
        atributos = {
            PersonaTieneContenido(self.persona, COMIDA): ("persona", "contenido"),
            DronEnLocalizacion(self.dron, DEPOSITO): ("dron", "localizacion"),
            TransportadorEnLocalizacion(self.transportador, DEPOSITO): (
                "transportador",
                "localizacion",
            ),
        }
        for objetivo, nombres in atributos.items():
            for atributo in nombres:
                with (
                    self.subTest(objetivo=objetivo, atributo=atributo),
                    self.assertRaises(AttributeError),
                ):
                    setattr(objetivo, atributo, None)


class TestCumplimientoDeLosObjetivos(unittest.TestCase):
    """Cada objetivo se cumple según el estado de los objetos a los que se refiere."""

    def test_persona_tiene_contenido_se_cumple_al_recibir_una_caja_con_el(self) -> None:
        """Comprueba ``_se_cumple()`` antes y después de entregar una caja.

        La persona necesita comida y medicina y recibe una caja de medicina: solo
        se cumple el objetivo de la medicina. Poseer una caja con otro contenido no
        cumple el de la comida.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, MEDICINA)
        persona = Persona("persona1", DEPOSITO, [COMIDA, MEDICINA])
        tiene_comida = PersonaTieneContenido(persona, COMIDA)
        tiene_medicina = PersonaTieneContenido(persona, MEDICINA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, 0, 1),
                EntregarCaja(dron, brazo, caja, persona, 1, 1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA, MEDICINA],
        )

        self.assertFalse(tiene_comida._se_cumple())
        self.assertFalse(tiene_medicina._se_cumple())

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertFalse(tiene_comida._se_cumple())
        self.assertTrue(tiene_medicina._se_cumple())

    def test_un_objetivo_de_localizacion_se_cumple_si_el_objeto_esta_alli(self) -> None:
        """Comprueba ``_se_cumple()`` con el objeto en la localización y en otra.

        No hace falta ejecutar un plan: un dron o un transportador recién
        construido ya está en una localización.
        """
        meta = Localizacion("meta")
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        transportador = Transportador("transportador1", DEPOSITO, 4)
        casos: list[tuple[Objetivo, bool]] = [
            (DronEnLocalizacion(dron, DEPOSITO), True),
            (DronEnLocalizacion(dron, meta), False),
            (TransportadorEnLocalizacion(transportador, DEPOSITO), True),
            (TransportadorEnLocalizacion(transportador, meta), False),
        ]
        for objetivo, esperado in casos:
            with self.subTest(objetivo=objetivo):
                self.assertIs(objetivo._se_cumple(), esperado)


class TestExplicacionDeUnaEntregaQueFalta(unittest.TestCase):
    """La explicación de un ``PersonaTieneContenido`` que no se cumple."""

    def test_la_explicacion_da_las_cajas_que_la_persona_si_recibio(self) -> None:
        """Comprueba que la explicación nombra cada caja recibida y su contenido.

        La persona necesita comida, agua y medicina, y solo recibe el agua y la
        medicina. El plan se ejecuta sin errores, pero el objetivo de la comida no
        se cumple, y la explicación tiene que decir qué cajas recibió, para que
        quien corrige el plan vea que falta la entrega de la comida.
        """
        agua, medicina = Contenido("agua"), Contenido("medicina")
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        izquierdo, derecho = Brazo("izquierdo"), Brazo("derecho")
        dron = Dron("dron1", deposito, [izquierdo, derecho])
        caja_agua = Caja("caja_agua", deposito, agua)
        caja_medicina = Caja("caja_medicina", deposito, medicina)
        persona = Persona("persona1", localizacion1, [COMIDA, agua, medicina])
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, izquierdo, caja_agua, 0, 1),
                CogerCaja(dron, derecho, caja_medicina, 0, 1),
                Mover(dron, deposito, localizacion1, 1, 1),
                EntregarCaja(dron, izquierdo, caja_agua, persona, 2, 1),
                EntregarCaja(dron, derecho, caja_medicina, persona, 3, 1),
            ],
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=[caja_agua, caja_medicina],
            personas=[persona],
            contenidos=[COMIDA, agua, medicina],
            objetivos=[PersonaTieneContenido(persona, COMIDA)],
        )

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, informe.NO_RESUELVE)
        self.assertEqual(
            informe.estados_objetivos[0].explicacion_fallo,
            "la persona persona1 posee las cajas caja_agua ('agua'), "
            "caja_medicina ('medicina'), pero ninguna tiene el contenido 'comida'",
        )


class TestReprObjetivos(unittest.TestCase):
    """``repr()`` y ``str()`` de cada tipo de objetivo."""

    def setUp(self) -> None:
        """Crea los objetos a los que se refieren los objetivos."""
        self.dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 2)

    def test_persona_tiene_contenido(self) -> None:
        """Comprueba que el objetivo muestra su persona y su contenido.

        ``repr()`` muestra la llamada que lo construye, y ``str()``, su descripción.
        """
        objetivo = PersonaTieneContenido(self.persona, COMIDA)
        self.assertEqual(
            repr(objetivo),
            "PersonaTieneContenido(Persona('persona1'), Contenido('comida'))",
        )
        self.assertEqual(
            str(objetivo),
            "la persona persona1 posee una caja con el contenido 'comida'",
        )

    def test_dron_en_localizacion(self) -> None:
        """Comprueba que el objetivo muestra su dron y su localización."""
        objetivo = DronEnLocalizacion(self.dron, DEPOSITO)
        self.assertEqual(
            repr(objetivo),
            "DronEnLocalizacion(Dron('dron1'), Localizacion('deposito'))",
        )
        self.assertEqual(
            str(objetivo), "el dron dron1 está en la localización deposito"
        )

    def test_transportador_en_localizacion(self) -> None:
        """Comprueba que el objetivo muestra su transportador y su localización."""
        objetivo = TransportadorEnLocalizacion(self.transportador, DEPOSITO)
        self.assertEqual(
            repr(objetivo),
            "TransportadorEnLocalizacion(Transportador('transportador1'), "
            "Localizacion('deposito'))",
        )
        self.assertEqual(
            str(objetivo),
            "el transportador transportador1 está en la localización deposito",
        )

    def test_una_lista_de_objetivos_muestra_cada_objetivo(self) -> None:
        """Comprueba que una lista de objetivos no muestra direcciones de memoria."""
        objetivos = [
            PersonaTieneContenido(self.persona, COMIDA),
            DronEnLocalizacion(self.dron, DEPOSITO),
        ]
        self.assertEqual(
            str(objetivos),
            "[PersonaTieneContenido(Persona('persona1'), Contenido('comida')), "
            "DronEnLocalizacion(Dron('dron1'), Localizacion('deposito'))]",
        )
        self.assertEqual(
            str(objetivos[0]),
            "la persona persona1 posee una caja con el contenido 'comida'",
        )
