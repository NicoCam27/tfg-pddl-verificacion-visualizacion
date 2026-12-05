"""Pruebas del orden en que se aplican los inicios y los finales de las acciones.

Los sucesos del plan se aplican de instante en instante, en orden temporal, así
que el resultado no depende de la duración del tic. La simulación visual avanza
en cada fotograma, o tic, el tiempo real que ha pasado desde el anterior por la
velocidad elegida, y esa duración cambia de un ordenador a otro. Las primeras
pruebas ejecutan el mismo plan con tics de varias duraciones, desde una más
pequeña que cualquier acción hasta una más larga que el plan entero, y comprueban
que el veredicto, el error, el instante en que se logra un objetivo y el instante
en que termina la ejecución son siempre los mismos.

Las demás comprueban que el orden del plan no decide el veredicto cuando una
descarga y una carga del mismo transportador empiezan en el mismo instante.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
)
from simulador_pddl.acciones import (
    CogerCaja,
    EntregarCaja,
    Mover,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetivos import PersonaTieneContenido
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion

if TYPE_CHECKING:
    from simulador_pddl.acciones import Accion


# Desde tics más cortos que cualquier acción hasta uno que cubre el plan entero.
VALORES_DT = (0.001, 0.01, 0.1, 1, 10)


def ejecutar_por_tics(mundo: Mundo, dt: float) -> InformeVerificacion:
    """Ejecuta el plan avanzando ``dt`` segundos en cada tic y devuelve su informe.

    Avanza ``dt`` segundos cada vez hasta que el plan termina o falla una acción,
    como hace la simulación visual en cada fotograma.
    """
    simulacion = mundo._simulacion
    while not simulacion._terminada and not simulacion._tiene_error:
        simulacion._avanzar_hasta(simulacion._tiempo_simulacion + dt)
    return mundo._simulacion._crear_informe()


# Cada ejecución necesita objetos nuevos: la simulación trabaja sobre las mismas
# instancias, así que reutilizarlos haría que cada ejecución empezara donde
# terminó la anterior.
def crear_cadena_corta() -> Mundo:
    """Crea un plan de acciones cortas, cada una justo después de la anterior.

    Algunos planificadores reales producen planes con esta forma: cada acción dura
    0.005 y la siguiente empieza 0.01 después, así que un tic de 0.1 abarca
    varias.
    """
    deposito = Localizacion("deposito")
    localizacion1 = Localizacion("localizacion1")
    brazo = Brazo("brazo")
    dron = Dron("dron1", deposito, [brazo])
    caja = Caja("caja1", deposito, COMIDA)
    persona = Persona("persona1", localizacion1, COMIDA)

    acciones = [
        CogerCaja(
            dron=dron, brazo=brazo, caja=caja, inicio_sim=0.01, duracion_sim=0.005
        ),
        Mover(
            dron=dron,
            origen=deposito,
            destino=localizacion1,
            inicio_sim=0.02,
            duracion_sim=0.005,
        ),
        EntregarCaja(
            dron=dron,
            brazo=brazo,
            caja=caja,
            persona=persona,
            inicio_sim=0.03,
            duracion_sim=0.005,
        ),
        Mover(
            dron=dron,
            origen=localizacion1,
            destino=deposito,
            inicio_sim=0.04,
            duracion_sim=0.005,
        ),
    ]
    objetivos = [PersonaTieneContenido(persona, COMIDA)]

    return Mundo(
        acciones=acciones,
        localizaciones=[deposito, localizacion1],
        drones=[dron],
        cajas=[caja],
        personas=[persona],
        contenidos=[COMIDA],
        objetivos=objetivos,
    )


def crear_mover_largo() -> Mundo:
    """Crea un plan de un solo ``Mover`` que empieza en t=0 y termina en t=7.

    Con tics de 0.1, el último acaba en t=7.1: por el redondeo, setenta
    sumas se quedan justo por debajo de 7 y hace falta una más.
    """
    deposito = Localizacion("deposito")
    localizacion1 = Localizacion("localizacion1")
    dron = Dron("dron1", deposito, [Brazo("brazo")])

    acciones = [
        Mover(
            dron=dron,
            origen=deposito,
            destino=localizacion1,
            inicio_sim=0,
            duracion_sim=7,
        ),
    ]

    return Mundo(
        acciones=acciones,
        localizaciones=[deposito, localizacion1],
        drones=[dron],
        cajas=[],
        personas=[],
        contenidos=[],
    )


def crear_carrera_por_transportador() -> Mundo:
    """Crea un plan en el que una caja se saca de un transportador demasiado pronto.

    ``dron1`` mete ``caja1`` en el transportador entre t=0.25 y t=0.35, y
    ``dron2`` intenta sacarla en t=0.32, cuando todavía no está dentro. Con tics
    de 0.1, los dos instantes caen en el mismo tic (0.3, 0.4].
    """
    deposito = Localizacion("deposito")
    brazo1 = Brazo("brazo1")
    brazo2 = Brazo("brazo2")
    dron1 = Dron("dron1", deposito, [brazo1])
    dron2 = Dron("dron2", deposito, [brazo2])
    caja = Caja("caja1", deposito, COMIDA)
    transportador = Transportador("transportador1", deposito, 4)

    acciones = [
        CogerCaja(dron=dron1, brazo=brazo1, caja=caja, inicio_sim=0, duracion_sim=0.05),
        PonerCajaEnTransportador(
            dron=dron1,
            brazo=brazo1,
            caja=caja,
            transportador=transportador,
            inicio_sim=0.25,
            duracion_sim=0.1,
        ),
        SacarCajaDeTransportador(
            dron=dron2,
            brazo=brazo2,
            caja=caja,
            transportador=transportador,
            inicio_sim=0.32,
            duracion_sim=0.05,
        ),
    ]

    return Mundo(
        acciones=acciones,
        localizaciones=[deposito],
        drones=[dron1, dron2],
        cajas=[caja],
        personas=[],
        contenidos=[COMIDA],
        transportadores=[transportador],
    )


class TestVeredictoNoDependeDeDt(unittest.TestCase):
    """El veredicto y los instantes son iguales con cualquier duración del tic."""

    def test_acciones_cortas_encadenadas_son_validas_con_cualquier_dt(self) -> None:
        """Comprueba que una cadena de acciones cortas es válida con cada ``dt``.

        Cada acción necesita que se haya aplicado el final de la anterior, aunque
        las dos caigan en el mismo tic.
        """
        for dt in VALORES_DT:
            with self.subTest(dt=dt):
                informe = ejecutar_por_tics(crear_cadena_corta(), dt)

                self.assertEqual(
                    informe.veredicto, InformeVerificacion.VALIDO, informe.error
                )

    def test_un_final_no_se_adelanta_a_un_inicio_anterior_del_mismo_tic(self) -> None:
        """Comprueba que los sucesos de un tic se aplican en orden temporal.

        ``SacarCajaDeTransportador`` empieza en t=0.32 y ``PonerCajaEnTransportador``
        termina en t=0.35. Con tics de 0.1, los dos caen en el mismo tic. Los
        finales se aplican antes que los inicios solo cuando coinciden en el mismo
        instante. Si se hiciera lo mismo con todos los sucesos de un tic, la caja
        ya estaría dentro al empezar a sacarla y el plan parecería ejecutable solo
        con ese tic. El inicio es anterior, así que la caja todavía no está en el
        transportador y el plan es ``"NO EJECUTABLE"`` con cualquier ``dt``.
        """
        for dt in VALORES_DT:
            with self.subTest(dt=dt):
                informe = ejecutar_por_tics(crear_carrera_por_transportador(), dt)

                self.assertEqual(informe.veredicto, InformeVerificacion.NO_EJECUTABLE)
                self.assertEqual(
                    informe.error,
                    "la caja caja1 no se puede sacar del transportador "
                    "transportador1, el dron dron1 todavía la está metiendo",
                )

    def test_instante_en_que_se_logra_un_objetivo_no_depende_de_dt(self) -> None:
        """Comprueba que un objetivo se logra en el mismo instante con cualquier ``dt``.

        Los objetivos se anotan en el instante exacto del suceso que los logra, no
        al final del tic en el que cae: aquí, el final de ``EntregarCaja``.
        """
        tiempos_logrados = set()
        for dt in VALORES_DT:
            informe = ejecutar_por_tics(crear_cadena_corta(), dt)
            tiempos_logrados.add(informe.estados_objetivos[0].logrado_en)

        # EntregarCaja empieza en t=0.03 y dura 0.005.
        self.assertEqual(tiempos_logrados, {0.03 + 0.005})

    def test_la_ejecucion_termina_en_el_ultimo_suceso_con_cualquier_dt(self) -> None:
        """Comprueba que la ejecución termina en el final del plan con cada ``dt``.

        El reloj se queda en el instante del último suceso, no en el final del
        último tic.
        """
        for dt in VALORES_DT:
            with self.subTest(dt=dt):
                mundo = crear_mover_largo()
                ejecutar_por_tics(mundo, dt)

                self.assertEqual(mundo._simulacion._tiempo_simulacion, 7)


class TestInicioSimultaneoDeDescargaYCarga(unittest.TestCase):
    """El orden del plan no decide si una carga cabe en un transportador."""

    def _ejecutar(
        self,
        *,
        capacidad: int,
        descargas_primero: bool = True,
        inicio_cargas: float = 3,
        descargas: int = 3,
    ) -> InformeVerificacion:
        """Ejecuta un plan con tres drones y un transportador, y devuelve su informe.

        Cada dron tiene dos brazos, ``a`` y ``b``. El plan tiene tres partes:

        1. De t=0 a t=2, cada dron coge una caja con el brazo ``a`` y la mete en
           el transportador, que queda con tres cajas.
        2. De t=2 a t=3, cada dron coge otra caja con el brazo ``b``.
        3. En t=3 empiezan ``descargas`` acciones que sacan del transportador las
           cajas de la parte 1, y en ``inicio_cargas`` empiezan tres acciones
           que meten en él las cajas de la parte 2.

        ``capacidad`` es la del transportador, y ``descargas_primero`` decide si en
        la lista del plan van antes las descargas o las cargas.
        """
        deposito = Localizacion("deposito")
        brazos_a = [Brazo(f"a{i}") for i in range(3)]
        brazos_b = [Brazo(f"b{i}") for i in range(3)]
        drones = [
            Dron(f"dron{i}", deposito, [brazos_a[i], brazos_b[i]]) for i in range(3)
        ]
        cajas = [Caja(f"caja{i + 1}", deposito, COMIDA) for i in range(6)]
        transportador = Transportador("transportador1", deposito, capacidad)

        acciones: list[Accion] = []
        for i in range(3):
            acciones.append(CogerCaja(drones[i], brazos_a[i], cajas[i], inicio_sim=0))
            acciones.append(
                PonerCajaEnTransportador(
                    drones[i], brazos_a[i], cajas[i], transportador, inicio_sim=1
                )
            )
            acciones.append(
                CogerCaja(drones[i], brazos_b[i], cajas[i + 3], inicio_sim=2)
            )
        sacar: list[Accion] = [
            SacarCajaDeTransportador(
                drones[i], brazos_a[i], cajas[i], transportador, inicio_sim=3
            )
            for i in range(descargas)
        ]
        meter: list[Accion] = [
            PonerCajaEnTransportador(
                drones[i],
                brazos_b[i],
                cajas[i + 3],
                transportador,
                inicio_sim=inicio_cargas,
            )
            for i in range(3)
        ]
        acciones += sacar + meter if descargas_primero else meter + sacar

        mundo = Mundo(
            acciones=acciones,
            localizaciones=[deposito],
            drones=drones,
            cajas=cajas,
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        return mundo.verificar()

    def test_descargar_y_cargar_a_la_vez_un_transportador_lleno_falla_siempre(
        self,
    ) -> None:
        """Comprueba que el plan falla igual con las descargas antes o después.

        El transportador está lleno, y una caja que se está sacando ocupa su hueco
        hasta que termina la descarga: las cargas no caben, escritas antes o después
        de las descargas.
        """
        errores = []
        for descargas_primero in (True, False):
            with self.subTest(descargas_primero=descargas_primero):
                informe = self._ejecutar(
                    capacidad=3, descargas_primero=descargas_primero
                )
                self.assertFalse(informe.ejecutable)
                self.assertIsInstance(informe.accion_fallida, PonerCajaEnTransportador)
                self.assertEqual(
                    informe.error,
                    "el transportador transportador1 ha llegado a su capacidad "
                    "máxima de 3, contando las cajas que se están metiendo en él o "
                    "sacando de él",
                )
                errores.append(informe.error)
        self.assertEqual(errores[0], errores[1])

    def test_descargar_y_cargar_a_la_vez_con_sitio_se_permite(self) -> None:
        """Comprueba que, si las cargas caben sin las descargas, el plan funciona."""
        for descargas_primero in (True, False):
            with self.subTest(descargas_primero=descargas_primero):
                informe = self._ejecutar(
                    capacidad=6, descargas_primero=descargas_primero
                )
                self.assertTrue(informe.ejecutable, informe.error)

    def test_cargas_simultaneas_se_permiten(self) -> None:
        """Comprueba que varias cargas en el mismo instante no se rechazan."""
        informe = self._ejecutar(capacidad=6, descargas=0)
        self.assertTrue(informe.ejecutable, informe.error)

    def test_relevo_de_descarga_a_carga_se_permite(self) -> None:
        """Comprueba que una carga puede empezar cuando termina la descarga.

        Las descargas terminan en t=4 y las cargas empiezan en t=4: los finales se
        aplican antes que los inicios, así que los huecos ya están libres.
        Las cargas van antes en el plan, para que el orden del plan no baste.
        """
        informe = self._ejecutar(capacidad=3, descargas_primero=False, inicio_cargas=4)
        self.assertTrue(informe.ejecutable, informe.error)

    def test_una_carga_no_usa_el_hueco_de_una_caja_que_se_esta_sacando(
        self,
    ) -> None:
        """Comprueba que el hueco de una descarga no queda libre hasta que termina.

        Las descargas van de t=3 a t=4 y las cargas empiezan en t=3.5, con el
        transportador lleno: las cajas que se están sacando siguen ocupando sus
        huecos, así que las cargas no caben.
        """
        informe = self._ejecutar(capacidad=3, inicio_cargas=3.5)
        self.assertFalse(informe.ejecutable)
        self.assertIsInstance(informe.accion_fallida, PonerCajaEnTransportador)
        self.assertEqual(
            informe.error,
            "el transportador transportador1 ha llegado a su capacidad "
            "máxima de 3, contando las cajas que se están metiendo en él o "
            "sacando de él",
        )


class TestRelevoEnElMismoInstante(unittest.TestCase):
    """Una acción puede empezar en el instante en que termina otra."""

    def test_una_accion_puede_empezar_en_el_instante_en_que_acaba_otra(self) -> None:
        """Comprueba que los finales de un instante se aplican antes que sus inicios.

        ``dron1`` coge la caja de t=2 a t=2.5 y la suelta de t=2.5 a t=2.7, y
        ``dron2`` empieza a cogerla en t=2.7: cada acción empieza en el instante
        exacto en que termina la anterior. Es el caso más común en los planes de un
        planificador real (ver ``Simulacion._aplicar_suceso()``).
        """
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", DEPOSITO, [brazo1])
        dron2 = Dron("dron2", DEPOSITO, [brazo2])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron1, brazo1, caja, inicio_sim=2, duracion_sim=0.5),
                Soltar(dron1, brazo1, caja, inicio_sim=2.5, duracion_sim=0.2),
                CogerCaja(dron2, brazo2, caja, inicio_sim=2.7, duracion_sim=0.9),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron1, dron2],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(brazo1.caja)
        self.assertIs(brazo2.caja, caja)
        self.assertIs(caja.propietario_actual, dron2)
