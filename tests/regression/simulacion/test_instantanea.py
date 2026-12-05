"""Pruebas de que ``reiniciar()`` devuelve el mundo a su estado inicial.

La simulación guarda una instantánea del mundo al construirse y la restaura al
reiniciar. Las pruebas reinician a mitad de una acción, que ha aplicado sus
efectos ``at start`` y no los ``at end``, y en cualquier instante de un plan con
las nueve acciones, también después de un fallo.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING, Any

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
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
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from simulador_pddl.acciones import Accion


def estado_de(objetos: Sequence[object]) -> list[dict[str, Any]]:
    """Devuelve todos los atributos de cada objeto, con las listas copiadas.

    La ejecución cambia las listas dentro del propio objeto. Sin copiarlas, el estado
    devuelto cambiaría con ellas, y compararlo después no detectaría nada.
    """
    return [
        {
            atributo: list(valor) if isinstance(valor, list) else valor
            for atributo, valor in vars(objeto).items()
        }
        for objeto in objetos
    ]


class TestReiniciarRestauraEstadoAMitadDeAccion(unittest.TestCase):
    """``reiniciar()`` deshace los efectos de una acción que solo ha empezado."""

    def test_reiniciar_deshace_una_accion_que_empezo_y_no_termino(self) -> None:
        """Comprueba que ``reiniciar()`` restaura la caja que se coge a medias.

        ``_iniciar_coger_caja()`` ya cambia el estado de la caja (de ``DISPONIBLE`` a
        ``TRANSPORTADA``) antes de que termine la acción. ``reiniciar()`` tiene que
        devolverlo todo al estado inicial, no solo borrar los indicadores
        ``iniciada`` / ``terminada`` de la acción.
        """
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)

        acciones = [
            CogerCaja(dron=dron, brazo=brazo, caja=caja, inicio_sim=0, duracion_sim=1),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )

        # A mitad de CogerCaja: _iniciar_coger_caja() está aplicado,
        # _terminar_coger_caja() no.
        mundo.avanzar_hasta(0.5)

        self.assertEqual(caja.estado, Caja.TRANSPORTADA)

        mundo.reiniciar()

        self.assertEqual(caja.estado, Caja.DISPONIBLE)
        self.assertIsNone(brazo.caja)
        self.assertEqual(caja.localizacion, deposito)

    def test_reiniciar_libera_un_brazo_reservado_por_un_transportador(self) -> None:
        """Comprueba que ``reiniciar()`` libera el brazo de un movimiento a medias.

        El transportador se coge cuando empieza la acción, así que el brazo queda
        reservado antes de que termine la acción, sin ninguna caja. ``reiniciar()``
        tiene que liberar el brazo y el transportador: si el brazo siguiera
        reservado, ninguna acción posterior podría usarlo, y el mismo plan no se
        podría volver a ejecutar.
        """
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        transportador = Transportador("transportador1", deposito, 2)

        acciones = [
            MoverTransportador(
                dron,
                brazo,
                transportador,
                deposito,
                localizacion1,
                inicio_sim=0,
                duracion_sim=2,
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
        )

        # A mitad de la acción: el transportador está cogido y no soltado.
        mundo.avanzar_hasta(1.0)

        self.assertIs(brazo.transportador, transportador)
        self.assertIs(transportador.propietario_actual, dron)

        mundo.reiniciar()

        self.assertIsNone(brazo.transportador)
        self.assertIsNone(brazo.caja)
        self.assertIsNone(transportador.propietario_actual)
        self.assertIsNone(transportador.brazo_actual)

        # El mismo plan se vuelve a ejecutar desde el principio.
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(transportador.localizacion, localizacion1)

    def test_reiniciar_durante_una_carga_libera_el_hueco_reservado(self) -> None:
        """Comprueba que ``reiniciar()`` a mitad de una carga no deja huecos reservados.

        Después del reinicio el transportador se puede coger, y el plan se vuelve a
        ejecutar.
        """
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", DEPOSITO, [brazo1])
        dron2 = Dron("dron2", DEPOSITO, [brazo2])
        caja1 = Caja("caja1", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 1)
        objetos: dict[str, list[Any]] = {
            "localizaciones": [DEPOSITO],
            "drones": [dron1, dron2],
            "cajas": [caja1],
            "personas": [],
            "contenidos": [COMIDA],
            "transportadores": [transportador],
        }
        acciones = [
            CogerCaja(dron1, brazo1, caja1, inicio_sim=0, duracion_sim=1),
            PonerCajaEnTransportador(
                dron1,
                brazo1,
                caja1,
                transportador,
                inicio_sim=1,
                duracion_sim=4,
            ),
            CogerTransportador(
                dron2,
                brazo2,
                transportador,
                inicio_sim=5,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **objetos)

        mundo.avanzar_hasta(3.0)
        mundo.reiniciar()

        self.assertIsNone(brazo1.caja)
        self.assertEqual(caja1.estado, Caja.DISPONIBLE)

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(transportador.cajas_dentro, [caja1])
        self.assertIs(transportador.propietario_actual, dron2)

    def test_reiniciar_durante_una_descarga_deja_coger_el_transportador(self) -> None:
        """Comprueba que ``reiniciar()`` a mitad de una descarga libera todo.

        Un transportador no se puede coger mientras se saca una caja de él. Después
        del reinicio no hay ninguna descarga en curso, así que un plan nuevo sobre
        los mismos objetos puede cogerlo.
        """
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", DEPOSITO, [brazo1])
        dron2 = Dron("dron2", DEPOSITO, [brazo2])
        caja1 = Caja("caja1", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 1)
        objetos: dict[str, list[Any]] = {
            "localizaciones": [DEPOSITO],
            "drones": [dron1, dron2],
            "cajas": [caja1],
            "personas": [],
            "contenidos": [COMIDA],
            "transportadores": [transportador],
        }
        acciones = [
            CogerCaja(dron1, brazo1, caja1, inicio_sim=0, duracion_sim=1),
            PonerCajaEnTransportador(
                dron1,
                brazo1,
                caja1,
                transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                dron1,
                brazo1,
                caja1,
                transportador,
                inicio_sim=2,
                duracion_sim=4,
            ),
        ]
        mundo = Mundo(acciones=acciones, **objetos)

        # A mitad de SacarCajaDeTransportador.
        mundo.avanzar_hasta(4.0)
        mundo.reiniciar()

        coger = [
            CogerTransportador(
                dron2,
                brazo2,
                transportador,
                inicio_sim=0,
                duracion_sim=1,
            ),
        ]
        informe = Mundo(acciones=coger, **objetos).verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIs(transportador.propietario_actual, dron2)

    def test_reiniciar_restaura_todo_el_estado_en_cualquier_instante(self) -> None:
        """Comprueba que ``reiniciar()`` devuelve cada objeto a su estado inicial.

        Un plan usa los nueve tipos de acción, que duran un segundo y empiezan en
        segundos enteros. El plan se ejecuta hasta instantes separados por medio
        segundo, así que unos caen en mitad de una acción y otros en el relevo entre
        dos, y después de cada uno se reinicia. Una segunda versión del plan falla,
        para reiniciar también después de un fallo. Cada objeto que la ejecución
        puede cambiar y cada acción tienen que quedar con todos sus atributos como
        al construir el mundo.
        """
        for falla in (False, True):
            with self.subTest(falla=falla):
                mundo, objetos = self.mundo_con_todas_las_acciones(falla=falla)
                inicial = estado_de(objetos)
                for instante in [*(i / 2 for i in range(22)), math.inf]:
                    mundo.avanzar_hasta(instante)
                    mundo.reiniciar()
                    self.assertEqual(estado_de(objetos), inicial, f"t={instante}")

    @staticmethod
    def mundo_con_todas_las_acciones(*, falla: bool) -> tuple[Mundo, list[object]]:
        """Devuelve un mundo cuyo plan usa los nueve tipos de acción, y sus objetos.

        El dron lleva una caja al transportador, coge otra y el transportador y
        vuela con todo al destino. Allí suelta el transportador, saca la caja y la
        entrega, suelta la otra y vuelve al depósito con el transportador. Si
        ``falla`` es ``True``, el dron intenta soltar la caja que ya entregó, y el
        plan falla en la penúltima acción. Los objetos devueltos son los que una
        ejecución puede cambiar: los del problema, salvo las localizaciones y el
        contenido, y las acciones del plan.
        """
        deposito = Localizacion("deposito")
        destino = Localizacion("destino")
        izquierdo = Brazo("izquierdo")
        derecho = Brazo("derecho")
        dron = Dron("dron1", deposito, [izquierdo, derecho])
        caja1 = Caja("caja1", deposito, COMIDA)
        caja2 = Caja("caja2", deposito, COMIDA)
        persona = Persona("persona1", destino, COMIDA)
        transportador = Transportador("transportador1", deposito, capacidad=2)
        caja_soltada = caja1 if falla else caja2

        acciones: list[Accion] = [
            CogerCaja(dron, izquierdo, caja1, inicio_sim=0),
            PonerCajaEnTransportador(dron, izquierdo, caja1, transportador, 1),
            CogerCaja(dron, izquierdo, caja2, inicio_sim=2),
            CogerTransportador(dron, derecho, transportador, inicio_sim=3),
            Mover(dron, deposito, destino, inicio_sim=4),
            SoltarTransportador(dron, derecho, transportador, inicio_sim=5),
            SacarCajaDeTransportador(dron, derecho, caja1, transportador, 6),
            EntregarCaja(dron, derecho, caja1, persona, inicio_sim=7),
            Soltar(dron, izquierdo, caja_soltada, inicio_sim=8),
            MoverTransportador(dron, izquierdo, transportador, destino, deposito, 9),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, destino],
            drones=[dron],
            cajas=[caja1, caja2],
            personas=[persona],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        objetos: list[object] = [
            dron,
            izquierdo,
            derecho,
            caja1,
            caja2,
            persona,
            transportador,
            *acciones,
        ]
        return mundo, objetos
