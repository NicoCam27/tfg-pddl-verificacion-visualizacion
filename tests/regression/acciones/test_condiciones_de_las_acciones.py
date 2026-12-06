"""Pruebas de las condiciones ``at start`` de cada acción.

Cada acción exige algo del estado para poder empezar: que el dron esté junto a
la caja, que el brazo esté libre, que la persona necesite el contenido. Cada
prueba ejecuta un plan cuya última acción incumple una sola de esas condiciones y
cumple las demás, y comprueba que el plan falla en ese instante con el mensaje
que explica por qué, que la acción no llega a empezar y que el estado de los
objetos no cambia.

Aquí el plan incumple la condición por sí solo. Las condiciones que se incumplen
porque otra acción está en curso se prueban en ``test_acciones_en_curso.py``.
"""

from __future__ import annotations

from regression.acciones.escenario_de_errores import EscenarioDeErrores
from regression.apoyo.contenidos_y_localizaciones import DEPOSITO, LOCALIZACION1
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


class TestCondicionesDeMover(EscenarioDeErrores):
    """Lo que ``Mover`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_en_el_origen(self) -> None:
        """Comprueba el fallo si el dron no está en el origen."""
        self.comprobar_fallo(
            [
                Mover(self.dron1, LOCALIZACION1, DEPOSITO, 1, 1),
            ],
            "el dron dron1 no está en la localización localizacion1, está en la "
            "localización deposito",
        )


class TestCondicionesDeCogerCaja(EscenarioDeErrores):
    """Lo que ``CogerCaja`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_junto_a_la_caja(self) -> None:
        """Comprueba el fallo si el dron no está junto a la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja_lejos, 1, 1),
            ],
            "el dron dron1 está en la localización deposito, pero la caja caja_lejos "
            "está en la localización localizacion1",
        )

    def test_falla_si_el_brazo_ya_sujeta_otra_caja(self) -> None:
        """Comprueba el fallo si el brazo ya sujeta otra caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron1, self.brazo1, self.caja2, 2, 1),
            ],
            "el brazo brazo1 ya sujeta la caja caja1",
        )

    def test_falla_si_el_brazo_lleva_un_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva un transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 0, 1),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "el brazo brazo1 ya está reservado para llevar el transportador "
            "transportador1",
        )

    def test_falla_si_otro_brazo_del_dron_ya_la_sujeta(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron ya sujeta la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron1, self.brazo2, self.caja1, 2, 1),
            ],
            "el dron dron1 no puede coger la caja caja1, ya la sujeta con el brazo "
            "brazo1",
        )

    def test_falla_si_la_sujeta_otro_dron(self) -> None:
        """Comprueba el fallo si otro dron sujeta la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron2, self.brazo3, self.caja1, 0, 1),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al dron dron2",
        )

    def test_falla_si_esta_dentro_de_un_transportador(self) -> None:
        """Comprueba el fallo si la caja está dentro de un transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 3, 1),
            ],
            "la caja caja1 no se puede coger, pertenece al transportador "
            "transportador1",
        )

    def test_falla_si_ya_esta_entregada(self) -> None:
        """Comprueba el fallo si la caja ya está entregada."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                EntregarCaja(self.dron1, self.brazo1, self.caja1, self.persona1, 1, 1),
                CogerCaja(self.dron1, self.brazo1, self.caja1, 3, 1),
            ],
            "la caja caja1 no se puede coger, pertenece a la persona persona1",
        )


class TestCondicionesDeEntregarCaja(EscenarioDeErrores):
    """Lo que ``EntregarCaja`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_junto_a_la_persona(self) -> None:
        """Comprueba el fallo si el dron no está junto a la persona."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                EntregarCaja(
                    self.dron1, self.brazo1, self.caja1, self.persona_lejos, 2, 1
                ),
            ],
            "el dron dron1 está en la localización deposito, pero la persona "
            "persona_lejos está en la localización localizacion1",
        )

    def test_falla_si_la_persona_no_necesita_el_contenido(self) -> None:
        """Comprueba el fallo si la persona no necesita el contenido de la caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja_medicina, 0, 1),
                EntregarCaja(
                    self.dron1, self.brazo1, self.caja_medicina, self.persona1, 2, 1
                ),
            ],
            "la caja caja_medicina no se puede entregar a la persona persona1: tiene "
            "'medicina', y la persona necesita 'comida'",
        )

    def test_falla_si_el_brazo_esta_vacio(self) -> None:
        """Comprueba el fallo si el brazo está vacío."""
        self.comprobar_fallo(
            [
                EntregarCaja(self.dron1, self.brazo1, self.caja1, self.persona1, 1, 1),
            ],
            "el brazo brazo1 no sujeta la caja caja1, está vacío",
        )

    def test_falla_si_el_brazo_sujeta_otra_caja(self) -> None:
        """Comprueba el fallo si el brazo sujeta otra caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja2, 0, 1),
                EntregarCaja(self.dron1, self.brazo1, self.caja1, self.persona1, 2, 1),
            ],
            "el brazo brazo1 no sujeta la caja caja1, sujeta la caja caja2",
        )

    def test_falla_si_el_brazo_lleva_un_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva un transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 0, 1),
                EntregarCaja(self.dron1, self.brazo1, self.caja1, self.persona1, 2, 1),
            ],
            "el brazo brazo1 no sujeta la caja caja1, está reservado para llevar el "
            "transportador transportador1",
        )

    def test_falla_si_la_persona_ya_recibio_ese_contenido(self) -> None:
        """Comprueba el fallo si la persona ya ha recibido ese contenido."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron1, self.brazo2, self.caja2, 0, 1),
                EntregarCaja(self.dron1, self.brazo1, self.caja1, self.persona1, 1, 1),
                EntregarCaja(self.dron1, self.brazo2, self.caja2, self.persona1, 3, 1),
            ],
            "la caja caja2 no se puede entregar a la persona persona1: tiene "
            "'comida', y la persona no necesita nada",
        )


class TestCondicionesDeSoltar(EscenarioDeErrores):
    """Lo que ``Soltar`` exige para empezar."""

    def test_falla_si_el_brazo_esta_vacio(self) -> None:
        """Comprueba el fallo si el brazo está vacío."""
        self.comprobar_fallo(
            [
                Soltar(self.dron1, self.brazo1, self.caja1, 1, 1),
            ],
            "el brazo brazo1 no sujeta la caja caja1, está vacío",
        )

    def test_falla_si_el_brazo_sujeta_otra_caja(self) -> None:
        """Comprueba el fallo si el brazo sujeta otra caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja2, 0, 1),
                Soltar(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "el brazo brazo1 no sujeta la caja caja1, sujeta la caja caja2",
        )

    def test_falla_si_el_brazo_lleva_un_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva un transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 0, 1),
                Soltar(self.dron1, self.brazo1, self.caja1, 2, 1),
            ],
            "el brazo brazo1 no sujeta la caja caja1, está reservado para llevar el "
            "transportador transportador1",
        )


class TestCondicionesDeCogerTransportador(EscenarioDeErrores):
    """Lo que ``CogerTransportador`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_junto_al_transportador(self) -> None:
        """Comprueba el fallo si el dron no está junto al transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(
                    self.dron1, self.brazo1, self.transportador_lejos, 1, 1
                ),
            ],
            "el dron dron1 está en la localización deposito, pero el transportador "
            "transportador_lejos está en la localización localizacion1",
        )

    def test_falla_si_el_brazo_sujeta_una_caja(self) -> None:
        """Comprueba el fallo si el brazo sujeta una caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el brazo brazo1 ya sujeta la caja caja1",
        )

    def test_falla_si_el_brazo_lleva_otro_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva otro transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo1, self.transportador2, 0, 1),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el brazo brazo1 ya está reservado para llevar el transportador "
            "transportador2",
        )

    def test_falla_si_lo_sujeta_otro_dron(self) -> None:
        """Comprueba el fallo si otro dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron2 con el brazo brazo3",
        )

    def test_falla_si_lo_sujeta_otro_brazo_del_dron(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo2, self.transportador1, 0, 1),
                CogerTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el transportador transportador1 no se puede coger, lo sujeta el dron "
            "dron1 con el brazo brazo2",
        )


class TestCondicionesDeSoltarTransportador(EscenarioDeErrores):
    """Lo que ``SoltarTransportador`` exige para empezar."""

    def test_falla_si_ningun_dron_lo_sujeta(self) -> None:
        """Comprueba el fallo si ningún dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                SoltarTransportador(self.dron1, self.brazo1, self.transportador1, 1, 1),
            ],
            "el dron dron1 no puede soltar el transportador transportador1, ningún "
            "dron lo sujeta",
        )

    def test_falla_si_lo_sujeta_otro_dron(self) -> None:
        """Comprueba el fallo si otro dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
                SoltarTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el dron dron1 no puede soltar el transportador transportador1, lo sujeta "
            "el dron dron2",
        )

    def test_falla_si_lo_sujeta_otro_brazo_del_dron(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo2, self.transportador1, 0, 1),
                SoltarTransportador(self.dron1, self.brazo1, self.transportador1, 2, 1),
            ],
            "el dron dron1 no puede soltar el transportador transportador1 con el "
            "brazo brazo1, está sujeto con el brazo brazo2",
        )


class TestCondicionesDePonerCajaEnTransportador(EscenarioDeErrores):
    """Lo que ``PonerCajaEnTransportador`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_junto_al_transportador(self) -> None:
        """Comprueba el fallo si el dron no está junto al transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador_lejos, 2, 1
                ),
            ],
            "el dron dron1 está en la localización deposito, pero el transportador "
            "transportador_lejos está en la localización localizacion1",
        )

    def test_falla_si_lo_sujeta_otro_dron(self) -> None:
        """Comprueba el fallo si otro dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "la caja caja1 no se puede meter en el transportador transportador1, lo "
            "sujeta el dron dron2 con el brazo brazo3",
        )

    def test_falla_si_lo_sujeta_otro_brazo_del_dron(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerTransportador(self.dron1, self.brazo2, self.transportador1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "la caja caja1 no se puede meter en el transportador transportador1, lo "
            "sujeta el dron dron1 con el brazo brazo2",
        )

    def test_falla_si_el_brazo_esta_vacio(self) -> None:
        """Comprueba el fallo si el brazo está vacío."""
        self.comprobar_fallo(
            [
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
            ],
            "el brazo brazo1 no sujeta la caja caja1, está vacío",
        )

    def test_falla_si_el_brazo_sujeta_otra_caja(self) -> None:
        """Comprueba el fallo si el brazo sujeta otra caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja2, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "el brazo brazo1 no sujeta la caja caja1, sujeta la caja caja2",
        )

    def test_falla_si_el_brazo_lleva_un_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva otro transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo1, self.transportador2, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 2, 1
                ),
            ],
            "el brazo brazo1 no sujeta la caja caja1, está reservado para llevar el "
            "transportador transportador2",
        )

    def test_falla_si_el_transportador_esta_lleno(self) -> None:
        """Comprueba el fallo si el transportador está lleno."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                CogerCaja(self.dron1, self.brazo2, self.caja2, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo2, self.caja2, self.transportador1, 3, 1
                ),
            ],
            "el transportador transportador1 ha llegado a su capacidad máxima de 1, "
            "contando las cajas que se están metiendo en él o sacando de él",
        )


class TestCondicionesDeSacarCajaDeTransportador(EscenarioDeErrores):
    """Lo que ``SacarCajaDeTransportador`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_junto_al_transportador(self) -> None:
        """Comprueba el fallo si el dron no está junto al transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                Mover(self.dron1, DEPOSITO, LOCALIZACION1, 2, 1),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "el dron dron1 está en la localización localizacion1, pero el "
            "transportador transportador1 está en la localización deposito",
        )

    def test_falla_si_la_caja_no_esta_dentro(self) -> None:
        """Comprueba el fallo si la caja no está dentro del transportador."""
        self.comprobar_fallo(
            [
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
            ],
            "la caja caja1 no está en el transportador transportador1",
        )

    def test_falla_si_lo_sujeta_otro_dron(self) -> None:
        """Comprueba el fallo si otro dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 2, 1),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "la caja caja1 no se puede sacar del transportador transportador1, lo "
            "sujeta el dron dron2 con el brazo brazo3",
        )

    def test_falla_si_lo_sujeta_otro_brazo_del_dron(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerTransportador(self.dron1, self.brazo2, self.transportador1, 2, 1),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "la caja caja1 no se puede sacar del transportador transportador1, lo "
            "sujeta el dron dron1 con el brazo brazo2",
        )

    def test_falla_si_el_brazo_sujeta_otra_caja(self) -> None:
        """Comprueba el fallo si el brazo sujeta otra caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerCaja(self.dron1, self.brazo1, self.caja2, 2, 1),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "el brazo brazo1 ya sujeta la caja caja2",
        )

    def test_falla_si_el_brazo_lleva_un_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva otro transportador."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
                PonerCajaEnTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 1, 1
                ),
                CogerTransportador(self.dron1, self.brazo1, self.transportador2, 2, 1),
                SacarCajaDeTransportador(
                    self.dron1, self.brazo1, self.caja1, self.transportador1, 4, 1
                ),
            ],
            "el brazo brazo1 ya está reservado para llevar el transportador "
            "transportador2",
        )


class TestCondicionesDeMoverTransportador(EscenarioDeErrores):
    """Lo que ``MoverTransportador`` exige para empezar."""

    def test_falla_si_el_dron_no_esta_en_el_origen(self) -> None:
        """Comprueba el fallo si el dron no está en el origen."""
        self.comprobar_fallo(
            [
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador1,
                    LOCALIZACION1,
                    DEPOSITO,
                    1,
                    1,
                ),
            ],
            "el dron dron1 no está en la localización localizacion1, está en la "
            "localización deposito",
        )

    def test_falla_si_el_transportador_no_esta_en_el_origen(self) -> None:
        """Comprueba el fallo si el transportador no está en el origen."""
        self.comprobar_fallo(
            [
                MoverTransportador(
                    self.dron1,
                    self.brazo1,
                    self.transportador_lejos,
                    DEPOSITO,
                    LOCALIZACION1,
                    1,
                    1,
                ),
            ],
            "el dron dron1 está en la localización deposito, pero el transportador "
            "transportador_lejos está en la localización localizacion1",
        )

    def test_falla_si_el_brazo_sujeta_una_caja(self) -> None:
        """Comprueba el fallo si el brazo sujeta una caja."""
        self.comprobar_fallo(
            [
                CogerCaja(self.dron1, self.brazo1, self.caja1, 0, 1),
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
            "el brazo brazo1 ya sujeta la caja caja1",
        )

    def test_falla_si_el_brazo_lleva_otro_transportador(self) -> None:
        """Comprueba el fallo si el brazo lleva otro transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo1, self.transportador2, 0, 1),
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
            "el brazo brazo1 ya está reservado para llevar el transportador "
            "transportador2",
        )

    def test_falla_si_lo_sujeta_otro_dron(self) -> None:
        """Comprueba el fallo si otro dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron2, self.brazo3, self.transportador1, 0, 1),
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

    def test_falla_si_lo_sujeta_otro_brazo_del_dron(self) -> None:
        """Comprueba el fallo si otro brazo del mismo dron sujeta el transportador."""
        self.comprobar_fallo(
            [
                CogerTransportador(self.dron1, self.brazo2, self.transportador1, 0, 1),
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
            "dron1 con el brazo brazo2",
        )
