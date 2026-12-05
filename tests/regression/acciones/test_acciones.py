"""Pruebas de la construcción de las acciones.

``Accion`` es abstracta: una subclase a la que le falta ``objetos``,
``_iniciar_ejecucion()`` o ``_terminar_ejecucion()`` no se puede construir, y el
error solo aparece cuando un plan la usa. Las primeras pruebas lo comprueban para
las nueve acciones, y que cada una conserva sus argumentos.

Con argumentos incorrectos, una acción lanza ``TypeError`` (un valor de tipo
incorrecto) o ``ValueError`` (un valor del tipo correcto que no está permitido), y
lo que se comprueba al construir no se puede escribir después
(``AttributeError``).

Las últimas pruebas comprueban los textos. ``Accion.__init__()`` construye la
descripción a partir del nombre de la clase y del diccionario ``objetos`` de cada
subclase, en el orden de sus claves. Los textos esperados se escriben a mano a
propósito: si se reordenan o se renombran las claves de ``objetos``, la
descripción cambia y estas pruebas fallan. ``repr()`` muestra la acción con la
forma de la llamada que la construye: la clase, sus objetos en el orden de los
argumentos y sus tiempos.
"""

from __future__ import annotations

import unittest
from typing import Any

from regression.apoyo.valores_incorrectos import NO_NUMEROS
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
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)

# Los contenidos y las localizaciones de los problemas de este módulo. Ni un
# contenido ni una localización cambian al ejecutar un plan, así que todas las
# pruebas pueden compartirlos.
COMIDA = Contenido("comida")
DEPOSITO = Localizacion("deposito")
LOCALIZACION1 = Localizacion("localizacion1")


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


class TestExcepcionesAcciones(unittest.TestCase):
    """Cada acción rechaza argumentos incorrectos al construirse."""

    def setUp(self) -> None:
        """Crea un objeto de cada tipo y un brazo que no es de ningún dron."""
        self.brazo = Brazo("brazo")
        self.otro_brazo = Brazo("otro-brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

    def _argumentos_objeto(self) -> dict[type[Accion], dict[str, Any]]:
        """Devuelve valores válidos de los argumentos objeto de cada clase de acción."""
        dron, brazo, caja = self.dron, self.brazo, self.caja
        transportador = self.transportador
        return {
            Mover: {
                "dron": dron,
                "origen": DEPOSITO,
                "destino": LOCALIZACION1,
            },
            CogerCaja: {"dron": dron, "brazo": brazo, "caja": caja},
            EntregarCaja: {
                "dron": dron,
                "brazo": brazo,
                "caja": caja,
                "persona": self.persona,
            },
            Soltar: {"dron": dron, "brazo": brazo, "caja": caja},
            CogerTransportador: {
                "dron": dron,
                "transportador": transportador,
                "brazo": brazo,
            },
            SoltarTransportador: {
                "dron": dron,
                "transportador": transportador,
                "brazo": brazo,
            },
            MoverTransportador: {
                "dron": dron,
                "transportador": transportador,
                "brazo": brazo,
                "origen": DEPOSITO,
                "destino": LOCALIZACION1,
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

    def test_argumentos_validos_construyen_todas_las_acciones(self) -> None:
        """Comprueba que los argumentos de los que parten las otras pruebas son válidos.

        Sin esto, una prueba de abajo podría pasar por un error en
        ``_argumentos_objeto()`` y no por el valor incorrecto que prueba.
        """
        for cls, argumentos in self._argumentos_objeto().items():
            with self.subTest(cls=cls.__name__):
                cls(**argumentos, inicio_sim=0, duracion_sim=1)

    def test_tipo_de_objeto_incorrecto_en_cualquier_argumento(self) -> None:
        """Comprueba que cada acción rechaza un argumento objeto de otro tipo."""
        for cls, argumentos in self._argumentos_objeto().items():
            for argumento in argumentos:
                incorrecto = {**argumentos, argumento: "no es un objeto"}
                with (
                    self.subTest(cls=cls.__name__, argumento=argumento),
                    self.assertRaises(TypeError),
                ):
                    cls(**incorrecto, inicio_sim=0, duracion_sim=1)

    def test_brazo_de_otro_dron(self) -> None:
        """Comprueba que una acción rechaza un brazo que no es de su dron."""
        for cls, argumentos in self._argumentos_objeto().items():
            if "brazo" not in argumentos:
                continue
            incorrecto = {**argumentos, "brazo": self.otro_brazo}
            with self.subTest(cls=cls.__name__), self.assertRaises(ValueError):
                cls(**incorrecto, inicio_sim=0, duracion_sim=1)

    def test_tipo_de_inicio_sim_incorrecto(self) -> None:
        """Comprueba que un ``inicio_sim`` no numérico lanza ``TypeError``."""
        for inicio_sim in NO_NUMEROS:
            with self.subTest(inicio_sim=inicio_sim), self.assertRaises(TypeError):
                CogerCaja(self.dron, self.brazo, self.caja, inicio_sim)  # type: ignore[arg-type]

    def test_inicio_sim_tiene_que_ser_cero_o_mayor_y_finito(self) -> None:
        """Comprueba que se rechaza un ``inicio_sim`` negativo, infinito o NaN."""
        for inicio_sim in (-1, -0.5, float("inf"), float("nan")):
            with self.subTest(inicio_sim=inicio_sim), self.assertRaises(ValueError):
                CogerCaja(self.dron, self.brazo, self.caja, inicio_sim)

    def test_tipo_de_duracion_sim_incorrecto(self) -> None:
        """Comprueba que una ``duracion_sim`` no numérica lanza ``TypeError``."""
        for duracion_sim in NO_NUMEROS:
            with (
                self.subTest(duracion_sim=duracion_sim),
                self.assertRaises(TypeError),
            ):
                CogerCaja(self.dron, self.brazo, self.caja, 0, duracion_sim)  # type: ignore[arg-type]

    def test_duracion_sim_tiene_que_ser_mayor_que_cero_y_finita(self) -> None:
        """Comprueba que se rechaza una ``duracion_sim`` fuera de rango.

        Una de 0 o menos, infinita o NaN lanza ``ValueError``.
        """
        for duracion_sim in (0, -1, float("inf"), float("nan")):
            with (
                self.subTest(duracion_sim=duracion_sim),
                self.assertRaises(ValueError),
            ):
                CogerCaja(self.dron, self.brazo, self.caja, 0, duracion_sim)

    def test_tipo_de_desc_incorrecto(self) -> None:
        """Comprueba que una ``desc`` que no es una cadena lanza ``TypeError``."""
        for desc in (5, ["una descripción"]):
            with self.subTest(desc=desc), self.assertRaises(TypeError):
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1, desc)  # type: ignore[arg-type]

    def test_cada_accion_comprueba_sus_tiempos(self) -> None:
        """Comprueba que todas las acciones validan sus tiempos, no solo una.

        Cada una rechaza un tiempo de tipo incorrecto (``TypeError``) y uno fuera de
        rango (``ValueError``).
        """
        casos: list[tuple[str, Any, Any, type[Exception]]] = [
            ("tipo de inicio", "1", 1, TypeError),
            ("tipo de duracion", 0, "1", TypeError),
            ("inicio", -1, 1, ValueError),
            ("duracion", 0, 0, ValueError),
        ]
        for cls, argumentos in self._argumentos_objeto().items():
            for incorrecto, inicio_sim, duracion_sim, error in casos:
                with (
                    self.subTest(cls=cls.__name__, incorrecto=incorrecto),
                    self.assertRaises(error),
                ):
                    cls(**argumentos, inicio_sim=inicio_sim, duracion_sim=duracion_sim)

    def test_acciones_de_movimiento_rechazan_el_mismo_origen_y_destino(self) -> None:
        """Comprueba que los movimientos piden dos localizaciones distintas.

        La comprobación no depende del estado, así que se hace al construir la
        acción, no al ejecutarla.
        """
        for cls, argumentos in self._argumentos_objeto().items():
            if "origen" not in argumentos:
                continue
            mismo = {**argumentos, "destino": argumentos["origen"]}
            with self.subTest(cls=cls.__name__), self.assertRaises(ValueError):
                cls(**mismo, inicio_sim=0, duracion_sim=1)

    def test_atributos_validados_son_de_solo_lectura(self) -> None:
        """Comprueba que los valores validados de una acción no se escriben.

        Son los tiempos, la ``desc``, los indicadores y los objetos. ``Mundo`` los
        valida una vez, al construirse, así que escribirlos después se saltaría sus
        comprobaciones.
        """
        solo_lectura = (
            "inicio_sim",
            "duracion_sim",
            "tiempo_fin",
            "desc",
            "iniciada",
            "terminada",
        )
        for cls, argumentos in self._argumentos_objeto().items():
            accion = cls(**argumentos, inicio_sim=1, duracion_sim=2)
            # Los argumentos objeto de cada acción, p. ej. "dron", "brazo", "caja".
            for atributo in (*solo_lectura, *argumentos):
                with (
                    self.subTest(cls=cls.__name__, atributo=atributo),
                    self.assertRaises(AttributeError),
                ):
                    setattr(accion, atributo, 0)
            self.assertEqual(accion.tiempo_fin, 3)


class TestDescripcionAutomatica(unittest.TestCase):
    """La descripción que recibe una acción cuando no se da ninguna."""

    def setUp(self) -> None:
        """Crea un objeto de cada tipo para las acciones."""
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.persona = Persona("persona1", DEPOSITO, necesidades=COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

    def test_cada_accion_tiene_la_descripcion_automatica_esperada(self) -> None:
        """Comprueba la descripción generada de cada una de las nueve acciones."""
        casos = [
            (
                Mover(
                    dron=self.dron,
                    origen=DEPOSITO,
                    destino=LOCALIZACION1,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "Mover(dron=dron1, origen=deposito, destino=localizacion1, "
                    "inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                CogerCaja(
                    dron=self.dron,
                    brazo=self.brazo,
                    caja=self.caja,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "CogerCaja(dron=dron1, brazo=brazo, caja=caja1, "
                    "inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                EntregarCaja(
                    dron=self.dron,
                    brazo=self.brazo,
                    caja=self.caja,
                    persona=self.persona,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "EntregarCaja(dron=dron1, brazo=brazo, caja=caja1, "
                    "persona=persona1, inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                Soltar(
                    dron=self.dron,
                    brazo=self.brazo,
                    caja=self.caja,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "Soltar(dron=dron1, brazo=brazo, caja=caja1, "
                    "inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                CogerTransportador(
                    dron=self.dron,
                    brazo=self.brazo,
                    transportador=self.transportador,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "CogerTransportador(dron=dron1, brazo=brazo, "
                    "transportador=transportador1, inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                SoltarTransportador(
                    dron=self.dron,
                    brazo=self.brazo,
                    transportador=self.transportador,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "SoltarTransportador(dron=dron1, brazo=brazo, "
                    "transportador=transportador1, inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                MoverTransportador(
                    dron=self.dron,
                    brazo=self.brazo,
                    transportador=self.transportador,
                    origen=DEPOSITO,
                    destino=LOCALIZACION1,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "MoverTransportador(dron=dron1, brazo=brazo, "
                    "transportador=transportador1, origen=deposito, "
                    "destino=localizacion1, inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                PonerCajaEnTransportador(
                    dron=self.dron,
                    brazo=self.brazo,
                    caja=self.caja,
                    transportador=self.transportador,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "PonerCajaEnTransportador(dron=dron1, brazo=brazo, caja=caja1, "
                    "transportador=transportador1, inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
            (
                SacarCajaDeTransportador(
                    dron=self.dron,
                    brazo=self.brazo,
                    caja=self.caja,
                    transportador=self.transportador,
                    inicio_sim=0.5,
                    duracion_sim=2,
                ),
                (
                    "SacarCajaDeTransportador(dron=dron1, brazo=brazo, caja=caja1, "
                    "transportador=transportador1, inicio_sim=0.5, duracion_sim=2)"
                ),
            ),
        ]
        for accion, esperado in casos:
            with self.subTest(accion=type(accion).__name__):
                self.assertEqual(accion.desc, esperado)

    def test_una_descripcion_dada_se_conserva_tal_cual(self) -> None:
        """Comprueba que una descripción dada por el usuario no se sustituye."""
        accion = CogerCaja(
            dron=self.dron,
            brazo=self.brazo,
            caja=self.caja,
            inicio_sim=0,
            duracion_sim=1,
            desc="0.0000: (LOAD DRONE1 ARM BOX1 DEPOSIT) [D:1.00; C:1.00]",
        )
        self.assertEqual(
            accion.desc, "0.0000: (LOAD DRONE1 ARM BOX1 DEPOSIT) [D:1.00; C:1.00]"
        )

    def test_desc_none_genera_la_descripcion(self) -> None:
        """Comprueba que ``desc=None`` equivale a no dar ninguna descripción."""
        accion = CogerCaja(self.dron, self.brazo, self.caja, 0, desc=None)
        self.assertEqual(
            accion.desc,
            "CogerCaja(dron=dron1, brazo=brazo, caja=caja1, inicio_sim=0, "
            "duracion_sim=1.0)",
        )


if __name__ == "__main__":
    unittest.main()


class TestReprAcciones(unittest.TestCase):
    """``repr()`` de las acciones: tiene la forma de la llamada que las construye."""

    def setUp(self) -> None:
        """Crea los objetos que usan las acciones."""
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 2)

    def test_objetos_en_el_orden_de_los_argumentos(self) -> None:
        """Comprueba que los objetos aparecen como se pasan y después los tiempos."""
        accion = MoverTransportador(
            self.dron, self.brazo, self.transportador, DEPOSITO, LOCALIZACION1, 2, 1.5
        )
        self.assertEqual(
            repr(accion),
            "MoverTransportador(Dron('dron1'), Brazo('brazo'), "
            "Transportador('transportador1'), Localizacion('deposito'), "
            "Localizacion('localizacion1'), "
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
        plan = [Mover(self.dron, DEPOSITO, LOCALIZACION1, 0, 1)]
        self.assertEqual(
            str(plan),
            "[Mover(Dron('dron1'), Localizacion('deposito'), "
            "Localizacion('localizacion1'), inicio_sim=0, duracion_sim=1)]",
        )
