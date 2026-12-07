"""Pruebas de ``Mundo``, la clase con la que el usuario ejecuta un plan.

``Mundo`` recibe el plan y el problema, se los entrega a la simulación y ofrece
los métodos para ejecutarlo. Aquí se prueba lo que hace el propio ``Mundo``: cómo
se construye, que deja leer sus listas sin dejar cambiarlas, su ``repr()`` y los
argumentos que comprueba antes de ejecutar. Lo que rechaza la simulación al
construirse y cómo se ejecuta un plan está en las pruebas de ``simulacion/``.
"""

from __future__ import annotations

import math
import unittest
from typing import Any

from regression.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO
from regression.apoyo.valores_incorrectos import NO_CADENAS, NO_NUMEROS
from simulador_pddl import Mundo
from simulador_pddl.acciones import CogerCaja
from simulador_pddl.objetivos import DronEnLocalizacion
from simulador_pddl.objetos import Brazo, Caja, Dron, Persona, Transportador


class EscenarioDeMundo(unittest.TestCase):
    """Base de las pruebas del módulo: un mundo con un objeto de cada tipo.

    No tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea las ocho listas que recibe ``Mundo``, con un elemento, y el mundo."""
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        self.listas: dict[str, list[Any]] = {
            "acciones": [CogerCaja(dron, brazo, caja, inicio_sim=0)],
            "localizaciones": [DEPOSITO],
            "drones": [dron],
            "cajas": [caja],
            "personas": [Persona("persona1", DEPOSITO, COMIDA)],
            "contenidos": [COMIDA],
            "transportadores": [Transportador("transportador1", DEPOSITO, 4)],
            "objetivos": [DronEnLocalizacion(dron, DEPOSITO)],
        }
        self.mundo = Mundo(**self.listas)


class TestMundoInstanciable(EscenarioDeMundo):
    """Un ``Mundo`` se construye con sus listas y las conserva."""

    def test_mundo_conserva_sus_listas(self) -> None:
        """Comprueba que cada propiedad da la lista que se pasó con su nombre."""
        for nombre, lista in self.listas.items():
            with self.subTest(nombre=nombre):
                self.assertEqual(getattr(self.mundo, nombre), lista)

    def test_sin_transportadores_ni_objetivos_da_listas_vacias(self) -> None:
        """Comprueba que las dos listas opcionales se pueden omitir o dar ``None``.

        En los dos casos, la propiedad devuelve una lista vacía.
        """
        obligatorias = {
            nombre: lista
            for nombre, lista in self.listas.items()
            if nombre not in ("transportadores", "objetivos")
        }
        mundos = {
            "omitidas": Mundo(**obligatorias),
            "None": Mundo(**obligatorias, transportadores=None, objetivos=None),
        }

        for caso, mundo in mundos.items():
            with self.subTest(caso):
                self.assertEqual(mundo.transportadores, [])
                self.assertEqual(mundo.objetivos, [])


class TestExcepcionesMundo(EscenarioDeMundo):
    """``Mundo`` exige sus argumentos por nombre, y los seis que son obligatorios."""

    def test_los_argumentos_se_dan_por_nombre(self) -> None:
        """Comprueba que ``Mundo`` no acepta argumentos posicionales."""
        acciones = self.listas.pop("acciones")

        with self.assertRaises(TypeError):
            # Se pasa acciones en posición deliberadamente.
            Mundo(acciones, **self.listas)  # type: ignore[misc]

    def test_cada_lista_obligatoria_lo_es(self) -> None:
        """Comprueba que omitir una lista obligatoria lanza ``TypeError``."""
        obligatorias = (
            "acciones",
            "localizaciones",
            "drones",
            "cajas",
            "personas",
            "contenidos",
        )
        for ausente in obligatorias:
            listas = {**self.listas}
            del listas[ausente]
            with self.subTest(ausente=ausente), self.assertRaises(TypeError):
                Mundo(**listas)


class TestMundoDeSoloLectura(EscenarioDeMundo):
    """El usuario lee las listas del mundo, pero no las puede cambiar."""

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


class TestReprMundo(EscenarioDeMundo):
    """``repr()`` de un mundo."""

    def test_repr_dice_cuantas_acciones_y_objetivos_tiene(self) -> None:
        """Comprueba que el mundo muestra cuántas acciones y objetivos tiene."""
        self.assertEqual(repr(self.mundo), "Mundo(acciones=1, objetivos=1)")


class TestExcepcionesAvanzarHasta(EscenarioDeMundo):
    """``avanzar_hasta()`` rechaza un instante al que no se puede avanzar."""

    def comprobar_error(
        self, tipo: type[Exception], instante: object, mensaje: str
    ) -> None:
        """Comprueba que avanzar hasta ``instante`` lanza ``tipo`` con ``mensaje``."""
        with self.assertRaises(tipo) as contexto:
            self.mundo.avanzar_hasta(instante)  # type: ignore[arg-type]
        self.assertEqual(str(contexto.exception), mensaje)

    def test_un_instante_que_no_es_un_numero(self) -> None:
        """Comprueba que el instante tiene que ser un número: lanza ``TypeError``."""
        for instante in NO_NUMEROS:
            with self.subTest(instante=instante):
                self.comprobar_error(
                    TypeError,
                    instante,
                    f"'instante' debe ser un número, se recibió {instante!r}",
                )

    def test_un_instante_negativo_o_nan(self) -> None:
        """Comprueba que el instante no puede ser negativo ni NaN.

        El infinito sí es válido: significa hasta el final del plan.
        """
        for instante in (-1, -0.5, math.nan):
            with self.subTest(instante=instante):
                self.comprobar_error(
                    ValueError,
                    instante,
                    f"'instante' debe ser mayor o igual que 0, se recibió {instante!r}",
                )

    def test_un_instante_anterior_al_actual(self) -> None:
        """Comprueba que no se puede volver atrás, y que el error dice cómo hacerlo."""
        self.mundo.avanzar_hasta(0.5)

        self.comprobar_error(
            ValueError,
            0.25,
            "el instante 0.25 es anterior al tiempo actual de la simulación, 0.5: "
            "para volver atrás, hay que llamar antes a reiniciar()",
        )


class TestExcepcionesSimulacionVisual(EscenarioDeMundo):
    """``simulacion_visual()`` comprueba sus argumentos antes de abrir la ventana.

    Por eso estas pruebas no necesitan pygame: el error se lanza antes de
    importarlo.
    """

    def comprobar_error(
        self, tipo: type[Exception], mensaje: str, **argumentos: object
    ) -> None:
        """Comprueba que ``simulacion_visual()`` lanza ``tipo`` con ``mensaje``."""
        with self.assertRaises(tipo) as contexto:
            self.mundo.simulacion_visual(**argumentos)  # type: ignore[arg-type]
        self.assertEqual(str(contexto.exception), mensaje)

    def test_el_tamano_de_la_ventana_es_un_entero_o_none(self) -> None:
        """Comprueba que ``ancho`` y ``alto`` solo aceptan un entero o ``None``.

        ``True`` y ``False`` también se rechazan, aunque ``bool`` sea una subclase
        de ``int``.
        """
        for argumento in ("ancho", "alto"):
            for tamano in ("800", 800.0, True, False):
                with self.subTest(argumento=argumento, tamano=tamano):
                    self.comprobar_error(
                        TypeError,
                        f"'{argumento}' debe ser un entero o None, "
                        f"se recibió {tamano!r}",
                        **{argumento: tamano},
                    )

    def test_el_titulo_es_una_cadena(self) -> None:
        """Comprueba que un ``titulo`` que no es una cadena lanza ``TypeError``."""
        for titulo in NO_CADENAS:
            with self.subTest(titulo=titulo):
                self.comprobar_error(
                    TypeError,
                    f"'titulo' debe ser una cadena, se recibió {titulo!r}",
                    titulo=titulo,
                )

    def test_fps_es_un_entero(self) -> None:
        """Comprueba que un ``fps`` que no es un entero lanza ``TypeError``."""
        for fps in ("60", 30.0, None, True):
            with self.subTest(fps=fps):
                self.comprobar_error(
                    TypeError, f"'fps' debe ser un entero, se recibió {fps!r}", fps=fps
                )

    def test_fps_es_mayor_que_cero(self) -> None:
        """Comprueba que un ``fps`` de 0 o menos lanza ``ValueError``."""
        for fps in (0, -5):
            with self.subTest(fps=fps):
                self.comprobar_error(
                    ValueError,
                    f"'fps' debe ser mayor que 0, se recibió {fps!r}",
                    fps=fps,
                )
