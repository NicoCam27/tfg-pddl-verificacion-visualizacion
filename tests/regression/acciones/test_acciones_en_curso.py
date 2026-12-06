"""Pruebas de los conflictos de cada acción con otra que está en curso.

Una acción durativa reserva lo que usa cuando empieza y lo deja cuando termina.
Mientras dura, otra acción no puede usar lo mismo. En cada prueba, una acción dura
2 y la última del plan empieza a su mitad: el plan falla en ese instante con el
mensaje que explica por qué, la acción no llega a empezar y el estado de los
objetos no cambia. La última clase comprueba lo contrario: cuando la acción ha
terminado, lo que reservaba vuelve a estar libre.

Son las mismas condiciones ``at start`` de ``test_condiciones_de_las_acciones.py``,
incumplidas aquí porque otra acción ha empezado y no ha terminado. Que un dron o
un brazo no hagan dos acciones a la vez es otra regla, la de solapamiento, que
aplica la simulación (``simulacion/test_solapamiento.py``).
"""

from __future__ import annotations

from regression.acciones.escenario_de_errores import EscenarioDeErrores
from regression.apoyo.contenidos_y_localizaciones import DEPOSITO, LOCALIZACION1
from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    MoverTransportador,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
    SoltarTransportador,
)


class TestCogerCajaConOtraAccionEnCurso(EscenarioDeErrores):
    """Lo que impide empezar ``CogerCaja`` otra acción en curso."""

    def test_falla_si_otro_dron_la_esta_cogiendo(self) -> None:
        """Comprueba el fallo si otro dron está cogiendo la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 1, 2),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al dron dron2",
        )

    def test_falla_si_otro_brazo_del_dron_la_esta_cogiendo(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron está cogiendo la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo2, self.caja1, 1, 2),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "el dron dron1 no puede coger la caja caja1, ya la está cogiendo o "
            "sacando de un transportador con otro brazo",
        )

    def test_falla_si_otro_dron_la_esta_soltando(self) -> None:
        """Comprueba el fallo si otro dron está soltando la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                Soltar(self.dron2, self.brazo3, self.caja1, 1, 2),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al dron dron2",
        )

    def test_falla_si_otro_dron_la_esta_entregando(self) -> None:
        """Comprueba el fallo si otro dron está entregando la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                EntregarCaja(self.dron2, self.brazo3, self.caja1, self.persona1, 1, 2),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al dron dron2",
        )

    def test_falla_si_otro_dron_la_esta_metiendo_en_un_transportador(self) -> None:
        """Comprueba el fallo si otro dron está metiendo la caja en un transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 2
                ),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al dron dron2",
        )

    def test_falla_si_otro_dron_la_esta_sacando_de_un_transportador(self) -> None:
        """Comprueba el fallo si otro dron está sacando la caja de un transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 3, 2
                ),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 4, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al dron dron2",
        )

    def test_falla_si_otro_brazo_del_dron_la_esta_sacando_de_un_transportador(
        self,
    ) -> None:
        """Comprueba el fallo si otro brazo del dron la saca de un transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo2, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo2, self.caja1, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo2, self.caja1, self.transportador1, 3, 2
                ),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 4, 1),
            ],
            "el dron dron1 no puede coger la caja caja1, ya la está cogiendo o "
            "sacando de un transportador con otro brazo",
        )


class TestEntregarCajaConOtraAccionEnCurso(EscenarioDeErrores):
    """Lo que impide terminar ``EntregarCaja`` otra entrega en curso."""

    def test_falla_al_terminar_si_otra_entrega_en_curso_cubre_la_necesidad(
        self,
    ) -> None:
        """Comprueba que la segunda de dos entregas solapadas falla al terminar.

        Las dos empiezan cuando la persona todavía necesita la comida. La primera
        termina y se la quita, así que la segunda, que ya había empezado, no puede
        entregar la suya. Es la única acción que puede fallar al terminar.
        """
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron2, self.brazo3, self.caja2, 0, 1),
                EntregarCaja(self.dron1, self.brazo1, self.caja1, self.persona1, 1, 2),
                EntregarCaja(self.dron2, self.brazo3, self.caja2, self.persona1, 2, 2),
            ],
            "la caja caja2 no se puede entregar a la persona persona1: tiene "
            "'comida', y la persona no necesita nada",
            al_terminar=True,
        )


class TestCogerTransportadorConOtraAccionEnCurso(EscenarioDeErrores):
    """Lo que impide empezar ``CogerTransportador`` otra acción en curso."""

    def test_falla_si_otro_dron_lo_esta_cogiendo(self) -> None:
        """Comprueba el fallo si otro dron está cogiendo el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 1, 2),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_otro_dron_lo_esta_soltando(self) -> None:
        """Comprueba el fallo si otro dron está soltando el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
                SoltarTransportador(self.dron2, self.brazo3, self.transportador1, 1, 2),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_otro_dron_lo_esta_moviendo(self) -> None:
        """Comprueba el fallo si otro dron está moviendo el transportador."""
        self.comprobar_fallo(
            [
                MoverTransportador(
                    self.dron2,
                    self.brazo3,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    1,
                    2,
                ),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_se_le_esta_metiendo_una_caja(self) -> None:
        """Comprueba el fallo si se está metiendo una caja en el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 2
                ),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el transportador transportador1 no se puede coger, se está metiendo en "
            "él la caja caja1",
        )

    def test_falla_si_se_le_esta_sacando_una_caja(self) -> None:
        """Comprueba el fallo si se está sacando una caja del transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 3, 2
                ),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 4, 1),
            ],
            "el transportador transportador1 no se puede coger, se está sacando de él "
            "la caja caja1",
        )


class TestPonerCajaEnTransportadorConOtraAccionEnCurso(EscenarioDeErrores):
    """Lo que impide empezar ``PonerCajaEnTransportador`` otra acción en curso."""

    def test_falla_si_el_transportador_se_esta_cogiendo(self) -> None:
        """Comprueba el fallo si otro dron está cogiendo el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 1, 2),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "la caja caja1 no se puede meter en el transportador transportador1, lo "
            "sujeta el dron dron2 con el brazo brazo3",
        )

    def test_falla_si_el_transportador_se_esta_soltando(self) -> None:
        """Comprueba el fallo si otro dron está soltando el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
                SoltarTransportador(self.dron2, self.brazo3, self.transportador1, 1, 2),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "la caja caja1 no se puede meter en el transportador transportador1, lo "
            "sujeta el dron dron2 con el brazo brazo3",
        )

    def test_falla_si_el_unico_hueco_lo_ocupa_una_carga_en_curso(self) -> None:
        """Comprueba el fallo si su único hueco lo ocupa una caja que está entrando."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron2, self.brazo3, self.caja2, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja2, self.transportador1, 1, 2
                ),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "el transportador transportador1 ha llegado a su capacidad máxima de 1, "
            "contando las cajas que se están metiendo en él o sacando de él",
        )

    def test_falla_si_el_unico_hueco_lo_ocupa_una_caja_que_se_esta_sacando(
        self,
    ) -> None:
        """Comprueba el fallo si su único hueco lo ocupa una caja que está saliendo."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron2, self.brazo3, self.caja2, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja2, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron2, self.brazo3, self.caja2, self.transportador1, 3, 2
                ),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "el transportador transportador1 ha llegado a su capacidad máxima de 1, "
            "contando las cajas que se están metiendo en él o sacando de él",
        )


class TestSacarCajaDeTransportadorConOtraAccionEnCurso(EscenarioDeErrores):
    """Lo que impide empezar ``SacarCajaDeTransportador`` otra acción en curso."""

    def test_falla_si_la_caja_todavia_se_esta_metiendo(self) -> None:
        """Comprueba el fallo si la caja todavía se está metiendo."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 2
                ),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "la caja caja1 no se puede sacar del transportador transportador1, el "
            "dron dron2 todavía la está metiendo",
        )

    def test_falla_si_otro_dron_ya_la_esta_sacando(self) -> None:
        """Comprueba el fallo si otro dron ya está sacando la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 3, 2
                ),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "la caja caja1 no se puede sacar del transportador transportador1, el "
            "dron dron2 ya la está sacando",
        )

    def test_falla_si_el_transportador_se_esta_cogiendo(self) -> None:
        """Comprueba el fallo si otro dron está cogiendo el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 3, 2),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "la caja caja1 no se puede sacar del transportador transportador1, lo "
            "sujeta el dron dron2 con el brazo brazo3",
        )

    def test_falla_si_el_transportador_se_esta_soltando(self) -> None:
        """Comprueba el fallo si otro dron está soltando el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 2, 1),
                SoltarTransportador(self.dron2, self.brazo3, self.transportador1, 3, 2),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "la caja caja1 no se puede sacar del transportador transportador1, lo "
            "sujeta el dron dron2 con el brazo brazo3",
        )


class TestMoverTransportadorConOtraAccionEnCurso(EscenarioDeErrores):
    """Lo que impide empezar ``MoverTransportador`` otra acción en curso."""

    def test_falla_si_otro_dron_lo_esta_cogiendo(self) -> None:
        """Comprueba el fallo si otro dron está cogiendo el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 1, 2),
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    2,
                    1,
                ),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_otro_dron_lo_esta_soltando(self) -> None:
        """Comprueba el fallo si otro dron está soltando el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
                SoltarTransportador(self.dron2, self.brazo3, self.transportador1, 1, 2),
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    2,
                    1,
                ),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_otro_dron_lo_esta_moviendo(self) -> None:
        """Comprueba el fallo si otro dron está moviendo el transportador."""
        self.comprobar_fallo(
            [
                MoverTransportador(
                    self.dron2,
                    self.brazo3,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    1,
                    2,
                ),
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    2,
                    1,
                ),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_se_le_esta_metiendo_una_caja(self) -> None:
        """Comprueba el fallo si se está metiendo una caja en el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 2
                ),
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    2,
                    1,
                ),
            ],
            "el transportador transportador1 no se puede coger, se está metiendo en "
            "él la caja caja1",
        )

    def test_falla_si_se_le_esta_sacando_una_caja(self) -> None:
        """Comprueba el fallo si se está sacando una caja del transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron2, self.brazo3, self.caja1, self.transportador1, 3, 2
                ),
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador1,
                    DEPOSITO,
                    LOCALIZACION1,
                    4,
                    1,
                ),
            ],
            "el transportador transportador1 no se puede coger, se está sacando de él "
            "la caja caja1",
        )


class TestLoReservadoQuedaLibreAlTerminar(EscenarioDeErrores):
    """Lo que una acción reserva mientras dura queda libre cuando termina.

    Es la otra cara de las pruebas anteriores: aquí ninguna acción se solapa con
    otra, y el plan es ejecutable.
    """

    def test_el_hueco_vuelve_a_quedar_libre_al_sacar_la_caja(self) -> None:
        """Comprueba que una carga y una descarga terminadas no dejan nada reservado.

        El transportador tiene un solo hueco. ``dron1`` mete una caja y la saca, y
        después ``dron2`` mete otra: cabe, porque el hueco ha quedado libre.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron2, self.brazo3, self.caja2, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
                PonerCajaEnTransportador(
                    self.dron2, self.brazo3, self.caja2, self.transportador1, 3, 1
                ),
            ]
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.transportador1.cajas_dentro, [self.caja2])
        self.assertIs(self.brazo1.caja, self.caja1)
