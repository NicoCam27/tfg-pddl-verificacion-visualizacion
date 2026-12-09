"""Pruebas de las dos fases de cada acción.

Una acción durativa aplica unos efectos cuando empieza (``at start``) y otros
cuando termina (``at end``). Cada prueba ejecuta una acción que dura 2 y comprueba
el estado de los objetos a los que afecta en tres momentos: antes de que empiece,
a mitad y al terminar. Entre el inicio y el final nada cambia, así que el estado a
mitad es el que dejan los efectos ``at start``.

Solo se miran las propiedades públicas. Lo que una acción reserva sin que se vea
en ellas (el hueco de un transportador mientras se mete o se saca una caja) se
comprueba por sus consecuencias en ``test_acciones_de_transportadores.py``.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING

from bateria.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
)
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
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetos import Brazo, Caja, Dron, Persona, Transportador

if TYPE_CHECKING:
    from simulador_pddl.acciones import Accion


class TestFasesDeLasAcciones(unittest.TestCase):
    """Lo que cada acción cambia al empezar y lo que cambia al terminar."""

    def setUp(self) -> None:
        """Crea un dron, una caja, una persona y un transportador en el depósito."""
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 2)

    def crear_mundo(self, acciones: list[Accion]) -> Mundo:
        """Crea un mundo con los objetos de la prueba y las acciones dadas."""
        return Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
            cajas=[self.caja],
            personas=[self.persona],
            contenidos=[COMIDA],
            transportadores=[self.transportador],
        )

    def test_coger_caja_reserva_la_caja_al_empezar_y_la_sujeta_al_terminar(
        self,
    ) -> None:
        """Comprueba las fases de ``CogerCaja``, que dura de t=1 a t=3.

        Al empezar, la caja pasa a ser del dron, y así ninguna otra acción puede
        cogerla. El brazo no la sujeta hasta el final.
        """
        mundo = self.crear_mundo([CogerCaja(self.dron, self.brazo, self.caja, 1, 2)])

        mundo.avanzar_hasta(0.5)

        self.assertEqual(self.caja.estado, Caja.DISPONIBLE)
        self.assertIsNone(self.caja.propietario_actual)
        self.assertIsNone(self.brazo.caja)
        self.assertIsNone(self.brazo.transportador)

        mundo.avanzar_hasta(2)

        self.assertEqual(self.caja.estado, Caja.TRANSPORTADA)
        self.assertIs(self.caja.propietario_actual, self.dron)
        self.assertIsNone(self.brazo.caja)
        self.assertIsNone(self.brazo.transportador)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.caja.estado, Caja.TRANSPORTADA)
        self.assertIs(self.caja.propietario_actual, self.dron)
        self.assertIs(self.brazo.caja, self.caja)
        self.assertIsNone(self.brazo.transportador)

    def test_entregar_caja_entrega_la_caja_al_terminar(self) -> None:
        """Comprueba las fases de ``EntregarCaja``, que dura de t=2 a t=4.

        Al empezar solo se comprueba que la entrega es posible. La persona recibe
        la caja al final, y hasta entonces el brazo la sigue sujetando.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                EntregarCaja(self.dron, self.brazo, self.caja, self.persona, 2, 2),
            ]
        )

        # Antes de la acción y a mitad: nada cambia al empezar.
        for instante in (1.5, 3):
            mundo.avanzar_hasta(instante)
            with self.subTest(instante=instante):
                self.assertIs(self.brazo.caja, self.caja)
                self.assertEqual(self.caja.estado, Caja.TRANSPORTADA)
                self.assertIs(self.caja.propietario_actual, self.dron)
                self.assertEqual(self.persona.necesidades, [COMIDA])
                self.assertEqual(self.persona.cajas_poseidas, [])

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(self.brazo.caja)
        self.assertEqual(self.caja.estado, Caja.ENTREGADA)
        self.assertIs(self.caja.propietario_actual, self.persona)
        self.assertEqual(self.persona.necesidades, [])
        self.assertEqual(self.persona.cajas_poseidas, [self.caja])

    def test_soltar_deja_la_caja_al_terminar(self) -> None:
        """Comprueba las fases de ``Soltar``, que dura de t=3 a t=5.

        El dron ha llevado antes la caja a otra localización. Al empezar solo se
        comprueba que el brazo sujeta la caja. La caja queda disponible al final,
        donde está el dron, y hasta entonces sigue siendo del dron.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                Mover(self.dron, DEPOSITO, LOCALIZACION1, 1, 1),
                Soltar(self.dron, self.brazo, self.caja, 3, 2),
            ]
        )

        # Antes de la acción y a mitad: nada cambia al empezar.
        for instante in (2.5, 4):
            mundo.avanzar_hasta(instante)
            with self.subTest(instante=instante):
                self.assertIs(self.brazo.caja, self.caja)
                self.assertEqual(self.caja.estado, Caja.TRANSPORTADA)
                self.assertIs(self.caja.propietario_actual, self.dron)
                self.assertEqual(self.caja.localizacion, LOCALIZACION1)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(self.brazo.caja)
        self.assertEqual(self.caja.estado, Caja.DISPONIBLE)
        self.assertIsNone(self.caja.propietario_actual)
        self.assertEqual(self.caja.localizacion, LOCALIZACION1)

    def test_mover_lleva_al_dron_y_lo_que_sujeta_al_terminar(self) -> None:
        """Comprueba las fases de ``Mover``, que dura de t=2 a t=4.

        Al empezar solo se comprueba que el dron está en el origen. El dron y la
        caja que sujeta llegan al destino al final.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                Mover(self.dron, DEPOSITO, LOCALIZACION1, 2, 2),
            ]
        )

        # Antes de la acción y a mitad: nada cambia al empezar.
        for instante in (1.5, 3):
            mundo.avanzar_hasta(instante)
            with self.subTest(instante=instante):
                self.assertEqual(self.dron.localizacion, DEPOSITO)
                self.assertEqual(self.caja.localizacion, DEPOSITO)
                self.assertIs(self.brazo.caja, self.caja)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.dron.localizacion, LOCALIZACION1)
        self.assertEqual(self.caja.localizacion, LOCALIZACION1)
        self.assertIs(self.brazo.caja, self.caja)

    def test_poner_caja_en_transportador_mete_la_caja_al_terminar(self) -> None:
        """Comprueba las fases de ``PonerCajaEnTransportador``, de t=2 a t=4.

        Al empezar se reserva un hueco del transportador: la caja está en
        ``cajas_entrantes``. Pasa del brazo al transportador al final.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                PonerCajaEnTransportador(
                    self.dron, self.brazo, self.caja, self.transportador, 2, 2
                ),
            ]
        )

        # Antes de la acción y a mitad: el brazo sigue sujetando la caja, y a
        # mitad el transportador ya le guarda un hueco.
        for instante, entrantes in ((1.5, []), (3, [self.caja])):
            mundo.avanzar_hasta(instante)
            with self.subTest(instante=instante):
                self.assertIs(self.brazo.caja, self.caja)
                self.assertIs(self.caja.propietario_actual, self.dron)
                self.assertEqual(self.transportador.cajas_dentro, [])
                self.assertEqual(self.transportador.cajas_entrantes, entrantes)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(self.brazo.caja)
        self.assertIs(self.caja.propietario_actual, self.transportador)
        self.assertEqual(self.transportador.cajas_dentro, [self.caja])
        self.assertEqual(self.transportador.cajas_entrantes, [])

    def test_sacar_caja_de_transportador_la_saca_al_empezar_y_la_sujeta_al_terminar(
        self,
    ) -> None:
        """Comprueba las fases de ``SacarCajaDeTransportador``, de t=3 a t=5.

        Al empezar, la caja sale del transportador y pasa a ser del dron, pero
        sigue ocupando su hueco: está en ``cajas_salientes``. El brazo no la
        sujeta hasta el final.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                PonerCajaEnTransportador(
                    self.dron, self.brazo, self.caja, self.transportador, 1, 1
                ),
                SacarCajaDeTransportador(
                    self.dron, self.brazo, self.caja, self.transportador, 3, 2
                ),
            ]
        )

        mundo.avanzar_hasta(2.5)

        self.assertEqual(self.transportador.cajas_dentro, [self.caja])
        self.assertEqual(self.transportador.cajas_salientes, [])
        self.assertIs(self.caja.propietario_actual, self.transportador)
        self.assertIsNone(self.brazo.caja)
        self.assertIsNone(self.brazo.transportador)

        mundo.avanzar_hasta(4)

        self.assertEqual(self.transportador.cajas_dentro, [])
        self.assertEqual(self.transportador.cajas_salientes, [self.caja])
        self.assertIs(self.caja.propietario_actual, self.dron)
        self.assertIsNone(self.brazo.caja)
        self.assertIsNone(self.brazo.transportador)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.transportador.cajas_dentro, [])
        self.assertEqual(self.transportador.cajas_salientes, [])
        self.assertIs(self.caja.propietario_actual, self.dron)
        self.assertIs(self.brazo.caja, self.caja)
        self.assertIsNone(self.brazo.transportador)

    def test_coger_transportador_lo_reserva_al_empezar_y_lo_sujeta_al_terminar(
        self,
    ) -> None:
        """Comprueba las fases de ``CogerTransportador``, que dura de t=1 a t=3.

        Al empezar, el transportador pasa a ser del dron, con su brazo anotado, y
        así ninguna otra acción puede usarlo. El brazo no lo lleva hasta el final.
        """
        mundo = self.crear_mundo(
            [CogerTransportador(self.dron, self.brazo, self.transportador, 1, 2)]
        )

        mundo.avanzar_hasta(0.5)

        self.assertIsNone(self.transportador.propietario_actual)
        self.assertIsNone(self.transportador.brazo_actual)
        self.assertIsNone(self.brazo.transportador)
        self.assertIsNone(self.brazo.caja)

        mundo.avanzar_hasta(2)

        self.assertIs(self.transportador.propietario_actual, self.dron)
        self.assertIs(self.transportador.brazo_actual, self.brazo)
        self.assertIsNone(self.brazo.transportador)
        self.assertIsNone(self.brazo.caja)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIs(self.transportador.propietario_actual, self.dron)
        self.assertIs(self.transportador.brazo_actual, self.brazo)
        self.assertIs(self.brazo.transportador, self.transportador)
        self.assertIsNone(self.brazo.caja)

    def test_soltar_transportador_lo_libera_al_terminar(self) -> None:
        """Comprueba las fases de ``SoltarTransportador``, que dura de t=2 a t=4.

        Al empezar solo se comprueba que el brazo lleva el transportador. Queda
        libre al final, y hasta entonces el dron lo sigue sujetando.
        """
        mundo = self.crear_mundo(
            [
                CogerTransportador(self.dron, self.brazo, self.transportador, 0, 1),
                SoltarTransportador(self.dron, self.brazo, self.transportador, 2, 2),
            ]
        )

        # Antes de la acción y a mitad: nada cambia al empezar.
        for instante in (1.5, 3):
            mundo.avanzar_hasta(instante)
            with self.subTest(instante=instante):
                self.assertIs(self.transportador.propietario_actual, self.dron)
                self.assertIs(self.transportador.brazo_actual, self.brazo)
                self.assertIs(self.brazo.transportador, self.transportador)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(self.transportador.propietario_actual)
        self.assertIsNone(self.transportador.brazo_actual)
        self.assertIsNone(self.brazo.transportador)

    def test_mover_transportador_lo_coge_al_empezar_y_lo_deja_al_terminar(
        self,
    ) -> None:
        """Comprueba las fases de ``MoverTransportador``, que dura de t=3 a t=5.

        Al empezar, el dron coge el transportador, y el brazo ya lo lleva. Al
        final, el dron, el transportador y la caja que tiene dentro están en el
        destino, y el transportador queda libre.
        """
        mundo = self.crear_mundo(
            [
                CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
                PonerCajaEnTransportador(
                    self.dron, self.brazo, self.caja, self.transportador, 1, 1
                ),
                MoverTransportador(
                    self.dron,
                    self.brazo,
                    self.transportador,
                    DEPOSITO,
                    LOCALIZACION1,
                    3,
                    2,
                ),
            ]
        )

        mundo.avanzar_hasta(2.5)

        self.assertIsNone(self.transportador.propietario_actual)
        self.assertIsNone(self.transportador.brazo_actual)
        self.assertIsNone(self.brazo.transportador)
        self.assertIsNone(self.brazo.caja)

        mundo.avanzar_hasta(4)

        self.assertIs(self.transportador.propietario_actual, self.dron)
        self.assertIs(self.transportador.brazo_actual, self.brazo)
        self.assertIs(self.brazo.transportador, self.transportador)
        self.assertIsNone(self.brazo.caja)
        self.assertEqual(self.dron.localizacion, DEPOSITO)
        self.assertEqual(self.transportador.localizacion, DEPOSITO)
        self.assertEqual(self.caja.localizacion, DEPOSITO)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.dron.localizacion, LOCALIZACION1)
        self.assertEqual(self.transportador.localizacion, LOCALIZACION1)
        self.assertEqual(self.caja.localizacion, LOCALIZACION1)
        self.assertEqual(self.transportador.cajas_dentro, [self.caja])
        self.assertIsNone(self.transportador.propietario_actual)
        self.assertIsNone(self.transportador.brazo_actual)
        self.assertIsNone(self.brazo.transportador)
