"""Pruebas de la regla de solapamiento entre las acciones de un dron.

La simulación aplica la regla cuando empieza cada acción, antes de mirar las
condiciones de la propia acción: un movimiento (``Mover`` o ``MoverTransportador``)
ocupa el dron entero, y cualquier otra acción solo el brazo que usa. Una acción que
la incumple no empieza y deja el plan como ``"NO EJECUTABLE"``.

Primero se prueba lo que la regla permite y después lo que rechaza. Las pruebas de
rechazo recorren las nueve acciones: en cada caso una acción dura 2 y otra del mismo
dron empieza a su mitad. La acción que se rechaza cumple todas sus condiciones
siempre que es posible, para que solo la regla la pueda rechazar.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import DEPOSITO, LOCALIZACION1
from regression.apoyo.escenario_de_errores import EscenarioDeErrores
from simulador_pddl.acciones import (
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

if TYPE_CHECKING:
    from simulador_pddl.acciones import Accion
    from simulador_pddl.objetos import Brazo


class TestSolapamientosPermitidos(EscenarioDeErrores):
    """Lo que la regla permite hacer a la vez o seguido."""

    def test_dos_brazos_de_un_dron_actuan_a_la_vez(self) -> None:
        """Comprueba que un dron puede hacer dos acciones a la vez con dos brazos.

        Mientras un brazo coge una caja, el otro empieza a coger un transportador.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 2),
                CogerTransportador(self.dron1, self.brazo2, self.transportador1, 1, 2),
            ]
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIs(self.brazo1.caja, self.caja1)
        self.assertIs(self.brazo2.transportador, self.transportador1)

    def test_dos_drones_se_mueven_a_la_vez(self) -> None:
        """Comprueba que el movimiento de un dron no ocupa a los demás drones."""
        mundo = self.crear_mundo(
            [
                Mover(self.dron1, DEPOSITO, LOCALIZACION1, 0, 2),
                Mover(self.dron2, DEPOSITO, LOCALIZACION1, 1, 2),
            ]
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.dron1.localizacion, LOCALIZACION1)
        self.assertEqual(self.dron2.localizacion, LOCALIZACION1)

    def test_un_dron_actua_mientras_otro_se_mueve(self) -> None:
        """Comprueba que un dron puede coger una caja mientras otro dron se mueve."""
        mundo = self.crear_mundo(
            [
                Mover(self.dron1, DEPOSITO, LOCALIZACION1, 0, 2),
                CogerCaja(self.dron2, self.brazo3, self.caja1, 1, 2),
            ]
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.dron1.localizacion, LOCALIZACION1)
        self.assertIs(self.brazo3.caja, self.caja1)

    def test_una_accion_empieza_en_el_instante_en_que_termina_la_anterior(
        self,
    ) -> None:
        """Comprueba que una acción que termina ya no ocupa ni el brazo ni el dron.

        Cada acción empieza en el instante exacto en que termina la anterior: el
        brazo coge una caja y la suelta, el dron se mueve y el mismo brazo coge otra
        caja en el destino.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                Soltar(self.dron1, self.brazo1, self.caja1, 1, 1),
                Mover(self.dron1, DEPOSITO, LOCALIZACION1, 2, 1),
                CogerCaja(self.dron1, self.brazo1, self.caja_lejos, 3, 1),
            ]
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(informe.acciones_terminadas, 4)
        self.assertIs(self.brazo1.caja, self.caja_lejos)


class TestSolapamientosRechazados(EscenarioDeErrores):
    """Lo que la regla rechaza: dos acciones de un dron que no caben a la vez.

    En todas las pruebas, la acción que está en curso va de t=4 a t=6 y la que se
    rechaza empieza en t=5. Los objetos se crean de nuevo en cada caso de una tabla,
    porque cada caso ejecuta su propio plan.
    """

    def acciones_de_brazo_en_curso(self) -> dict[type[Accion], list[Accion]]:
        """Devuelve, por cada acción de brazo, un plan que la deja en curso.

        La última acción de cada plan usa ``brazo1`` y va de t=4 a t=6. Las
        anteriores la preparan (p. ej. cogen la caja que se va a soltar) y terminan
        antes.
        """
        dron, brazo = self.dron1, self.brazo1
        caja, transportador = self.caja1, self.transportador1
        coger = CogerCaja(dron, brazo, caja, 0, 1)
        return {
            CogerCaja: [CogerCaja(dron, brazo, caja, 4, 2)],
            EntregarCaja: [coger, EntregarCaja(dron, brazo, caja, self.persona1, 4, 2)],
            Soltar: [coger, Soltar(dron, brazo, caja, 4, 2)],
            CogerTransportador: [CogerTransportador(dron, brazo, transportador, 4, 2)],
            SoltarTransportador: [
                CogerTransportador(dron, brazo, transportador, 0, 1),
                SoltarTransportador(dron, brazo, transportador, 4, 2),
            ],
            PonerCajaEnTransportador: [
                coger,
                PonerCajaEnTransportador(dron, brazo, caja, transportador, 4, 2),
            ],
            SacarCajaDeTransportador: [
                coger,
                PonerCajaEnTransportador(dron, brazo, caja, transportador, 1, 1),
                SacarCajaDeTransportador(dron, brazo, caja, transportador, 4, 2),
            ],
        }

    def acciones_que_empiezan(self, brazo: Brazo) -> dict[type[Accion], list[Accion]]:
        """Devuelve, por cada clase, un plan cuya última acción es de esa clase.

        La última acción de cada plan empieza en t=5, es de ``dron1`` y, si usa un
        brazo, usa ``brazo``. Las anteriores la preparan y terminan antes de t=4. Usan
        otra caja y otro transportador que las acciones en curso. Así, si ``brazo``
        está libre, la acción cumple todas sus condiciones y solo la puede rechazar la
        regla de solapamiento.
        """
        dron, caja, transportador = self.dron1, self.caja2, self.transportador2
        coger = CogerCaja(dron, brazo, caja, 0, 1)
        return {
            Mover: [Mover(dron, DEPOSITO, LOCALIZACION1, 5, 1)],
            CogerCaja: [CogerCaja(dron, brazo, caja, 5, 1)],
            EntregarCaja: [coger, EntregarCaja(dron, brazo, caja, self.persona1, 5, 1)],
            Soltar: [coger, Soltar(dron, brazo, caja, 5, 1)],
            CogerTransportador: [CogerTransportador(dron, brazo, transportador, 5, 1)],
            SoltarTransportador: [
                CogerTransportador(dron, brazo, transportador, 0, 1),
                SoltarTransportador(dron, brazo, transportador, 5, 1),
            ],
            MoverTransportador: [
                MoverTransportador(
                    dron, brazo, transportador, DEPOSITO, LOCALIZACION1, 5, 1
                )
            ],
            PonerCajaEnTransportador: [
                coger,
                PonerCajaEnTransportador(dron, brazo, caja, transportador, 5, 1),
            ],
            SacarCajaDeTransportador: [
                coger,
                PonerCajaEnTransportador(dron, brazo, caja, transportador, 1, 1),
                SacarCajaDeTransportador(dron, brazo, caja, transportador, 5, 1),
            ],
        }

    def unir(self, en_curso: list[Accion], empieza: list[Accion]) -> list[Accion]:
        """Une dos planes de las tablas en uno.

        Primero van las acciones que preparan, después la que queda en curso y, la
        última, la que se rechaza.
        """
        return [*en_curso[:-1], *empieza[:-1], en_curso[-1], empieza[-1]]

    def comprobar_que_el_dron_esta_ocupado(self, plan: list[Accion]) -> None:
        """Comprueba que la última acción no empieza porque el dron está ocupado.

        La acción en curso es la penúltima del plan.
        """
        en_curso, rechazada = plan[-2], plan[-1]
        self.comprobar_fallo(
            plan,
            f"el dron dron1 no puede empezar {rechazada.desc!r} en t=5 antes de "
            f"terminar {en_curso.desc!r} en t=6",
        )

    def test_ninguna_accion_empieza_durante_un_mover(self) -> None:
        """Comprueba que ``Mover`` ocupa el dron entero.

        Las acciones de brazo usan un brazo que el movimiento no nombra, así que
        solo esta regla las puede rechazar.
        """
        for clase in self.acciones_que_empiezan(self.brazo1):
            with self.subTest(clase.__name__):
                self.setUp()
                self.comprobar_que_el_dron_esta_ocupado(
                    self.unir(
                        [Mover(self.dron1, DEPOSITO, LOCALIZACION1, 4, 2)],
                        self.acciones_que_empiezan(self.brazo1)[clase],
                    )
                )

    def test_ninguna_accion_empieza_durante_un_mover_transportador(self) -> None:
        """Comprueba que ``MoverTransportador`` ocupa el dron entero, como ``Mover``.

        El transportador se mueve con ``brazo1`` y las acciones de brazo usan
        ``brazo2``, que está libre.
        """
        for clase in self.acciones_que_empiezan(self.brazo2):
            with self.subTest(clase.__name__):
                self.setUp()
                self.comprobar_que_el_dron_esta_ocupado(
                    self.unir(
                        [
                            MoverTransportador(
                                self.dron1,
                                self.brazo1,
                                self.transportador1,
                                DEPOSITO,
                                LOCALIZACION1,
                                4,
                                2,
                            )
                        ],
                        self.acciones_que_empiezan(self.brazo2)[clase],
                    )
                )

    def test_un_movimiento_no_empieza_durante_una_accion_de_brazo(self) -> None:
        """Comprueba que el dron no se mueve mientras uno de sus brazos trabaja.

        Con cada acción de brazo en curso se prueban los dos movimientos.
        ``MoverTransportador`` usa el otro brazo, que está libre.
        """
        for clase_en_curso in self.acciones_de_brazo_en_curso():
            for movimiento in (Mover, MoverTransportador):
                with self.subTest(
                    f"{movimiento.__name__} durante {clase_en_curso.__name__}"
                ):
                    self.setUp()
                    self.comprobar_que_el_dron_esta_ocupado(
                        self.unir(
                            self.acciones_de_brazo_en_curso()[clase_en_curso],
                            self.acciones_que_empiezan(self.brazo2)[movimiento],
                        )
                    )

    def test_un_brazo_no_empieza_una_accion_durante_otra(self) -> None:
        """Comprueba que un brazo no hace dos acciones a la vez.

        Se prueba cada acción de brazo en curso con cada acción de brazo que empieza,
        las dos con ``brazo1``. El error nombra el brazo, no solo el dron.

        Aquí la acción que empieza casi nunca cumple sus propias condiciones: un
        brazo que está cogiendo una caja no puede sujetar otra para soltarla. La
        simulación comprueba el solapamiento antes que las condiciones de la acción,
        así que el error es el de solapamiento, que es el que explica el problema.
        """
        for clase_en_curso in self.acciones_de_brazo_en_curso():
            for clase in self.acciones_de_brazo_en_curso():
                with self.subTest(
                    f"{clase.__name__} durante {clase_en_curso.__name__}"
                ):
                    self.setUp()
                    plan = [
                        *self.acciones_de_brazo_en_curso()[clase_en_curso],
                        self.acciones_que_empiezan(self.brazo1)[clase][-1],
                    ]
                    self.comprobar_fallo(
                        plan,
                        f"el brazo brazo1 del dron dron1 no puede empezar "
                        f"{plan[-1].desc!r} en t=5 antes de terminar "
                        f"{plan[-2].desc!r} en t=6",
                    )
