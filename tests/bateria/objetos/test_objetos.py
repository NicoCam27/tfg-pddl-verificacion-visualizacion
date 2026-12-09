"""Pruebas de los objetos del dominio.

Cada objeto se construye con argumentos válidos, los conserva y empieza en su
estado inicial. Con argumentos incorrectos lanza ``TypeError`` (un valor de tipo
incorrecto) o ``ValueError`` (un valor del tipo correcto que no está permitido).

Una localización y un contenido se comparan por su nombre, y los demás objetos,
por identidad. El estado de un objeto no se cambia desde fuera: sus atributos no
se pueden escribir (``AttributeError``) y sus listas son copias.

Las últimas pruebas comprueban ``str()`` y ``repr()``. Los objetos relacionados
se imprimen entre sí por su nombre, nunca enteros: si una caja imprimiera entero
a su propietario y el propietario imprimiera la caja de vuelta, ``str()`` no
terminaría nunca.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from bateria.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO, MEDICINA
from bateria.apoyo.valores_incorrectos import (
    NO_CADENAS,
    NO_CONTENIDOS,
    NO_LOCALIZACIONES,
)
from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    PonerCajaEnTransportador,
)
from simulador_pddl.mundo import Mundo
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
    from collections.abc import Callable

    from simulador_pddl.acciones import Accion


class TestObjetosInstanciables(unittest.TestCase):
    """Cada objeto del dominio se puede construir y conserva sus argumentos."""

    def test_localizacion_instanciable(self) -> None:
        """Comprueba que una localización conserva su nombre."""
        self.assertEqual(DEPOSITO.nombre, "deposito")

    def test_contenido_instanciable(self) -> None:
        """Comprueba que un contenido conserva su nombre."""
        self.assertEqual(COMIDA.nombre, "comida")

    def test_caja_instanciable(self) -> None:
        """Comprueba que una caja nueva conserva sus argumentos y está disponible."""
        caja = Caja("caja1", DEPOSITO, COMIDA)

        self.assertEqual(caja.nombre, "caja1")
        self.assertEqual(caja.localizacion, DEPOSITO)
        self.assertEqual(caja.contenido, COMIDA)
        self.assertEqual(caja.estado, Caja.DISPONIBLE)
        self.assertIsNone(caja.propietario_actual)

    def test_brazo_instanciable(self) -> None:
        """Comprueba que un brazo nuevo conserva su nombre y no sujeta nada."""
        brazo = Brazo("brazo")

        self.assertEqual(brazo.nombre, "brazo")
        self.assertIsNone(brazo.caja)
        self.assertIsNone(brazo.transportador)

    def test_dron_instanciable_con_cada_forma_de_brazos(self) -> None:
        """Comprueba que un dron puede tener varios brazos o ninguno.

        Los brazos se dan en una lista o en una tupla. Sea cual sea la forma, el
        dron guarda sus brazos como una lista.
        """
        izquierda = Brazo("izquierda")
        derecha = Brazo("derecha")
        formas_brazos: list[tuple[list[Brazo] | tuple[Brazo, ...], list[Brazo]]] = [
            ([izquierda, derecha], [izquierda, derecha]),
            ([], []),
            ((izquierda, derecha), [izquierda, derecha]),
        ]

        for brazos, esperado in formas_brazos:
            with self.subTest(brazos=brazos):
                dron = Dron("dron1", DEPOSITO, brazos)

                self.assertEqual(dron.nombre, "dron1")
                self.assertEqual(dron.localizacion, DEPOSITO)
                self.assertEqual(dron.brazos, esperado)

    def test_persona_instanciable_con_cada_forma_de_necesidades(self) -> None:
        """Comprueba que una persona puede no necesitar nada, un contenido o varios.

        Varios contenidos se dan en una lista o en una tupla. Sea cual sea la forma,
        la persona guarda sus necesidades como una lista.
        """
        formas_necesidades: list[
            tuple[
                Contenido | list[Contenido] | tuple[Contenido, ...] | None,
                list[Contenido],
            ]
        ] = [
            (None, []),
            (COMIDA, [COMIDA]),
            ([COMIDA, MEDICINA], [COMIDA, MEDICINA]),
            ((COMIDA, MEDICINA), [COMIDA, MEDICINA]),
        ]

        for necesidades, esperado in formas_necesidades:
            with self.subTest(necesidades=necesidades):
                persona = Persona("persona1", DEPOSITO, necesidades)

                self.assertEqual(persona.nombre, "persona1")
                self.assertEqual(persona.localizacion, DEPOSITO)
                self.assertEqual(persona.necesidades, esperado)
                self.assertEqual(persona.cajas_poseidas, [])

    def test_persona_no_necesita_nada_por_defecto(self) -> None:
        """Comprueba que, sin ``necesidades``, la persona no necesita nada."""
        persona = Persona("persona1", DEPOSITO)

        self.assertEqual(persona.necesidades, [])

    def test_transportador_instanciable(self) -> None:
        """Comprueba que un transportador nuevo conserva sus argumentos y está libre."""
        transportador = Transportador("transportador1", DEPOSITO, 4)

        self.assertEqual(transportador.nombre, "transportador1")
        self.assertEqual(transportador.localizacion, DEPOSITO)
        self.assertEqual(transportador.capacidad, 4)
        self.assertEqual(transportador.cajas_dentro, [])
        self.assertIsNone(transportador.propietario_actual)
        self.assertIsNone(transportador.brazo_actual)


class TestExcepcionesObjetos(unittest.TestCase):
    """Cada objeto del dominio rechaza argumentos incorrectos al construirse."""

    def setUp(self) -> None:
        """Crea un brazo, que necesitan los drones."""
        self.brazo = Brazo("brazo")

    def test_localizacion_incorrecta(self) -> None:
        """Comprueba que una localización rechaza un nombre que no es una cadena."""
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Localizacion(nombre)  # type: ignore[arg-type]

    def test_contenido_incorrecto(self) -> None:
        """Comprueba que un contenido rechaza un nombre que no es una cadena."""
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Contenido(nombre)  # type: ignore[arg-type]

    def test_caja_incorrecta(self) -> None:
        """Comprueba que una caja rechaza argumentos incorrectos.

        Un nombre, una localización o un contenido de otro tipo lanzan ``TypeError``.
        """
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Caja(nombre, DEPOSITO, COMIDA)  # type: ignore[arg-type]

        for localizacion in NO_LOCALIZACIONES:
            with self.subTest(localizacion=localizacion), self.assertRaises(TypeError):
                Caja("caja1", localizacion, COMIDA)  # type: ignore[arg-type]

        for contenido in NO_CONTENIDOS:
            with self.subTest(contenido=contenido), self.assertRaises(TypeError):
                Caja("caja1", DEPOSITO, contenido)  # type: ignore[arg-type]

    def test_brazo_incorrecto(self) -> None:
        """Comprueba que un brazo rechaza un nombre que no es una cadena."""
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Brazo(nombre)  # type: ignore[arg-type]

    def test_dron_incorrecto(self) -> None:
        """Comprueba que un dron rechaza nombre, localización o brazos incorrectos."""
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Dron(nombre, DEPOSITO, [self.brazo])  # type: ignore[arg-type]

        for localizacion in NO_LOCALIZACIONES:
            with self.subTest(localizacion=localizacion), self.assertRaises(TypeError):
                Dron("dron1", localizacion, [self.brazo])  # type: ignore[arg-type]

        # Los brazos llegan en una lista o una tupla que solo contiene brazos.
        for brazos in (
            self.brazo,
            "brazo",
            None,
            {self.brazo},
            ["brazo"],
            (self.brazo, None),
        ):
            with self.subTest(brazos=brazos), self.assertRaises(TypeError):
                Dron("dron1", DEPOSITO, brazos)  # type: ignore[arg-type]

    def test_brazos_del_dron_tienen_que_ser_distintos(self) -> None:
        """Comprueba que repetir un brazo en un dron lanza ``ValueError``."""
        with self.assertRaises(ValueError):
            Dron("dron1", DEPOSITO, [self.brazo, self.brazo])

    def test_persona_incorrecta(self) -> None:
        """Comprueba que una persona rechaza argumentos incorrectos."""
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Persona(nombre, DEPOSITO, COMIDA)  # type: ignore[arg-type]

        for localizacion in NO_LOCALIZACIONES:
            with self.subTest(localizacion=localizacion), self.assertRaises(TypeError):
                Persona("persona1", localizacion, COMIDA)  # type: ignore[arg-type]

        # Las necesidades son un contenido, o una lista o una tupla de contenidos, y
        # una cadena no es un contenido.
        for necesidades in (
            "comida",
            ["comida"],
            5,
            True,
            {COMIDA},
            [COMIDA, 5],
            (COMIDA, 5),
            [None],
        ):
            with self.subTest(necesidades=necesidades), self.assertRaises(TypeError):
                Persona("persona1", DEPOSITO, necesidades)  # type: ignore[arg-type]

    def test_necesidades_de_una_persona_tienen_que_ser_distintas(self) -> None:
        """Comprueba que un contenido repetido en las necesidades lanza ``ValueError``.

        Dos contenidos con el mismo nombre son el mismo contenido, aunque sean
        objetos distintos.
        """
        for necesidades in (
            [COMIDA, COMIDA],
            [COMIDA, Contenido("comida")],
            (COMIDA, MEDICINA, COMIDA),
        ):
            with self.subTest(necesidades=necesidades):
                with self.assertRaises(ValueError) as contexto:
                    Persona("persona1", DEPOSITO, necesidades)
                self.assertEqual(
                    str(contexto.exception),
                    "'necesidades' no puede repetir contenidos, "
                    "el contenido 'comida' aparece más de una vez",
                )

    def test_transportador_incorrecto(self) -> None:
        """Comprueba que un transportador rechaza argumentos incorrectos."""
        for nombre in NO_CADENAS:
            with self.subTest(nombre=nombre), self.assertRaises(TypeError):
                Transportador(nombre, DEPOSITO, 4)  # type: ignore[arg-type]

        for localizacion in NO_LOCALIZACIONES:
            with self.subTest(localizacion=localizacion), self.assertRaises(TypeError):
                Transportador("transportador1", localizacion, 4)  # type: ignore[arg-type]

        for capacidad in ("4", 4.0, None, True, [4]):
            with self.subTest(capacidad=capacidad), self.assertRaises(TypeError):
                Transportador("transportador1", DEPOSITO, capacidad)  # type: ignore[arg-type]

    def test_capacidad_del_transportador_tiene_que_ser_mayor_que_cero(self) -> None:
        """Comprueba que una capacidad de 0 o menos lanza ``ValueError``."""
        for capacidad in (0, -1):
            with self.subTest(capacidad=capacidad), self.assertRaises(ValueError):
                Transportador("transportador1", DEPOSITO, capacidad)


class TestIgualdadDeLosObjetos(unittest.TestCase):
    """Cuándo dos objetos del dominio son el mismo."""

    def test_localizacion_y_contenido_se_comparan_por_nombre(self) -> None:
        """Comprueba que una localización y un contenido se comparan por su nombre.

        Dos localizaciones con el mismo nombre son iguales y tienen el mismo hash, y
        lo mismo dos contenidos. Ninguno es igual a la cadena de su nombre.
        """
        for cls in (Localizacion, Contenido):
            with self.subTest(cls=cls.__name__):
                objeto = cls("deposito")

                self.assertEqual(cls("deposito"), objeto)
                self.assertEqual(len({cls("deposito"), objeto}), 1)
                self.assertNotEqual(cls("almacen"), objeto)
                self.assertNotEqual(objeto, "deposito")

    def test_localizacion_y_contenido_con_el_mismo_nombre_son_distintos(self) -> None:
        """Comprueba que la igualdad por nombre solo vale entre objetos del mismo tipo.

        Una localización y un contenido que se llaman igual no son el mismo objeto,
        aunque los dos se comparen por su nombre.
        """
        localizacion = Localizacion("comida")

        self.assertNotEqual(localizacion, COMIDA)
        self.assertNotEqual(COMIDA, localizacion)
        self.assertEqual(len({localizacion, COMIDA}), 2)

    def test_los_demas_objetos_se_comparan_por_identidad(self) -> None:
        """Comprueba que dos objetos construidos igual son objetos distintos.

        Una caja, un brazo, un dron, una persona y un transportador tienen un estado
        propio, que cambia al ejecutar un plan, así que su nombre no los identifica.
        """
        constructores: list[Callable[[], object]] = [
            lambda: Caja("caja1", DEPOSITO, COMIDA),
            lambda: Brazo("brazo"),
            lambda: Dron("dron1", DEPOSITO, []),
            lambda: Persona("persona1", DEPOSITO, COMIDA),
            lambda: Transportador("transportador1", DEPOSITO, 4),
        ]

        for construir in constructores:
            primero, segundo = construir(), construir()
            with self.subTest(cls=type(primero).__name__):
                self.assertNotEqual(primero, segundo)
                self.assertEqual(len({primero, segundo}), 2)


class TestObjetosDeSoloLectura(unittest.TestCase):
    """El estado de un objeto del dominio no se cambia desde fuera.

    Ni escribiendo un atributo, ni cambiando la lista que se le dio al construirlo,
    ni cambiando una lista que devuelve.
    """

    def test_atributos_de_los_objetos_son_de_solo_lectura(self) -> None:
        """Comprueba que ningún atributo de un objeto se escribe desde fuera.

        El estado de un objeto solo lo cambia la biblioteca al ejecutar un plan, así
        que escribirlo a mano se saltaría las reglas del dominio. Una localización
        y un contenido, además, se comparan por nombre, y su hash depende de él.
        """
        atributos = {
            Localizacion("deposito"): ("nombre",),
            Contenido("comida"): ("nombre",),
            Caja("caja1", DEPOSITO, COMIDA): (
                "nombre",
                "localizacion",
                "contenido",
                "estado",
                "propietario_actual",
            ),
            Brazo("brazo"): ("nombre", "caja", "transportador"),
            Dron("dron1", DEPOSITO, [Brazo("otro-brazo")]): (
                "nombre",
                "localizacion",
                "brazos",
            ),
            Persona("persona1", DEPOSITO, COMIDA): (
                "nombre",
                "localizacion",
                "necesidades",
                "cajas_poseidas",
            ),
            Transportador("transportador1", DEPOSITO, 4): (
                "nombre",
                "localizacion",
                "capacidad",
                "cajas_dentro",
                "propietario_actual",
                "brazo_actual",
            ),
        }
        for objeto, nombres in atributos.items():
            for atributo in nombres:
                with (
                    self.subTest(objeto=objeto, atributo=atributo),
                    self.assertRaises(AttributeError),
                ):
                    setattr(objeto, atributo, None)

    def test_dron_guarda_su_propia_lista_de_brazos(self) -> None:
        """Comprueba que cambiar la lista que se dio a un dron no cambia el dron."""
        izquierda = Brazo("izquierda")
        brazos = [izquierda]
        dron = Dron("dron1", DEPOSITO, brazos)

        brazos.append(Brazo("derecha"))

        self.assertEqual(dron.brazos, [izquierda])

    def test_persona_guarda_su_propia_lista_de_necesidades(self) -> None:
        """Comprueba que cambiar la lista que se dio a una persona no la cambia."""
        necesidades = [COMIDA]
        persona = Persona("persona1", DEPOSITO, necesidades)

        necesidades.append(MEDICINA)

        self.assertEqual(persona.necesidades, [COMIDA])

    def test_las_listas_que_devuelve_un_objeto_son_copias(self) -> None:
        """Comprueba que cada propiedad que devuelve una lista devuelve una copia.

        ``brazos``, ``necesidades``, ``cajas_poseidas``, ``cajas_dentro``,
        ``cajas_entrantes`` y ``cajas_salientes`` son propiedades de solo lectura
        que devuelven una copia de la lista interna del objeto, así que cambiar esa
        copia no cambia el objeto. Así, el estado de un objeto solo lo cambia la
        biblioteca al ejecutar un plan.
        """
        izquierda = Brazo("izquierda")
        dron = Dron("dron1", DEPOSITO, [izquierda])
        persona = Persona("persona1", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 4)
        caja = Caja("caja1", DEPOSITO, COMIDA)

        dron.brazos.append(Brazo("derecha"))
        persona.necesidades.append(MEDICINA)
        persona.cajas_poseidas.append(caja)
        transportador.cajas_dentro.append(caja)
        transportador.cajas_entrantes.append(caja)
        transportador.cajas_salientes.append(caja)

        self.assertEqual(dron.brazos, [izquierda])
        self.assertEqual(persona.necesidades, [COMIDA])
        self.assertEqual(persona.cajas_poseidas, [])
        self.assertEqual(transportador.cajas_dentro, [])
        self.assertEqual(transportador.cajas_entrantes, [])
        self.assertEqual(transportador.cajas_salientes, [])


class TestStrObjetos(unittest.TestCase):
    """``str()`` y ``repr()`` de los objetos, solos y cuando se sujetan o se poseen.

    El estado de un objeto solo cambia cuando la biblioteca ejecuta un plan, así
    que las pruebas de objetos relacionados ejecutan uno corto con ``Mundo`` para
    llegar a la situación cuyo texto comprueban.
    """

    def setUp(self) -> None:
        """Crea un objeto de cada tipo."""
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 2)

    def ejecutar_plan(self, acciones: list[Accion]) -> None:
        """Ejecuta las acciones como un plan y comprueba que es ejecutable."""
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja],
            personas=[self.persona],
            contenidos=[COMIDA],
            transportadores=[self.transportador],
            objetivos=[],
        )
        informe = mundo.verificar()
        self.assertTrue(informe.ejecutable, informe.error)

    def test_str_y_repr_de_cada_objeto_recien_construido(self) -> None:
        """Comprueba el texto completo de ``str()`` y ``repr()`` de cada objeto.

        ``str()`` es solo el nombre en una localización y en un contenido, y en los
        demás objetos, el nombre de la clase con todos los atributos. ``repr()`` es
        el nombre de la clase con el nombre del objeto.
        """
        esperados: list[tuple[object, str, str]] = [
            (DEPOSITO, "deposito", "Localizacion('deposito')"),
            (COMIDA, "comida", "Contenido('comida')"),
            (
                self.caja,
                (
                    "Caja(nombre=caja1, localizacion=deposito, contenido=comida, "
                    "estado=disponible, propietario_actual=None)"
                ),
                "Caja('caja1')",
            ),
            (
                self.brazo,
                "Brazo(nombre=brazo, caja=None, transportador=None)",
                "Brazo('brazo')",
            ),
            (
                self.dron,
                (
                    "Dron(nombre=dron1, localizacion=deposito, brazos=\n"
                    "  - Brazo(nombre=brazo, caja=None, transportador=None)\n"
                    ")"
                ),
                "Dron('dron1')",
            ),
            (
                self.persona,
                (
                    "Persona(nombre=persona1, localizacion=deposito, "
                    "necesidades=['comida'], cajas_poseidas=[])"
                ),
                "Persona('persona1')",
            ),
            (
                self.transportador,
                (
                    "Transportador(nombre=transportador1, localizacion=deposito, "
                    "capacidad=2, cajas_dentro=[], propietario_actual=None, "
                    "brazo_actual=None)"
                ),
                "Transportador('transportador1')",
            ),
        ]
        for objeto, texto, representacion in esperados:
            with self.subTest(objeto=representacion):
                self.assertEqual(str(objeto), texto)
                self.assertEqual(repr(objeto), representacion)

    def test_caja_entregada_y_su_persona(self) -> None:
        """Comprueba ``str()`` de una caja entregada y de la persona que la tiene."""
        self.ejecutar_plan(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                EntregarCaja(self.dron, self.brazo, self.caja, self.persona, 1, 1),
            ]
        )

        self.assertIn("propietario_actual=persona1", str(self.caja))
        self.assertIn("cajas_poseidas=['caja1']", str(self.persona))

    def test_caja_transportada_su_brazo_y_su_dron(self) -> None:
        """Comprueba ``str()`` de una caja transportada, de su brazo y de su dron."""
        self.ejecutar_plan([CogerCaja(self.dron, self.brazo, self.caja, 0, 1)])

        self.assertIn("propietario_actual=dron1", str(self.caja))
        self.assertIn("caja=caja1", str(self.brazo))
        self.assertIn("caja=caja1", str(self.dron))

    def test_caja_en_un_transportador_que_nadie_sujeta(self) -> None:
        """Comprueba ``str()`` de una caja dentro de un transportador sin sujetar."""
        self.ejecutar_plan(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                PonerCajaEnTransportador(
                    self.dron, self.brazo, self.caja, self.transportador, 1, 1
                ),
            ]
        )

        self.assertIn("cajas_dentro=['caja1']", str(self.transportador))
        self.assertIn(
            "propietario_actual=None, brazo_actual=None", str(self.transportador)
        )
        self.assertIn("propietario_actual=transportador1", str(self.caja))
        self.assertIn("caja=None, transportador=None", str(self.brazo))

    def test_transportador_sujeto_su_brazo_y_su_dron(self) -> None:
        """Comprueba ``str()`` de un transportador sujeto, su brazo, dron y caja."""
        self.ejecutar_plan(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                PonerCajaEnTransportador(
                    self.dron, self.brazo, self.caja, self.transportador, 1, 1
                ),
                CogerTransportador(self.dron, self.brazo, self.transportador, 2, 1),
            ]
        )

        self.assertIn("cajas_dentro=['caja1']", str(self.transportador))
        self.assertIn("propietario_actual=dron1", str(self.transportador))
        self.assertIn("brazo_actual=brazo", str(self.transportador))
        self.assertIn("transportador=transportador1", str(self.brazo))
        self.assertIn("propietario_actual=transportador1", str(self.caja))
        self.assertIn("transportador=transportador1", str(self.dron))
