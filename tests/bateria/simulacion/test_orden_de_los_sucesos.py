"""Pruebas del orden en que se aplican los inicios y los finales de las acciones.

Los sucesos del plan se aplican de instante en instante, en orden temporal, así
que el resultado no depende de la duración del tic. La simulación visual avanza
en cada fotograma, o tic, el tiempo real que ha pasado desde el anterior por la
velocidad elegida, y esa duración cambia de un ordenador a otro. Las primeras
pruebas ejecutan el mismo plan con tics de varias duraciones, desde una más
pequeña que cualquier acción hasta una más larga que el plan entero, y comprueban
que el veredicto, el error, el instante en que se logra un objetivo y el instante
en que termina la ejecución son siempre los mismos.

Las demás son sobre los sucesos de un mismo instante: el orden en que se
escribieron las acciones en el plan no decide el veredicto cuando una descarga y
una carga del mismo transportador empiezan a la vez, y los finales se aplican
antes que los inicios, así que una acción puede empezar en el instante en que
termina otra.
"""

from __future__ import annotations

import unittest

from bateria.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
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
    Persona,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion

# Desde tics más cortos que cualquier acción hasta uno que cubre el plan entero.
VALORES_DT = (0.001, 0.01, 0.1, 1, 10)


class TestVeredictoNoDependeDeDt(unittest.TestCase):
    """El veredicto y los instantes son iguales con cualquier duración del tic.

    Cada plan se ejecuta una vez por cada duración, y cada ejecución necesita
    objetos nuevos, así que los mundos los crean métodos y no ``setUp``.
    """

    def ejecutar_por_tics(self, mundo: Mundo, dt: float) -> InformeVerificacion:
        """Ejecuta el plan avanzando ``dt`` segundos en cada tic y devuelve su informe.

        Avanza ``dt`` segundos cada vez hasta que el plan termina o falla una acción,
        como hace la simulación visual en cada fotograma.
        """
        informe = mundo.avanzar_hasta(0)
        while informe.ejecutable and not informe.completado:
            informe = mundo.avanzar_hasta(informe.instante + dt)
        return informe

    def crear_cadena_corta(self) -> Mundo:
        """Crea un plan de acciones cortas, cada una justo después de la anterior.

        Algunos planificadores reales producen planes con esta forma: cada acción dura
        0.005 y la siguiente empieza 0.01 después, así que un tic de 0.1 abarca
        varias.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        persona = Persona("persona1", LOCALIZACION1, COMIDA)

        acciones = [
            CogerCaja(
                dron=dron, brazo=brazo, caja=caja, inicio_sim=0.01, duracion_sim=0.005
            ),
            Mover(
                dron=dron,
                origen=DEPOSITO,
                destino=LOCALIZACION1,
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
                origen=LOCALIZACION1,
                destino=DEPOSITO,
                inicio_sim=0.04,
                duracion_sim=0.005,
            ),
        ]
        objetivos = [PersonaTieneContenido(persona, COMIDA)]

        return Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA],
            objetivos=objetivos,
        )

    def crear_mover_largo(self) -> Mundo:
        """Crea un plan de un solo ``Mover`` que empieza en t=0 y termina en t=7.

        Con tics de 0.1, el último acaba en t=7.1: por el redondeo, setenta
        sumas se quedan justo por debajo de 7 y hace falta una más.
        """
        dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])

        acciones = [
            Mover(
                dron=dron,
                origen=DEPOSITO,
                destino=LOCALIZACION1,
                inicio_sim=0,
                duracion_sim=7,
            ),
        ]

        return Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
        )

    def crear_carrera_por_transportador(self) -> Mundo:
        """Crea un plan en el que una caja se saca de un transportador demasiado pronto.

        ``dron1`` mete ``caja1`` en el transportador entre t=0.25 y t=0.35, y
        ``dron2`` intenta sacarla en t=0.32, cuando todavía no está dentro. Con tics
        de 0.1, los dos instantes caen en el mismo tic (0.3, 0.4].
        """
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", DEPOSITO, [brazo1])
        dron2 = Dron("dron2", DEPOSITO, [brazo2])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 4)

        acciones = [
            CogerCaja(
                dron=dron1, brazo=brazo1, caja=caja, inicio_sim=0, duracion_sim=0.05
            ),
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
            localizaciones=[DEPOSITO],
            drones=[dron1, dron2],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )

    def test_acciones_cortas_encadenadas_son_validas_con_cualquier_dt(self) -> None:
        """Comprueba que una cadena de acciones cortas es válida con cada ``dt``.

        Con el tic más corto, cada inicio y cada final caen en un tic distinto. Con el
        de 0.01, el final de cada acción cae en el mismo tic que el inicio de la
        siguiente. Con los demás, el plan entero cabe en un solo tic. En los tres casos
        cada acción encuentra aplicado el final de la anterior.
        """
        for dt in VALORES_DT:
            with self.subTest(dt=dt):
                informe = self.ejecutar_por_tics(self.crear_cadena_corta(), dt)

                self.assertEqual(
                    informe.veredicto, InformeVerificacion.VALIDO, informe.error
                )

    def test_un_final_no_se_adelanta_a_un_inicio_anterior_del_mismo_tic(self) -> None:
        """Comprueba que los sucesos de un tic se aplican en orden temporal.

        ``PonerCajaEnTransportador`` va de t=0.25 a t=0.35 y
        ``SacarCajaDeTransportador``, de t=0.32 a t=0.37: la descarga empieza antes
        de que termine la carga. Con tics de 0.1, el inicio de la descarga (t=0.32) y
        el final de la carga (t=0.35) caen en el mismo tic. Los finales se aplican
        antes que los inicios solo cuando coinciden en el mismo instante. Si se
        hiciera lo mismo con todos los sucesos de un tic, la caja ya estaría dentro
        al empezar a sacarla y el plan parecería ejecutable solo con ese tic. El
        inicio es anterior, así que la caja todavía no está en el transportador y el
        plan es ``"NO EJECUTABLE"`` con cualquier ``dt``.
        """
        for dt in VALORES_DT:
            with self.subTest(dt=dt):
                informe = self.ejecutar_por_tics(
                    self.crear_carrera_por_transportador(), dt
                )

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
            informe = self.ejecutar_por_tics(self.crear_cadena_corta(), dt)
            tiempos_logrados.add(informe.estados_objetivos[0].logrado_en)

        # EntregarCaja empieza en t=0.03 y dura 0.005.
        self.assertEqual(tiempos_logrados, {0.03 + 0.005})

    def test_la_ejecucion_termina_en_el_ultimo_suceso_con_cualquier_dt(self) -> None:
        """Comprueba que la ejecución termina en el final del plan con cada ``dt``.

        El informe es del instante del último suceso, no del final del último tic.
        """
        for dt in VALORES_DT:
            with self.subTest(dt=dt):
                informe = self.ejecutar_por_tics(self.crear_mover_largo(), dt)

                self.assertEqual(informe.instante, 7)


class TestInicioSimultaneoDeDescargaYCarga(unittest.TestCase):
    """El orden en que se escribe el plan no decide si una carga cabe.

    Una descarga y una carga del mismo transportador empiezan en el mismo instante.
    El veredicto tiene que ser el mismo con cualquiera de las dos escrita antes.
    """

    def ejecutar(
        self, *, capacidad: int, descarga_primero: bool
    ) -> InformeVerificacion:
        """Ejecuta un plan con una descarga y una carga, y devuelve su informe.

        De t=0 a t=2, ``dron1`` coge ``caja1`` y la mete en el transportador, y
        ``dron2`` coge ``caja2``. En t=3 empiezan a la vez la descarga, con la que
        ``dron1`` saca ``caja1``, y la carga, con la que ``dron2`` mete ``caja2``.

        Args:
            capacidad: La del transportador.
            descarga_primero: Si en la lista del plan va antes la descarga o la carga.
        """
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", DEPOSITO, [brazo1])
        dron2 = Dron("dron2", DEPOSITO, [brazo2])
        caja1 = Caja("caja1", DEPOSITO, COMIDA)
        caja2 = Caja("caja2", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, capacidad)

        descarga = SacarCajaDeTransportador(dron1, brazo1, caja1, transportador, 3, 1)
        carga = PonerCajaEnTransportador(dron2, brazo2, caja2, transportador, 3, 1)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron1, brazo1, caja1, 0, 1),
                PonerCajaEnTransportador(dron1, brazo1, caja1, transportador, 1, 1),
                CogerCaja(dron2, brazo2, caja2, 0, 1),
                *([descarga, carga] if descarga_primero else [carga, descarga]),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron1, dron2],
            cajas=[caja1, caja2],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        return mundo.verificar()

    def test_con_el_transportador_lleno_la_carga_falla_en_los_dos_ordenes(
        self,
    ) -> None:
        """Comprueba que la carga no cabe, escrita antes o después de la descarga.

        El transportador tiene un solo hueco. La caja que se saca lo ocupa hasta que
        termina la descarga, así que la otra no cabe: da igual cuál de las dos
        acciones se aplique primero.
        """
        for descarga_primero in (True, False):
            with self.subTest(descarga_primero=descarga_primero):
                informe = self.ejecutar(capacidad=1, descarga_primero=descarga_primero)

                self.assertFalse(informe.ejecutable)
                self.assertIsInstance(informe.accion_fallida, PonerCajaEnTransportador)
                self.assertEqual(
                    informe.error,
                    "el transportador transportador1 ha llegado a su capacidad "
                    "máxima de 1, contando las cajas que se están metiendo en él o "
                    "sacando de él",
                )

    def test_con_hueco_para_las_dos_cajas_se_permite_en_los_dos_ordenes(
        self,
    ) -> None:
        """Comprueba que sacar una caja y meter otra a la vez no se rechaza sin motivo.

        Con dos huecos caben la caja que se saca, que ocupa el suyo hasta el final,
        y la que se mete. El plan funciona con cualquiera de las dos escrita antes.
        """
        for descarga_primero in (True, False):
            with self.subTest(descarga_primero=descarga_primero):
                informe = self.ejecutar(capacidad=2, descarga_primero=descarga_primero)

                self.assertTrue(informe.ejecutable, informe.error)


class TestFinalesAntesQueInicios(unittest.TestCase):
    """En un mismo instante, los finales se aplican antes que los inicios.

    Por eso una acción puede empezar en el instante en que termina otra y usar lo
    que esa deja libre: una caja o un hueco de un transportador.
    """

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

    def test_un_final_calculado_con_decimales_no_impide_el_relevo(self) -> None:
        """Comprueba que el error de una suma en coma flotante no rompe un relevo.

        El dron coge la caja de t=0.1 a t=0.3 y empieza a soltarla en t=0.3. El
        final de la primera acción es la suma 0.1 + 0.2, que en coma flotante
        da 0.30000000000000004: sin tolerancia, la segunda empezaría antes de
        que terminara la primera y el plan no sería ejecutable.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, inicio_sim=0.1, duracion_sim=0.2),
                Soltar(dron, brazo, caja, inicio_sim=0.3, duracion_sim=1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertIsNone(brazo.caja)

    def test_un_solapamiento_de_una_milesima_sigue_siendo_un_error(self) -> None:
        """Comprueba que la tolerancia de los finales no esconde un solapamiento.

        El dron coge la caja de t=0.1 a t=0.3 y empieza a soltarla en t=0.299,
        una milésima antes, que es la precisión con que escribe los instantes un
        planificador temporal. El plan no es ejecutable.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        soltar = Soltar(dron, brazo, caja, inicio_sim=0.299, duracion_sim=1)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, inicio_sim=0.1, duracion_sim=0.2),
                soltar,
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )

        informe = mundo.verificar()

        self.assertFalse(informe.ejecutable)
        self.assertIs(informe.accion_fallida, soltar)

    def test_la_carga_cabe_si_empieza_cuando_termina_la_descarga(self) -> None:
        """Comprueba que el hueco queda libre en el instante en que acaba la descarga.

        El transportador tiene un solo hueco. ``dron1`` saca ``caja1`` de t=3 a
        t=4 y ``dron2`` empieza a meter ``caja2`` en t=4. En el plan, la carga está
        escrita antes que la descarga: aun así se aplica después, porque en un mismo
        instante los finales van primero.
        """
        brazo1 = Brazo("brazo1")
        brazo2 = Brazo("brazo2")
        dron1 = Dron("dron1", DEPOSITO, [brazo1])
        dron2 = Dron("dron2", DEPOSITO, [brazo2])
        caja1 = Caja("caja1", DEPOSITO, COMIDA)
        caja2 = Caja("caja2", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 1)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron1, brazo1, caja1, 0, 1),
                PonerCajaEnTransportador(dron1, brazo1, caja1, transportador, 1, 1),
                CogerCaja(dron2, brazo2, caja2, 0, 1),
                PonerCajaEnTransportador(dron2, brazo2, caja2, transportador, 4, 1),
                SacarCajaDeTransportador(dron1, brazo1, caja1, transportador, 3, 1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron1, dron2],
            cajas=[caja1, caja2],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )

        informe = mundo.verificar()

        self.assertTrue(informe.ejecutable, informe.error)
        self.assertEqual(transportador.cajas_dentro, [caja2])
        self.assertIs(brazo1.caja, caja1)
