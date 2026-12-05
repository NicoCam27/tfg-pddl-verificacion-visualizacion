"""Pruebas de los objetivos.

Cada objetivo se construye con argumentos válidos y los conserva. Con argumentos
de tipo incorrecto lanza ``TypeError``, y los objetos a los que se refiere no se
pueden cambiar después (``AttributeError``). Un objetivo de entrega se cumple
cuando la persona posee una caja con su contenido, y uno de localización, cuando
su objeto está en ella; si no se cumple, el objetivo explica por qué. Las últimas
pruebas comprueban los textos: ``repr()`` tiene la forma de la llamada que
construye el objetivo, con cada objeto por su nombre, y ``str()`` es su
descripción.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import (
    AGUA,
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    MEDICINA,
    META,
)
from regression.apoyo.valores_incorrectos import NO_CONTENIDOS, NO_LOCALIZACIONES
from simulador_pddl.acciones import (
    CogerCaja,
    EntregarCaja,
    Mover,
    MoverTransportador,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetivos import (
    DronEnLocalizacion,
    PersonaTieneContenido,
    TransportadorEnLocalizacion,
)
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Dron,
    Persona,
    Transportador,
)

if TYPE_CHECKING:
    from simulador_pddl.objetivos import Objetivo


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
        objetivo = DronEnLocalizacion(dron, META)

        self.assertIs(objetivo.dron, dron)
        self.assertEqual(objetivo.localizacion, META)

    def test_transportador_en_localizacion_instanciable(self) -> None:
        """Comprueba que el objetivo conserva su transportador y su localización."""
        transportador = Transportador("transportador1", DEPOSITO, 4)
        objetivo = TransportadorEnLocalizacion(transportador, META)

        self.assertIs(objetivo.transportador, transportador)
        self.assertEqual(objetivo.localizacion, META)

    def test_objetos_de_cada_objetivo_indexados_por_su_rol(self) -> None:
        """Comprueba que ``objetos`` da los argumentos de cada objetivo por su rol."""
        persona = Persona("persona1", DEPOSITO, COMIDA)
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        transportador = Transportador("transportador1", DEPOSITO, 4)
        esperados = {
            PersonaTieneContenido(persona, COMIDA): {
                "persona": persona,
                "contenido": COMIDA,
            },
            DronEnLocalizacion(dron, META): {
                "dron": dron,
                "localizacion": META,
            },
            TransportadorEnLocalizacion(transportador, META): {
                "transportador": transportador,
                "localizacion": META,
            },
        }
        for objetivo, objetos in esperados.items():
            with self.subTest(objetivo=objetivo):
                self.assertEqual(objetivo.objetos, objetos)


class TestExcepcionesObjetivos(unittest.TestCase):
    """Cada objetivo rechaza argumentos incorrectos al construirse."""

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


class TestObjetivosDeSoloLectura(unittest.TestCase):
    """Un objetivo no se cambia desde fuera después de construirlo."""

    def setUp(self) -> None:
        """Crea un objeto de cada tipo al que se puede referir un objetivo."""
        self.dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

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

    def test_cambiar_los_objetos_devueltos_no_cambia_el_objetivo(self) -> None:
        """Comprueba que ``objetos`` devuelve un diccionario nuevo en cada llamada."""
        objetivos: list[Objetivo] = [
            PersonaTieneContenido(self.persona, COMIDA),
            DronEnLocalizacion(self.dron, DEPOSITO),
            TransportadorEnLocalizacion(self.transportador, DEPOSITO),
        ]
        for objetivo in objetivos:
            with self.subTest(objetivo=objetivo):
                esperados = objetivo.objetos

                objetivo.objetos.clear()

                self.assertEqual(objetivo.objetos, esperados)


class TestCumplimientoDeLosObjetivos(unittest.TestCase):
    """Cada objetivo se cumple según el estado de los objetos a los que se refiere."""

    def test_persona_tiene_contenido_se_cumple_al_recibir_ese_contenido(self) -> None:
        """Comprueba que el objetivo se cumple cuando la persona recibe la caja.

        Antes del plan la persona no posee ninguna caja, y el plan le entrega una
        con la comida que necesita.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        persona = Persona("persona1", DEPOSITO, COMIDA)
        objetivo = PersonaTieneContenido(persona, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, 0, 1),
                EntregarCaja(dron, brazo, caja, persona, 1, 1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA],
            objetivos=[objetivo],
        )

        self.assertFalse(objetivo._se_cumple())

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertTrue(objetivo._se_cumple())

    def test_dron_en_localizacion_se_cumple_al_llegar_a_ella(self) -> None:
        """Comprueba que el objetivo se cumple cuando el dron llega a la localización.

        Antes del plan el dron está en el depósito, y el plan lo lleva a la
        localización del objetivo.
        """
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        objetivo = DronEnLocalizacion(dron, META)
        mundo = Mundo(
            acciones=[Mover(dron, DEPOSITO, META, 0, 1)],
            localizaciones=[DEPOSITO, META],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            objetivos=[objetivo],
        )

        self.assertFalse(objetivo._se_cumple())

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertTrue(objetivo._se_cumple())

    def test_transportador_en_localizacion_se_cumple_al_llegar_a_ella(self) -> None:
        """Comprueba que el objetivo se cumple cuando el transportador llega.

        Antes del plan el transportador está en el depósito, y el plan lo lleva a
        la localización del objetivo.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        transportador = Transportador("transportador1", DEPOSITO, 4)
        objetivo = TransportadorEnLocalizacion(transportador, META)
        mundo = Mundo(
            acciones=[
                MoverTransportador(dron, brazo, transportador, DEPOSITO, META, 0, 1),
            ],
            localizaciones=[DEPOSITO, META],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
            objetivos=[objetivo],
        )

        self.assertFalse(objetivo._se_cumple())

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertTrue(objetivo._se_cumple())


class TestExplicacionFallo(unittest.TestCase):
    """La explicación que da un objetivo que no se cumple al final de un plan."""

    def test_la_explicacion_dice_que_la_persona_no_posee_ninguna_caja(self) -> None:
        """Comprueba la explicación cuando la persona no ha recibido ninguna caja.

        El plan no tiene acciones, así que la persona sigue sin la comida que
        necesita.
        """
        persona = Persona("persona1", DEPOSITO, COMIDA)
        objetivo = PersonaTieneContenido(persona, COMIDA)
        mundo = Mundo(
            acciones=[],
            localizaciones=[DEPOSITO],
            drones=[],
            cajas=[],
            personas=[persona],
            contenidos=[COMIDA],
            objetivos=[objetivo],
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertFalse(objetivo._se_cumple())
        self.assertEqual(
            objetivo._explicar_fallo(),
            "la persona persona1 no posee ninguna caja",
        )

    def test_la_explicacion_da_la_caja_recibida_y_lo_que_falta(self) -> None:
        """Comprueba la explicación cuando la persona solo ha recibido otra caja.

        La persona necesita comida y medicina, y solo recibe la medicina.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja_medicina", DEPOSITO, MEDICINA)
        persona = Persona("persona1", DEPOSITO, [COMIDA, MEDICINA])
        objetivo = PersonaTieneContenido(persona, COMIDA)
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
            objetivos=[objetivo],
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertFalse(objetivo._se_cumple())
        self.assertEqual(
            objetivo._explicar_fallo(),
            "la persona persona1 posee la caja caja_medicina ('medicina'), "
            "que no tiene el contenido 'comida'",
        )

    def test_la_explicacion_da_las_cajas_recibidas_y_lo_que_falta(self) -> None:
        """Comprueba que la explicación da cada caja recibida y el contenido que falta.

        La persona necesita comida, agua y medicina, y solo recibe el agua y la
        medicina. El plan se ejecuta sin errores, pero el objetivo de la comida no
        se cumple, y la explicación tiene que decir qué cajas recibió, para que
        quien corrige el plan vea que falta la entrega de la comida.
        """
        izquierdo, derecho = Brazo("izquierdo"), Brazo("derecho")
        dron = Dron("dron1", DEPOSITO, [izquierdo, derecho])
        caja_agua = Caja("caja_agua", DEPOSITO, AGUA)
        caja_medicina = Caja("caja_medicina", DEPOSITO, MEDICINA)
        persona = Persona("persona1", LOCALIZACION1, [COMIDA, AGUA, MEDICINA])
        objetivo = PersonaTieneContenido(persona, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, izquierdo, caja_agua, 0, 1),
                CogerCaja(dron, derecho, caja_medicina, 0, 1),
                Mover(dron, DEPOSITO, LOCALIZACION1, 1, 1),
                EntregarCaja(dron, izquierdo, caja_agua, persona, 2, 1),
                EntregarCaja(dron, derecho, caja_medicina, persona, 3, 1),
            ],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[caja_agua, caja_medicina],
            personas=[persona],
            contenidos=[COMIDA, AGUA, MEDICINA],
            objetivos=[objetivo],
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertFalse(objetivo._se_cumple())
        self.assertEqual(
            objetivo._explicar_fallo(),
            "la persona persona1 posee las cajas caja_agua ('agua'), "
            "caja_medicina ('medicina'), pero ninguna tiene el contenido 'comida'",
        )

    def test_la_explicacion_dice_donde_esta_el_dron(self) -> None:
        """Comprueba la explicación de un ``DronEnLocalizacion`` que no se cumple.

        El objetivo es que el dron esté en el depósito. Se cumple antes del plan,
        que lo lleva a otra localización.
        """
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        objetivo = DronEnLocalizacion(dron, DEPOSITO)
        mundo = Mundo(
            acciones=[Mover(dron, DEPOSITO, LOCALIZACION1, 0, 1)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            objetivos=[objetivo],
        )

        self.assertTrue(objetivo._se_cumple())

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertFalse(objetivo._se_cumple())
        self.assertEqual(
            objetivo._explicar_fallo(),
            "el dron dron1 está en la localización localizacion1, "
            "no en la localización deposito",
        )

    def test_la_explicacion_dice_donde_esta_el_transportador(self) -> None:
        """Comprueba la explicación de un ``TransportadorEnLocalizacion`` sin cumplir.

        El objetivo es que el transportador esté en el depósito. Se cumple antes
        del plan, que lo lleva a otra localización.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        transportador = Transportador("transportador1", DEPOSITO, 4)
        objetivo = TransportadorEnLocalizacion(transportador, DEPOSITO)
        mundo = Mundo(
            acciones=[
                MoverTransportador(
                    dron, brazo, transportador, DEPOSITO, LOCALIZACION1, 0, 1
                ),
            ],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
            objetivos=[objetivo],
        )

        self.assertTrue(objetivo._se_cumple())

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertFalse(objetivo._se_cumple())
        self.assertEqual(
            objetivo._explicar_fallo(),
            "el transportador transportador1 está en la localización localizacion1, "
            "no en la localización deposito",
        )


class TestReprObjetivos(unittest.TestCase):
    """``repr()`` y ``str()`` de cada tipo de objetivo.

    ``repr()`` es lo que muestra una lista de objetivos, y ``str()``, el informe.
    """

    def setUp(self) -> None:
        """Crea los objetos a los que se refieren los objetivos."""
        self.dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 2)

    def test_persona_tiene_contenido(self) -> None:
        """Comprueba que el objetivo muestra su persona y su contenido.

        ``repr()`` tiene la forma de la llamada que lo construye, con cada objeto por
        su nombre, y ``str()`` es su descripción.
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
