"""Pruebas de principio a fin de las acciones con transportadores.

Cada prueba ejecuta un plan corto y comprueba el estado que dejan las fases
``at start`` y ``at end`` de ``CogerTransportador``, ``SoltarTransportador``,
``MoverTransportador``, ``PonerCajaEnTransportador`` y
``SacarCajaDeTransportador``, o el error con que falla el plan cuando incumple una
regla del dominio.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING, Any

from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    MoverTransportador,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    SoltarTransportador,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Transportador,
)

if TYPE_CHECKING:
    from simulador_pddl.simulacion import InformeVerificacion

# Los contenidos y las localizaciones de los problemas de este módulo. Ni un
# contenido ni una localización cambian al ejecutar un plan, así que todas las
# pruebas pueden compartirlos.
COMIDA = Contenido("comida")
MEDICINA = Contenido("medicina")
DEPOSITO = Localizacion("deposito")
LOCALIZACION1 = Localizacion("localizacion1")
LOCALIZACION2 = Localizacion("localizacion2")


class TestIdaYVueltaTransportador(unittest.TestCase):
    """Meter una caja en un transportador y sacarla: la caja entra y sale."""

    def test_la_caja_va_del_dron_al_transportador_y_vuelve(self) -> None:
        """Comprueba que una caja que entra y sale acaba en el brazo."""
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        caja = Caja("caja1", deposito, COMIDA)
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerCaja(dron=dron, brazo=brazo, caja=caja, inicio_sim=0, duracion_sim=1),
            PonerCajaEnTransportador(
                dron=dron,
                brazo=brazo,
                caja=caja,
                transportador=transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                dron=dron,
                brazo=brazo,
                caja=caja,
                transportador=transportador,
                inicio_sim=2,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIs(brazo.caja, caja)
        self.assertNotIn(caja, transportador.cajas_dentro)

    def test_capacidad_del_transportador_respetada_entre_acciones_distintas(
        self,
    ) -> None:
        """Comprueba que un transportador con un solo hueco rechaza una segunda caja."""
        deposito = Localizacion("deposito")
        brazo_izquierdo = Brazo("izquierda")
        brazo_derecho = Brazo("derecha")
        dron = Dron("dron1", deposito, [brazo_izquierdo, brazo_derecho])
        caja_a = Caja("cajaA", deposito, COMIDA)
        caja_b = Caja("cajaB", deposito, MEDICINA)
        # Solo hay sitio para una caja.
        transportador = Transportador("transportador1", deposito, 1)

        acciones = [
            CogerCaja(
                dron=dron,
                brazo=brazo_izquierdo,
                caja=caja_a,
                inicio_sim=0,
                duracion_sim=1,
            ),
            CogerCaja(
                dron=dron,
                brazo=brazo_derecho,
                caja=caja_b,
                inicio_sim=0,
                duracion_sim=1,
            ),
            PonerCajaEnTransportador(
                dron=dron,
                brazo=brazo_izquierdo,
                caja=caja_a,
                transportador=transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            PonerCajaEnTransportador(
                dron=dron,
                brazo=brazo_derecho,
                caja=caja_b,
                transportador=transportador,
                inicio_sim=2.5,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja_a, caja_b],
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[3])
        self.assertEqual(
            informe.error,
            "el transportador transportador1 ha llegado a su capacidad máxima de 1, "
            "contando las cajas que se están metiendo en él o sacando de él",
        )


class TestCajaQueNoEstaEnElBrazoNiEnElTransportador(unittest.TestCase):
    """Meter una caja que el brazo no sujeta y sacar una que no está dentro.

    El error tiene que nombrar esa causa: el brazo vacío o la caja que no está
    en el transportador.
    """

    def setUp(self) -> None:
        """Crea el dron y el transportador en una localización y la caja en otra."""
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", LOCALIZACION1, [self.brazo])
        self.caja = Caja("caja1", LOCALIZACION2, COMIDA)
        self.transportador = Transportador("transportador1", LOCALIZACION1, 4)

    def ejecutar(self, acciones: list[Any]) -> InformeVerificacion:
        """Ejecuta las acciones como un plan y devuelve su informe."""
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[LOCALIZACION1, LOCALIZACION2],
            drones=[self.dron],
            cajas=[self.caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[self.transportador],
        )
        return mundo.verificar()

    def test_meterla_falla_porque_el_brazo_no_la_sujeta(self) -> None:
        """Comprueba que ``PonerCajaEnTransportador`` dice que el brazo está vacío."""
        acciones = [
            PonerCajaEnTransportador(
                self.dron,
                self.brazo,
                self.caja,
                self.transportador,
                inicio_sim=0,
                duracion_sim=1,
            ),
        ]
        informe = self.ejecutar(acciones)

        self.assertEqual(
            informe.error, "el brazo brazo no sujeta la caja caja1, está vacío"
        )
        self.assertFalse(acciones[0].iniciada)

    def test_sacarla_falla_porque_no_esta_en_el_transportador(self) -> None:
        """Comprueba que ``SacarCajaDeTransportador`` dice que la caja no está."""
        acciones = [
            SacarCajaDeTransportador(
                self.dron,
                self.brazo,
                self.caja,
                self.transportador,
                inicio_sim=0,
                duracion_sim=1,
            ),
        ]
        informe = self.ejecutar(acciones)

        self.assertEqual(
            informe.error,
            "la caja caja1 no está en el transportador transportador1",
        )
        self.assertFalse(acciones[0].iniciada)


class TestCogerYSoltarTransportadorSueltos(unittest.TestCase):
    """``CogerTransportador`` y ``SoltarTransportador``, sin moverse entre las dos."""

    def test_el_transportador_sigue_sujeto_hasta_que_termina_soltar(self) -> None:
        """Comprueba que ``SoltarTransportador`` libera el transportador al terminar.

        El dron lo coge y lo suelta sin moverse. A mitad de ``SoltarTransportador``
        sigue sujeto, y al final el transportador y su brazo quedan libres.
        """
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerTransportador(
                dron=dron,
                transportador=transportador,
                brazo=brazo,
                inicio_sim=0,
                duracion_sim=1,
            ),
            SoltarTransportador(
                dron=dron,
                transportador=transportador,
                brazo=brazo,
                inicio_sim=1,
                duracion_sim=2,
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
        )

        # A mitad de SoltarTransportador.
        mundo.avanzar_hasta(2.0)

        self.assertIs(transportador.propietario_actual, dron)
        self.assertIs(brazo.transportador, transportador)

        informe = mundo.avanzar_hasta(math.inf)

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(transportador.propietario_actual)
        self.assertIsNone(brazo.transportador)

    def test_no_se_puede_meter_una_caja_en_un_transportador_que_se_esta_cogiendo(
        self,
    ) -> None:
        """Comprueba que un transportador no acepta cajas desde que empieza a cogerse.

        El segundo dron empieza a meter su caja en el transportador en t=2,
        mientras el primero todavía lo está cogiendo (de t=1 a t=3).
        """
        deposito = Localizacion("deposito")
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", deposito, [brazo1])
        dron2 = Dron("dron2", deposito, [brazo2])
        caja = Caja("caja1", deposito, COMIDA)
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerCaja(dron2, brazo2, caja, inicio_sim=0, duracion_sim=1),
            CogerTransportador(
                dron1, brazo1, transportador, inicio_sim=1, duracion_sim=2
            ),
            PonerCajaEnTransportador(
                dron2, brazo2, caja, transportador, inicio_sim=2, duracion_sim=1
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron1, dron2],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[2])
        self.assertEqual(
            informe.error,
            "la caja caja1 no se puede meter en el transportador transportador1, "
            "lo sujeta el dron dron1 con el brazo brazo1",
        )
        self.assertIs(brazo2.caja, caja)

    def test_no_se_puede_meter_una_caja_en_un_transportador_que_se_esta_soltando(
        self,
    ) -> None:
        """Comprueba que un transportador solo acepta cajas cuando ya se ha soltado.

        El segundo dron empieza a meter su caja en el transportador en t=2,
        mientras el primero todavía lo está soltando (de t=1 a t=3).
        """
        deposito = Localizacion("deposito")
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", deposito, [brazo1])
        dron2 = Dron("dron2", deposito, [brazo2])
        caja = Caja("caja1", deposito, COMIDA)
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerTransportador(
                dron1, brazo1, transportador, inicio_sim=0, duracion_sim=1
            ),
            CogerCaja(dron2, brazo2, caja, inicio_sim=0, duracion_sim=1),
            SoltarTransportador(
                dron1, brazo1, transportador, inicio_sim=1, duracion_sim=2
            ),
            PonerCajaEnTransportador(
                dron2, brazo2, caja, transportador, inicio_sim=2, duracion_sim=1
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron1, dron2],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[3])
        self.assertEqual(
            informe.error,
            "la caja caja1 no se puede meter en el transportador transportador1, "
            "lo sujeta el dron dron1 con el brazo brazo1",
        )
        self.assertIs(brazo2.caja, caja)

    def test_soltar_un_transportador_que_nadie_sujeta_falla_al_empezar(self) -> None:
        """Comprueba que no se puede soltar un transportador que ningún dron sujeta."""
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            SoltarTransportador(
                dron, brazo, transportador, inicio_sim=0, duracion_sim=1
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no puede soltar el transportador transportador1, "
            "ningún dron lo sujeta",
            informe.error or "",
        )
        self.assertFalse(acciones[0].iniciada)

    def test_soltar_un_transportador_de_otro_dron_falla_al_empezar(self) -> None:
        """Comprueba que un dron no puede soltar el transportador que sujeta otro."""
        deposito = Localizacion("deposito")
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", deposito, [brazo1])
        dron2 = Dron("dron2", deposito, [brazo2])
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerTransportador(
                dron2, brazo2, transportador, inicio_sim=0, duracion_sim=1
            ),
            SoltarTransportador(
                dron1, brazo1, transportador, inicio_sim=1, duracion_sim=1
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron1, dron2],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no puede soltar el transportador transportador1, "
            "lo sujeta el dron dron2",
            informe.error or "",
        )
        self.assertFalse(acciones[1].iniciada)
        self.assertIs(transportador.propietario_actual, dron2)

    def test_soltar_con_el_otro_brazo_del_dron_falla_al_empezar(self) -> None:
        """Comprueba que el transportador solo se suelta con el brazo que lo sujeta.

        El dron que lo sujeta es el mismo, así que la comprobación del dron no
        basta: hace falta comprobar también el brazo.
        """
        deposito = Localizacion("deposito")
        izquierdo = Brazo("izquierdo")
        derecho = Brazo("derecho")
        dron = Dron("dron1", deposito, [izquierdo, derecho])
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            CogerTransportador(
                dron, izquierdo, transportador, inicio_sim=0, duracion_sim=1
            ),
            SoltarTransportador(
                dron, derecho, transportador, inicio_sim=1, duracion_sim=1
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "el dron dron1 no puede soltar el transportador transportador1 con el "
            "brazo derecho, está sujeto con el brazo izquierdo",
            informe.error or "",
        )
        self.assertFalse(acciones[1].iniciada)
        self.assertIs(izquierdo.transportador, transportador)
        self.assertIs(transportador.propietario_actual, dron)


class TestMoverTransportadorDePrincipioAFin(unittest.TestCase):
    """``MoverTransportador``: coger, mover y soltar en una sola acción."""

    def test_coger_mover_soltar_ocurre_entero(self) -> None:
        """Comprueba que el dron y el transportador llegan y que este se suelta."""
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            MoverTransportador(
                dron=dron,
                transportador=transportador,
                brazo=brazo,
                origen=deposito,
                destino=localizacion1,
                inicio_sim=0,
                duracion_sim=1,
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
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(dron.localizacion, localizacion1)
        self.assertEqual(transportador.localizacion, localizacion1)
        self.assertIsNone(transportador.propietario_actual)

    def test_origen_incorrecto_falla_al_empezar_sin_coger(self) -> None:
        """Comprueba que falla en ``inicio_sim`` si el dron no está en ``origen``.

        El origen se comprueba antes de coger el transportador, así que la acción
        no llega a empezar: el transportador y el brazo siguen libres, y el dron
        sigue donde estaba.
        """
        deposito = Localizacion("deposito")
        localizacion1 = Localizacion("localizacion1")
        origen_incorrecto = Localizacion("origen-incorrecto")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        transportador = Transportador("transportador1", deposito, 4)

        acciones = [
            MoverTransportador(
                dron=dron,
                transportador=transportador,
                brazo=brazo,
                origen=origen_incorrecto,
                destino=localizacion1,
                inicio_sim=0,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito, localizacion1, origen_incorrecto],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[transportador],
        )
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIn(
            "no está en la localización origen-incorrecto", informe.error or ""
        )
        self.assertFalse(acciones[0].iniciada)
        self.assertIsNone(transportador.propietario_actual)
        self.assertIsNone(brazo.transportador)
        self.assertEqual(dron.localizacion, deposito)


class TestTiemposDePonerCajaEnTransportador(unittest.TestCase):
    """``PonerCajaEnTransportador`` reserva un hueco del transportador al empezar.

    La caja pasa del brazo al transportador al final.
    """

    def setUp(self) -> None:
        """Crea dos drones, dos cajas y un transportador con sitio para una caja."""
        self.brazo1 = Brazo("brazo1")
        self.brazo2 = Brazo("brazo2")
        self.dron1 = Dron("dron1", DEPOSITO, [self.brazo1])
        self.dron2 = Dron("dron2", DEPOSITO, [self.brazo2])
        self.caja1 = Caja("caja1", DEPOSITO, COMIDA)
        self.caja2 = Caja("caja2", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 1)

    def _objetos(self) -> dict[str, list[Any]]:
        """Devuelve los objetos del problema, con su transportador."""
        return {
            "localizaciones": [DEPOSITO, LOCALIZACION1],
            "drones": [self.dron1, self.dron2],
            "cajas": [self.caja1, self.caja2],
            "personas": [],
            "contenidos": [COMIDA],
            "transportadores": [self.transportador],
        }

    def test_la_caja_sigue_en_el_brazo_hasta_que_termina_la_carga(self) -> None:
        """Comprueba que, durante la carga, la caja nunca queda sin quien la sujete."""
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=4,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())

        # A mitad de PonerCajaEnTransportador.
        mundo.avanzar_hasta(3.0)

        self.assertIs(self.brazo1.caja, self.caja1)
        self.assertIs(self.caja1.propietario_actual, self.dron1)
        self.assertEqual(self.transportador.cajas_dentro, [])

        mundo.avanzar_hasta(math.inf)

        self.assertIsNone(self.brazo1.caja)
        self.assertIs(self.caja1.propietario_actual, self.transportador)
        self.assertEqual(self.transportador.cajas_dentro, [self.caja1])

    def test_el_transportador_no_se_puede_llevar_durante_una_carga(self) -> None:
        """Comprueba que el transportador no se mueve mientras se le mete una caja."""
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=4,
            ),
            MoverTransportador(
                self.dron2,
                self.brazo2,
                self.transportador,
                DEPOSITO,
                LOCALIZACION1,
                inicio_sim=2,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[2])
        self.assertEqual(
            informe.error,
            "el transportador transportador1 no se puede coger, "
            "se está metiendo en él la caja caja1",
        )
        self.assertEqual(self.transportador.localizacion, DEPOSITO)
        self.assertIsNone(self.transportador.propietario_actual)
        self.assertIs(self.brazo1.caja, self.caja1)
        self.assertEqual(self.transportador.cajas_dentro, [])

    def test_el_transportador_no_se_puede_llevar_durante_una_descarga(self) -> None:
        """Comprueba que el transportador no se mueve mientras se saca una caja."""
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=2,
                duracion_sim=4,
            ),
            MoverTransportador(
                self.dron2,
                self.brazo2,
                self.transportador,
                DEPOSITO,
                LOCALIZACION1,
                inicio_sim=3,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[3])
        self.assertIn("se está sacando de él la caja caja1", informe.error or "")
        self.assertEqual(self.transportador.localizacion, DEPOSITO)
        self.assertIsNone(self.transportador.propietario_actual)

    def test_segunda_descarga_de_una_caja_nombra_al_dron_que_la_saca(self) -> None:
        """Comprueba que sacar una caja que otro dron ya está sacando nombra a ese dron.

        Una descarga quita la caja de ``cajas_dentro`` al empezar, así que sin una
        comprobación propia el error diría que la caja no está en el transportador.
        """
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=2,
                duracion_sim=4,
            ),
            SacarCajaDeTransportador(
                self.dron2,
                self.brazo2,
                self.caja1,
                self.transportador,
                inicio_sim=3,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[3])
        self.assertIn(
            "la caja caja1 no se puede sacar del transportador transportador1, "
            "el dron dron1 ya la está sacando",
            informe.error or "",
        )
        self.assertIs(self.caja1.propietario_actual, self.dron1)

    def test_segunda_carga_solapada_en_un_transportador_lleno_falla_al_empezar(
        self,
    ) -> None:
        """Comprueba que una carga en curso ya ocupa su hueco del transportador.

        El transportador tiene sitio para una caja. La segunda carga empieza en
        t=2, mientras la primera (de 1 a 4) sigue en curso, así que es la segunda
        la que falla, al empezar, y su caja se queda en su brazo.
        """
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            CogerCaja(
                self.dron2, self.brazo2, self.caja2, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=3,
            ),
            PonerCajaEnTransportador(
                self.dron2,
                self.brazo2,
                self.caja2,
                self.transportador,
                inicio_sim=2,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[3])
        self.assertEqual(
            informe.error,
            "el transportador transportador1 ha llegado a su capacidad máxima de 1, "
            "contando las cajas que se están metiendo en él o sacando de él",
        )
        self.assertEqual(informe.acciones_terminadas, 2)
        self.assertIs(self.brazo2.caja, self.caja2)
        self.assertEqual(self.transportador.cajas_dentro, [])

    def test_el_hueco_vuelve_a_quedar_libre_al_sacar_la_caja(self) -> None:
        """Comprueba que una carga y una descarga no dejan huecos reservados."""
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            CogerCaja(
                self.dron2, self.brazo2, self.caja2, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=2,
                duracion_sim=1,
            ),
            PonerCajaEnTransportador(
                self.dron2,
                self.brazo2,
                self.caja2,
                self.transportador,
                inicio_sim=3,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.transportador.cajas_dentro, [self.caja2])
        self.assertIs(self.brazo1.caja, self.caja1)

    def test_reiniciar_durante_una_carga_libera_el_hueco_reservado(self) -> None:
        """Comprueba que ``reiniciar()`` a mitad de una carga no deja huecos reservados.

        Después del reinicio el transportador se puede coger, y el plan se vuelve a
        ejecutar.
        """
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=4,
            ),
            CogerTransportador(
                self.dron2,
                self.brazo2,
                self.transportador,
                inicio_sim=5,
                duracion_sim=1,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())

        mundo.avanzar_hasta(3.0)
        mundo.reiniciar()

        self.assertIsNone(self.brazo1.caja)
        self.assertEqual(self.caja1.estado, Caja.DISPONIBLE)

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(self.transportador.cajas_dentro, [self.caja1])
        self.assertIs(self.transportador.propietario_actual, self.dron2)

    def test_reiniciar_durante_una_descarga_deja_coger_el_transportador(self) -> None:
        """Comprueba que ``reiniciar()`` a mitad de una descarga libera todo.

        Un transportador no se puede coger mientras se saca una caja de él. Después
        del reinicio no hay ninguna descarga en curso, así que un plan nuevo sobre
        los mismos objetos puede cogerlo.
        """
        acciones = [
            CogerCaja(
                self.dron1, self.brazo1, self.caja1, inicio_sim=0, duracion_sim=1
            ),
            PonerCajaEnTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=1,
                duracion_sim=1,
            ),
            SacarCajaDeTransportador(
                self.dron1,
                self.brazo1,
                self.caja1,
                self.transportador,
                inicio_sim=2,
                duracion_sim=4,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())

        # A mitad de SacarCajaDeTransportador.
        mundo.avanzar_hasta(4.0)
        mundo.reiniciar()

        coger = [
            CogerTransportador(
                self.dron2,
                self.brazo2,
                self.transportador,
                inicio_sim=0,
                duracion_sim=1,
            ),
        ]
        informe = Mundo(acciones=coger, **self._objetos()).verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIs(self.transportador.propietario_actual, self.dron2)


if __name__ == "__main__":
    unittest.main()


class TestExclusividadDeTransportadorEntreDrones(unittest.TestCase):
    """Un transportador solo lo puede sujetar un dron a la vez."""

    def setUp(self) -> None:
        """Crea dos drones y un transportador en la misma localización."""
        self.brazo1 = Brazo("brazo1")
        self.brazo2 = Brazo("brazo2")
        self.dron1 = Dron("dron1", DEPOSITO, [self.brazo1])
        self.dron2 = Dron("dron2", DEPOSITO, [self.brazo2])
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

    def _objetos(self) -> dict[str, list[Any]]:
        """Devuelve los objetos del problema, con su transportador."""
        return {
            "localizaciones": [DEPOSITO, LOCALIZACION1],
            "drones": [self.dron1, self.dron2],
            "cajas": [],
            "personas": [],
            "contenidos": [],
            "transportadores": [self.transportador],
        }

    def test_coger_un_transportador_que_mueve_otro_dron_se_rechaza(self) -> None:
        """Comprueba que un transportador no se puede coger mientras otro dron lo mueve.

        Las acciones de dos drones distintos no se comparan al construir el plan,
        así que el conflicto aparece mientras se ejecuta: ``dron1`` reclama el
        transportador al inicio de su ``MoverTransportador``, y el
        ``CogerTransportador`` de ``dron2`` se rechaza.
        """
        acciones = [
            MoverTransportador(
                dron=self.dron1,
                transportador=self.transportador,
                brazo=self.brazo1,
                origen=DEPOSITO,
                destino=LOCALIZACION1,
                inicio_sim=0,
                duracion_sim=2,
            ),
            CogerTransportador(
                dron=self.dron2,
                transportador=self.transportador,
                brazo=self.brazo2,
                inicio_sim=0.5,
                duracion_sim=0.5,
            ),
        ]
        mundo = Mundo(acciones=acciones, **self._objetos())
        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, acciones[1])
        self.assertEqual(
            informe.error,
            "el transportador transportador1 no se puede coger, "
            "lo sujeta el dron dron1 con el brazo brazo1",
        )
