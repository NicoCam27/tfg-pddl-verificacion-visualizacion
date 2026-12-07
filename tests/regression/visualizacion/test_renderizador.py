"""Pruebas del ``Renderizador``: el mundo, las ayudas y el tamaño de la ventana.

Son las únicas pruebas que llegan al código de dibujo, así que un error que solo
aparece al dibujar un fotograma se encuentra aquí.
"""

from __future__ import annotations

import itertools
import math
from typing import TYPE_CHECKING, Any
from unittest import mock

import pygame

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    MEDICINA,
)
from regression.visualizacion.escenario_visual import (
    TAMANO_VENTANA,
    EscenarioDeDibujo,
)
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    CogerTransportador,
    Dron,
    Localizacion,
    Mover,
    MoverTransportador,
    Mundo,
    Persona,
    PonerCajaEnTransportador,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion
from simulador_pddl.visualizacion import renderizador
from simulador_pddl.visualizacion.colores import _COLOR_DRON, _COLOR_TRANSPORTADOR
from simulador_pddl.visualizacion.panel_control import (
    PanelControl,
)
from simulador_pddl.visualizacion.panel_lateral import (
    PanelLateral,
)
from simulador_pddl.visualizacion.renderizador import _COLOR_LOCALIZACION, Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ANCHO_MINIMO,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from simulador_pddl import Accion
    from simulador_pddl.visualizacion.renderizador import _LineaAyuda


# Un nombre que no cabe en el círculo de una localización.
NOMBRE_LARGO = "deposito_central_de_la_ciudad_norte_y_alrededores"


class EscenarioDeObjeto(EscenarioDeDibujo):
    """Base de las pruebas de un tipo de objeto: mundos pequeños, hechos a medida.

    No tiene pruebas propias.
    """

    def mundo_con(self, **listas: Any) -> Mundo:
        """Crea un mundo con las listas dadas y las demás vacías.

        Los contenidos son siempre la comida y la medicina.
        """
        argumentos: dict[str, Any] = {
            "acciones": [],
            "localizaciones": [],
            "drones": [],
            "cajas": [],
            "personas": [],
            "contenidos": [COMIDA, MEDICINA],
            **listas,
        }
        return Mundo(**argumentos)


class TestDibujoDeLocalizaciones(EscenarioDeObjeto):
    """Cada localización se dibuja como un círculo con su nombre."""

    def test_sin_localizaciones_no_se_dibuja_ninguna(self) -> None:
        """Comprueba que un problema sin localizaciones no dibuja nada."""
        dibujo = self.dibujar_mundo(self.mundo_con())

        self.assertEqual(dibujo.circulos, [])
        self.assertEqual(dibujo.rectangulos, [])
        self.assertEqual(dibujo.textos, [])

    def test_se_dibuja_un_circulo_por_cada_localizacion(self) -> None:
        """Comprueba que todas las localizaciones del problema se dibujan.

        Cinco localizaciones dan cinco círculos del mismo radio, cada uno con su
        nombre, dentro de la zona del mundo y sin solaparse.
        """
        localizaciones = [Localizacion(f"localizacion{i}") for i in range(5)]

        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=localizaciones))

        circulos = dibujo.circulos_de(_COLOR_LOCALIZACION)
        radio = self.renderizador._radio_localizacion
        self.assertEqual(len(circulos), 5)
        self.assertEqual([radio_circulo for _, radio_circulo in circulos], [radio] * 5)
        self.assertEqual(dibujo.textos, [f"localizacion{i}" for i in range(5)])
        centros = [centro for centro, _ in circulos]
        for x, y in centros:
            self.assertTrue(radio <= x <= self.renderizador._ancho_mundo - radio)
            self.assertTrue(radio <= y <= self.renderizador._alto_mundo - radio)
        # Cada localización con cada una de las que van después de ella.
        for i in range(len(centros)):
            for j in range(i + 1, len(centros)):
                self.assertGreaterEqual(math.dist(centros[i], centros[j]), 2 * radio)

    def test_un_nombre_corto_se_dibuja_entero(self) -> None:
        """Comprueba que el nombre de una localización que cabe no se cambia."""
        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=[DEPOSITO]))

        self.assertEqual(dibujo.textos, ["deposito"])

    def test_un_nombre_largo_se_acorta_al_circulo(self) -> None:
        """Comprueba que un nombre más ancho que el círculo se acorta y cabe en él.

        El nombre acortado termina en ``"..."`` y empieza como el nombre entero. Deja
        un margen a cada lado, para no tocar el borde del círculo.
        """
        localizacion = Localizacion(NOMBRE_LARGO)

        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=[localizacion]))

        (nombre,) = dibujo.textos
        self.assertTrue(nombre.endswith("..."))
        self.assertTrue(NOMBRE_LARGO.startswith(nombre.removesuffix("...")))
        # El diámetro menos una décima del radio a cada lado.
        self.assertLessEqual(
            self.renderizador._fuente.size(nombre)[0],
            int(1.8 * self.renderizador._radio_localizacion),
        )


class TestDibujoDeDrones(EscenarioDeObjeto):
    """Cada dron se dibuja como un círculo con su nombre, donde está en ese instante.

    El dron va del depósito a ``localizacion1`` de t=2 a t=6.
    """

    def setUp(self) -> None:
        """Crea un dron con un movimiento y su mundo."""
        super().setUp()
        self.dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.mundo_del_dron = self.mundo_con(
            acciones=[Mover(self.dron, DEPOSITO, LOCALIZACION1, 2, 4)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
        )

    def dron_dibujado_en(self, instante: float) -> tuple[float, float]:
        """Avanza hasta ``instante``, dibuja el mundo y devuelve el centro del dron.

        Comprueba de paso que se dibuja un solo dron, con su radio.
        """
        self.mundo_del_dron.avanzar_hasta(instante)
        dibujo = self.dibujar_mundo(self.mundo_del_dron)
        ((centro, radio),) = dibujo.circulos_de(_COLOR_DRON)
        self.assertEqual(radio, self.renderizador._radio_dron)
        return centro

    def punto_del_recorrido(self, parte: float) -> tuple[int, int]:
        """Devuelve el punto que está a esa parte del camino del dron.

        ``parte`` va de 0, el centro del depósito, a 1, el de ``localizacion1``.
        """
        x0, y0 = self.renderizador._posiciones_localizaciones[DEPOSITO]
        x1, y1 = self.renderizador._posiciones_localizaciones[LOCALIZACION1]
        return (int(x0 + (x1 - x0) * parte), int(y0 + (y1 - y0) * parte))

    def test_un_dron_parado_se_dibuja_en_su_localizacion(self) -> None:
        """Comprueba que el dron está en el centro de su localización, con su nombre."""
        dibujo = self.dibujar_mundo(self.mundo_del_dron)

        ((centro, _),) = dibujo.circulos_de(_COLOR_DRON)
        self.assertEqual(centro, self.punto_del_recorrido(0))
        self.assertIn("dron1", dibujo.textos)

    def test_al_empezar_a_moverse_sigue_en_el_origen(self) -> None:
        """Comprueba que el dron sigue en el origen cuando empieza ``Mover``."""
        centro = self.dron_dibujado_en(2)

        self.assertEqual(centro, self.punto_del_recorrido(0))

    def test_a_mitad_de_un_movimiento_se_dibuja_entre_el_origen_y_el_destino(
        self,
    ) -> None:
        """Comprueba que el dron avanza por el camino al ritmo de la acción.

        A un cuarto, a la mitad y a tres cuartos de la duración de ``Mover`` está a
        esa misma parte del camino. Su localización sigue siendo el depósito, porque
        ``Mover`` lo cambia de sitio al terminar.
        """
        for instante, parte in ((3, 0.25), (4, 0.5), (5, 0.75)):
            with self.subTest(instante=instante):
                centro = self.dron_dibujado_en(instante)

                self.assertEqual(centro, self.punto_del_recorrido(parte))
                self.assertEqual(self.dron.localizacion, DEPOSITO)

    def test_al_terminar_el_movimiento_se_dibuja_en_el_destino(self) -> None:
        """Comprueba que el dron queda en el centro de su destino."""
        centro = self.dron_dibujado_en(6)

        self.assertEqual(centro, self.punto_del_recorrido(1))
        self.assertEqual(self.dron.localizacion, LOCALIZACION1)

    def test_con_mover_transportador_se_dibuja_igual(self) -> None:
        """Comprueba que ``MoverTransportador`` también mueve el dron por el camino.

        El transportador se dibuja con él, colgando debajo, y no en el depósito.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        transportador = Transportador("transportador1", DEPOSITO, 2)
        mundo = self.mundo_con(
            acciones=[
                MoverTransportador(
                    dron, brazo, transportador, DEPOSITO, LOCALIZACION1, 2, 4
                )
            ],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            transportadores=[transportador],
        )
        mundo.avanzar_hasta(4)

        dibujo = self.dibujar_mundo(mundo)

        ((centro, radio),) = dibujo.circulos_de(_COLOR_DRON)
        (rectangulo,) = dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)
        self.assertEqual(centro, self.punto_del_recorrido(0.5))
        self.assertEqual(rectangulo.centerx, centro[0])
        self.assertGreater(rectangulo.centery, centro[1] + radio)


class TestDibujoDelMundo(EscenarioDeDibujo):
    """El renderizador dibuja el mundo en cada instante del plan."""

    def test_se_dibujan_todos_los_fotogramas_del_plan(self) -> None:
        """Comprueba que se dibujan todos los fotogramas del plan.

        Al terminar, el veredicto es ``"VÁLIDO"``.
        """
        self.dibujar_fotograma()

        while not self.simulacion._terminada:
            self.simulacion._avanzar_hasta(self.simulacion._tiempo_simulacion + 0.25)
            self.assertFalse(self.simulacion._tiene_error, self.simulacion._error)
            self.dibujar_fotograma()

        self.assertEqual(
            self.simulacion._crear_informe().veredicto, InformeVerificacion.VALIDO
        )

    def test_caja_que_se_saca_se_dibuja_en_el_transportador(self) -> None:
        """Comprueba que una caja que se saca de un transportador sigue dibujada en él.

        La descarga saca la caja del transportador al empezar y la pone en el brazo
        al terminar. Mientras tanto, la caja tiene que dibujarse en el
        transportador, no en la localización, donde nunca está.
        """
        transportador = self.simulacion._todos_los_transportadores[0]
        caja1 = self.simulacion._cajas[0]
        drones = self.simulacion._drones

        # El SacarCajaDeTransportador de caja1 va de t=5 a t=6.
        self.mundo.avanzar_hasta(5.5)
        self.dibujar_fotograma()

        self.assertEqual(transportador.cajas_dentro, [])
        self.assertEqual(self.renderizador._cajas_dibujadas_en(transportador), [caja1])
        self.assertTrue(
            self.renderizador._caja_en_transportador(caja1, [transportador])
        )
        self.assertFalse(self.renderizador._caja_en_un_brazo(caja1, drones))

        # Al final de la descarga la sujeta el brazo, y el transportador no.
        self.mundo.avanzar_hasta(6.5)
        self.assertEqual(self.renderizador._cajas_dibujadas_en(transportador), [])
        self.assertTrue(self.renderizador._caja_en_un_brazo(caja1, drones))

    def test_lo_que_sujeta_un_dron_va_en_fila_sin_solaparse(self) -> None:
        """Comprueba que lo que sujeta un dron va en una fila, sin solaparse.

        Un dron con tres brazos coge dos transportadores y una caja a la vez. A
        mitad de las acciones, los transportadores ya van con él, porque se cogen
        ``at start``, y la caja todavía no. Al terminar van los tres, en el orden de
        los brazos, sin que ninguno pise a otro (ni con el contorno de los
        transportadores), y la ayuda de cada transportador es la suya.
        """
        brazos = [Brazo(f"brazo{numero}") for numero in range(1, 4)]
        dron = Dron("dron1", DEPOSITO, brazos)
        primero = Transportador("transportador1", DEPOSITO, 2)
        segundo = Transportador("transportador2", DEPOSITO, 2)
        caja = Caja("caja1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerTransportador(
                    dron, brazos[0], primero, inicio_sim=0, duracion_sim=1
                ),
                CogerTransportador(
                    dron, brazos[1], segundo, inicio_sim=0, duracion_sim=1
                ),
                CogerCaja(dron, brazos[2], caja, inicio_sim=0, duracion_sim=1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[primero, segundo],
        )
        self.renderizador._poner_localizaciones(mundo._simulacion._localizaciones)

        mundo.avanzar_hasta(0.5)
        posiciones = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)
        self.assertLess(posiciones[primero][0], posiciones[segundo][0])
        self.assertNotIn(caja, posiciones)

        mundo.avanzar_hasta(1)
        posiciones = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)
        # El rectángulo de cada cosa que sujeta el dron, con el contorno en los
        # transportadores.
        rectangulos = []
        for objeto in (primero, segundo, caja):
            ancho, alto = self.renderizador._tamano_sujeto(objeto)
            x, y = posiciones[objeto]
            rectangulo = pygame.Rect(
                int(x) - ancho // 2, int(y) - alto // 2, ancho, alto
            )
            if isinstance(objeto, Transportador):
                aumento = renderizador._AUMENTO_CONTORNO_SUJETO
                rectangulo = rectangulo.inflate(aumento, aumento)
            rectangulos.append(rectangulo)
        for izquierda, derecha in itertools.pairwise(rectangulos):
            self.assertLess(izquierda.right, derecha.left)

        for transportador in (primero, segundo):
            with (
                self.subTest(transportador=transportador.nombre),
                mock.patch(
                    "pygame.mouse.get_pos", return_value=posiciones[transportador]
                ),
            ):
                self.renderizador._dibujar(mundo._simulacion)
                # La ayuda es un par (líneas, rectángulo): aquí solo importan las
                # líneas.
                self.assertEqual(
                    self.renderizador._ayuda,
                    ([(transportador.nombre, None)], mock.ANY),
                )

    def test_lo_que_sujeta_un_dron_se_dibuja_encima_de_el(self) -> None:
        """Comprueba que lo que sujeta un dron se dibuja después del dron.

        Un dron con una persona en su localización sujeta un transportador y una
        caja. Los dos se dibujan después del círculo del dron y del de la persona,
        así que nada de lo que se dibuja antes los tapa. La caja sujeta tiene su
        ayuda, como el transportador.
        """
        brazos = [Brazo("brazo1"), Brazo("brazo2")]
        dron = Dron("dron1", DEPOSITO, brazos)
        transportador = Transportador("transportador1", DEPOSITO, 2)
        caja = Caja("caja1", DEPOSITO, COMIDA)
        persona = Persona("persona1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerTransportador(
                    dron, brazos[0], transportador, inicio_sim=0, duracion_sim=1
                ),
                CogerCaja(dron, brazos[1], caja, inicio_sim=0, duracion_sim=1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[transportador],
        )
        mundo.avanzar_hasta(1)
        self.renderizador._poner_localizaciones(mundo._simulacion._localizaciones)

        # El color de cada círculo y rectángulo, en el orden en que se dibujan.
        colores: list[object] = []

        def apuntar(dibujar: Callable[..., pygame.Rect]) -> Callable[..., pygame.Rect]:
            def dibujar_y_apuntar(*args: object, **kwargs: object) -> pygame.Rect:
                colores.append(args[1])
                return dibujar(*args, **kwargs)

            return dibujar_y_apuntar

        with (
            mock.patch("pygame.draw.circle", apuntar(pygame.draw.circle)),
            mock.patch("pygame.draw.rect", apuntar(pygame.draw.rect)),
        ):
            self.renderizador._dibujar(mundo._simulacion)

        ultimo_de_debajo = max(
            colores.index(color)
            for color in (
                renderizador._COLOR_DRON,
                renderizador._COLOR_PERSONA,
            )
        )
        self.assertGreater(
            colores.index(renderizador._COLOR_TRANSPORTADOR), ultimo_de_debajo
        )
        self.assertGreater(colores.index(renderizador._COLOR_CAJA), ultimo_de_debajo)

        posicion = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)[caja]
        with mock.patch("pygame.mouse.get_pos", return_value=posicion):
            self.renderizador._dibujar(mundo._simulacion)
        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(self.renderizador._ayuda, (["caja1 (comida)"], mock.ANY))

    def test_los_transportadores_sueltos_de_una_localizacion_se_agrupan(self) -> None:
        """Comprueba que los transportadores sueltos de una localización se agrupan.

        Dos transportadores, uno con una caja dentro y otro vacío, se dibujan como
        una pila con ``"x2"``, y su ayuda los lista a los dos, cada uno con su
        carga entre paréntesis y sus cajas. Uno solo se sigue etiquetando con su
        carga.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        con_cajas = Transportador("transportador1", DEPOSITO, 2)
        sin_cajas = Transportador("transportador2", DEPOSITO, 2)
        caja = Caja("caja1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
                PonerCajaEnTransportador(
                    dron, brazo, caja, con_cajas, inicio_sim=1, duracion_sim=1
                ),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[con_cajas, sin_cajas],
        )
        mundo.avanzar_hasta(math.inf)
        self.renderizador._poner_localizaciones(mundo._simulacion._localizaciones)
        posicion = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)[
            con_cajas
        ]

        with mock.patch("pygame.mouse.get_pos", return_value=posicion):
            self.renderizador._dibujar(mundo._simulacion)

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(
            self.renderizador._ayuda,
            (
                [
                    ("transportador1 (1/2)", "| caja1 (comida)"),
                    ("transportador2 (0/2)", None),
                ],
                mock.ANY,
            ),
        )
        self.assertEqual(
            self.renderizador._etiqueta_transportadores([con_cajas, sin_cajas]), "x2"
        )
        self.assertEqual(
            self.renderizador._etiqueta_transportadores([con_cajas]), "1/2"
        )

    def test_se_dibuja_el_mensaje_de_error(self) -> None:
        """Comprueba que se dibujan mensajes de error cortos y largos.

        Se llama a ``_dibujar_error()`` directamente porque ``_dibujar()`` solo lo
        llama cuando hay un error, y este mundo no tiene ninguno.
        """
        self.dibujar_fotograma()
        self.renderizador._dibujar_error("corto")
        # Más largo que el ancho de la ventana, así que hay que cortarlo.
        self.renderizador._dibujar_error("un mensaje de error muy largo " * 40)


class TestAyudas(EscenarioDeDibujo):
    """La ayuda emergente de lo que hay bajo el ratón."""

    def test_las_ayudas_se_dibujan_bajo_el_raton(self) -> None:
        """Comprueba que las ayudas se dibujan cuando el ratón está sobre un elemento.

        La ayuda de un elemento solo se dibuja mientras el ratón está sobre él, así
        que el ratón se mueve por una cuadrícula de puntos que cubre la ventana. Al
        menos un punto tiene que caer sobre un elemento: si no, la prueba no llegaría
        al código de las ayudas.
        """
        ayudas = 0
        for x in range(0, TAMANO_VENTANA[0], 25):
            for y in range(0, TAMANO_VENTANA[1], 25):
                with mock.patch("pygame.mouse.get_pos", return_value=(x, y)):
                    self.dibujar_fotograma()
                ayudas += self.renderizador._ayuda is not None

        self.assertGreater(ayudas, 0)

    def test_la_ayuda_de_una_localizacion_da_su_nombre_entero(self) -> None:
        """Comprueba que la ayuda de una localización da el nombre sin acortar.

        Sirve cuando el nombre no cabe en el círculo y cuando un dron lo tapa.
        """
        localizacion = Localizacion(NOMBRE_LARGO)
        mundo = Mundo(
            acciones=[],
            localizaciones=[localizacion],
            drones=[],
            cajas=[],
            personas=[],
            contenidos=[],
        )
        self.renderizador._poner_localizaciones(mundo.localizaciones)
        posicion = self.renderizador._posiciones_localizaciones[localizacion]

        with mock.patch("pygame.mouse.get_pos", return_value=posicion):
            self.renderizador._dibujar(mundo._simulacion)

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(self.renderizador._ayuda, ([NOMBRE_LARGO], mock.ANY))

    def test_la_ayuda_de_un_transportador_lleva_su_nombre(self) -> None:
        """Comprueba que la ayuda de un transportador empieza por su nombre.

        Si el transportador está vacío, la ayuda es solo su nombre. Con cajas, el
        nombre va en la primera línea y cada caja en la columna de al lado, como en
        la ayuda de las personas. El ``PonerCajaEnTransportador`` de caja1 va de
        t=1 a t=2.
        """

        def lineas_del_transportador() -> list[_LineaAyuda]:
            with mock.patch.object(
                Renderizador, "_dejar_ayuda_pendiente", autospec=True
            ) as dejar_ayuda_pendiente:
                self.dibujar_fotograma()
            return next(
                llamada.args[1]
                for llamada in dejar_ayuda_pendiente.call_args_list
                if llamada.args[1] and llamada.args[1][0][0] == "transportador1"
            )

        self.assertEqual(lineas_del_transportador(), [("transportador1", None)])

        self.mundo.avanzar_hasta(2.5)
        self.assertEqual(
            lineas_del_transportador(), [("transportador1", "| caja1 (comida)")]
        )

    def test_la_ayuda_es_la_del_elemento_de_encima(self) -> None:
        """Comprueba que, si dos elementos se solapan, se ve la ayuda del de encima.

        Un dron que lleva un transportador pasa por encima de otro suelto en su
        destino. Donde los dos se solapan, la ayuda tiene que ser la del que lleva,
        que se dibuja después y es el que se ve.
        """
        destino = Localizacion("destino")
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        llevado = Transportador("llevado", DEPOSITO, 2)
        suelto = Transportador("suelto", destino, 2)
        mundo = Mundo(
            acciones=[
                CogerTransportador(dron, brazo, llevado, inicio_sim=0, duracion_sim=1),
                Mover(dron, DEPOSITO, destino, inicio_sim=1, duracion_sim=10),
            ],
            localizaciones=[DEPOSITO, destino],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[llevado, suelto],
        )
        self.renderizador._poner_localizaciones(mundo._simulacion._localizaciones)

        # El dron avanza de décima en décima hasta que el transportador que lleva
        # pisa al suelto.
        solape = pygame.Rect(0, 0, 0, 0)
        for decimas in range(10, 111):
            mundo.avanzar_hasta(decimas / 10)
            with mock.patch.object(
                Renderizador, "_dejar_ayuda_pendiente", autospec=True
            ) as dejar_ayuda_pendiente:
                self.renderizador._dibujar(mundo._simulacion)
            # El rectángulo de cada transportador, por su nombre. Cada llamada es
            # _dejar_ayuda_pendiente(self, lineas, rectangulo): args[1] son las líneas
            # de su ayuda, y args[1][0][0], la columna izquierda de la primera, que es
            # el nombre del transportador; args[2] es el rectángulo donde se dibuja.
            rectangulos = {
                llamada.args[1][0][0]: llamada.args[2]
                for llamada in dejar_ayuda_pendiente.call_args_list
            }
            solape = rectangulos["llevado"].clip(rectangulos["suelto"])
            if solape.width and solape.height:
                break
        self.assertTrue(solape.width and solape.height)

        with mock.patch("pygame.mouse.get_pos", return_value=solape.center):
            self.renderizador._dibujar(mundo._simulacion)

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(self.renderizador._ayuda, ([("llevado", None)], mock.ANY))

    def ayudas_de_personas(
        self, numero_personas: int
    ) -> tuple[Renderizador, list[pygame.Rect], list[list[tuple[str, str | None]]]]:
        """Recorre con el ratón la ventana más pequeña, con personas abajo.

        Las personas están en una localización de la fila de abajo. El ratón pasa
        por una cuadrícula de puntos, y en cada uno se dibuja el fotograma.

        Returns:
            El renderizador, el fondo de cada ayuda dibujada y las líneas que
            quedan de cada una, después de recortarla.
        """
        localizaciones = [Localizacion(f"loc{i}") for i in range(4)]
        personas = [
            Persona(f"persona{i}", localizaciones[3], COMIDA)
            for i in range(numero_personas)
        ]
        mundo = Mundo(
            acciones=[],
            localizaciones=localizaciones,
            drones=[],
            cajas=[],
            personas=personas,
            contenidos=[COMIDA, MEDICINA],
        )
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        pantalla = Renderizador(ancho, alto)
        pantalla._poner_localizaciones(mundo._simulacion._localizaciones)
        pantalla._reservar_panel_control(PanelControl(ancho, alto)._alto_panel)

        # Las líneas de cada ayuda, tal como las devuelve _recortar_ayuda().
        lineas: list[list[tuple[str, str | None]]] = []
        recortar_ayuda = Renderizador._recortar_ayuda

        def anotar_lineas(
            renderizador_ayuda: Renderizador,
            lineas_ayuda: list[tuple[str, str | None]],
            alto_linea: int,
            relleno: int,
            espaciado: int,
        ) -> list[tuple[str, str | None]]:
            recortadas = recortar_ayuda(
                renderizador_ayuda, lineas_ayuda, alto_linea, relleno, espaciado
            )
            lineas.append(recortadas)
            return recortadas

        fondos: list[pygame.Rect] = []
        for x in range(0, ancho, 20):
            for y in range(0, alto, 20):
                with (
                    mock.patch("pygame.mouse.get_pos", return_value=(x, y)),
                    mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rect,
                    mock.patch.object(Renderizador, "_recortar_ayuda", anotar_lineas),
                ):
                    pantalla._dibujar(mundo._simulacion)
                    pantalla._dibujar_ayuda()
                fondos += [
                    pygame.Rect(llamada.args[2])
                    for llamada in rect.call_args_list
                    if llamada.args[1] == renderizador._COLOR_FONDO_AYUDA
                ]

        return pantalla, fondos, lineas

    def test_una_ayuda_alta_no_queda_debajo_del_panel(self) -> None:
        """Comprueba que una ayuda que no cabe debajo de su elemento sube.

        Veinte personas en una localización de la fila de abajo dan una ayuda de
        veinte líneas, que no cabe entre ellas y el panel de control. La ayuda tiene
        que subir hasta acabar encima del panel, a la distancia del margen.
        """
        pantalla, fondos, _ = self.ayudas_de_personas(20)

        limite = pantalla._alto_mundo - Renderizador._MARGEN_AYUDA
        self.assertTrue(fondos)
        self.assertLessEqual(max(fondo.bottom for fondo in fondos), limite)
        # Al menos una ayuda ha tenido que subir: si no, la prueba no comprobaría
        # nada.
        self.assertIn(limite, [fondo.bottom for fondo in fondos])

    def test_una_ayuda_mas_alta_que_el_mundo_se_recorta(self) -> None:
        """Comprueba que una ayuda que no cabe en el mundo se recorta.

        Sesenta personas dan una ayuda de sesenta líneas, más alta que la zona del
        mundo de la ventana más pequeña. Tiene que caber entera en el mundo, con
        las primeras personas y una última línea que dice cuántas faltan.
        """
        pantalla, fondos, lineas = self.ayudas_de_personas(60)

        self.assertTrue(fondos)
        for fondo in fondos:
            self.assertGreaterEqual(fondo.top, Renderizador._MARGEN_AYUDA)
            self.assertLessEqual(
                fondo.bottom, pantalla._alto_mundo - Renderizador._MARGEN_AYUDA
            )

        # La ayuda de las personas es la única que se recorta.
        recortadas = [lineas_ayuda for lineas_ayuda in lineas if len(lineas_ayuda) > 1]
        self.assertTrue(recortadas)
        for lineas_ayuda in recortadas:
            *lineas_personas, (ultima, _) = lineas_ayuda
            self.assertEqual(ultima, f"… y {60 - len(lineas_personas)} líneas más")

    def test_una_ayuda_recortada_ocupa_todo_el_alto_del_mundo(self) -> None:
        """Comprueba que una ayuda recortada ocupa todo el alto del mundo.

        La ayuda de un transportador con cuarenta cajas solo lleva su nombre en la
        primera línea: en las demás, la columna izquierda está vacía, y un texto
        vacío se dibuja más bajo que un nombre. Si cada línea midiera lo que su
        texto, la ayuda se recortaría contando con líneas más altas que las que
        dibuja, y encima de ella quedaría sitio libre para varias líneas más.
        """
        localizaciones = [DEPOSITO, *(Localizacion(f"loc{i}") for i in range(3))]
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        transportador = Transportador("transportador1", DEPOSITO, 40)
        cajas = [Caja(f"caja{i}", DEPOSITO, COMIDA) for i in range(40)]
        acciones: list[Accion] = []
        for indice, caja in enumerate(cajas):
            acciones += [
                CogerCaja(dron, brazo, caja, 2 * indice, 1),
                PonerCajaEnTransportador(
                    dron, brazo, caja, transportador, 2 * indice + 1, 1
                ),
            ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=localizaciones,
            drones=[dron],
            cajas=cajas,
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[transportador],
        )
        mundo.avanzar_hasta(math.inf)

        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        pantalla = Renderizador(ancho, alto)
        pantalla._poner_localizaciones(mundo._simulacion._localizaciones)
        pantalla._reservar_panel_control(PanelControl(ancho, alto)._alto_panel)

        # El ratón se pone en el centro del transportador, que es donde se ancla su
        # ayuda.
        with mock.patch.object(
            Renderizador,
            "_dejar_ayuda_pendiente",
            autospec=True,
            side_effect=Renderizador._dejar_ayuda_pendiente,
        ) as dejar_ayuda_pendiente:
            pantalla._dibujar(mundo._simulacion)
        rectangulo = next(
            llamada.args[2]
            for llamada in dejar_ayuda_pendiente.call_args_list
            if llamada.args[1][0][0] == "transportador1"
        )
        with (
            mock.patch("pygame.mouse.get_pos", return_value=rectangulo.center),
            mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rect,
        ):
            pantalla._dibujar(mundo._simulacion)
            pantalla._dibujar_ayuda()
        fondo = next(
            pygame.Rect(llamada.args[2])
            for llamada in rect.call_args_list
            if llamada.args[1] == renderizador._COLOR_FONDO_AYUDA
        )

        # Acaba en el límite de abajo, y arriba no le queda sitio para otra línea.
        self.assertEqual(
            fondo.bottom, pantalla._alto_mundo - Renderizador._MARGEN_AYUDA
        )
        self.assertLess(
            fondo.top - Renderizador._MARGEN_AYUDA,
            pantalla._fuente_pequena.get_linesize(),
        )

    def test_una_ayuda_mas_ancha_que_el_mundo_se_acorta(self) -> None:
        """Comprueba que una ayuda más ancha que el mundo se acorta y cabe en él.

        Con la ventana más pequeña y el panel lateral abierto, la zona del mundo es
        estrecha. Una ayuda con un texto enorme tiene que quedar dentro de ella, a
        la distancia del margen, para no pasar por encima del panel. Se comprueba
        también qué queda de cada ayuda: un nombre corto se ve entero y se acorta la
        columna ancha; si las dos son enormes, cada una se queda con la mitad; una
        línea de una sola columna puede ocupar todo el ancho.
        """
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        pantalla = Renderizador(ancho, alto)
        alto_panel = PanelControl(ancho, alto)._alto_panel
        pantalla._reservar_panel_control(alto_panel)
        ancho_panel_lateral = PanelLateral(ancho, alto, alto_panel)._rectangulo.width
        enorme = "x" * 300
        ayudas: list[list[tuple[str, str | None]]] = [
            [("persona1", f"| {enorme}"), ("", "| caja1 (comida)")],
            [(f"transportador_{enorme}", f"| {enorme}")],
            [(enorme, None)],
            [(f"persona_{enorme}", "| caja1 (comida)")],
        ]

        for ancho_lateral in (0, ancho_panel_lateral):
            pantalla._reservar_panel_lateral(ancho_lateral, 0)
            for indice, lineas in enumerate(ayudas):
                with self.subTest(panel_lateral=ancho_lateral, ayuda=indice):
                    pantalla._ayuda = ([*lineas], pygame.Rect(100, 100, 10, 10))
                    with mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rect:
                        pantalla._dibujar_ayuda()
                    fondo = next(
                        pygame.Rect(llamada.args[2])
                        for llamada in rect.call_args_list
                        if llamada.args[1] == renderizador._COLOR_FONDO_AYUDA
                    )
                    self.assertGreaterEqual(fondo.left, Renderizador._MARGEN_AYUDA)
                    self.assertLessEqual(
                        fondo.right, pantalla._ancho_mundo - Renderizador._MARGEN_AYUDA
                    )

        # Lo que queda de cada ayuda, con 300 píxeles libres y 8 de separación.
        fuente = pantalla._fuente_pequena
        mitad = (300 - 8) // 2
        nombre_corto, nombres_largos, una_columna, caja_corta = (
            pantalla._acortar_ayuda(lineas, 300, 8) for lineas in ayudas
        )

        # El nombre corto queda entero. Se acorta la caja larga, pero no la corta
        # de la línea siguiente. str() solo es para mypy: la columna derecha es
        # str | None. Si fuera None, la prueba fallaría igual, porque "None" no
        # termina en "...".
        self.assertEqual(nombre_corto[0][0], "persona1")
        self.assertTrue(str(nombre_corto[0][1]).endswith("..."))
        self.assertEqual(nombre_corto[1], ("", "| caja1 (comida)"))

        # Si las dos columnas son enormes, cada una se queda con la mitad.
        izquierda, derecha = nombres_largos[0]
        for texto in (izquierda, str(derecha)):
            self.assertTrue(texto.endswith("..."))
            self.assertLessEqual(fuente.size(texto)[0], mitad)

        # Una línea de una sola columna se acorta al ancho entero: cabe en él, y con
        # una letra más ya no cabría.
        ((texto, sin_derecha),) = una_columna
        self.assertIsNone(sin_derecha)
        self.assertTrue(texto.endswith("..."))
        self.assertLessEqual(fuente.size(texto)[0], 300)
        una_letra_mas = enorme[: len(texto) - len("...") + 1] + "..."
        self.assertGreater(fuente.size(una_letra_mas)[0], 300)

        # Si la caja es corta, se acorta el nombre largo y la caja queda entera.
        ((izquierda, derecha),) = caja_corta
        self.assertTrue(izquierda.endswith("..."))
        self.assertEqual(derecha, "| caja1 (comida)")


class TestTamanoDeLaVentana(EscenarioDeDibujo):
    """La ventana cambia de tamaño y reparte su espacio con el panel de control."""

    def test_la_ventana_y_el_panel_se_pueden_redimensionar(self) -> None:
        """Comprueba que la ventana y el panel se dibujan tras cada cambio de tamaño."""
        for ancho, alto in ((800, 600), (1600, 900), (300, 200)):
            self.renderizador._redimensionar(ancho, alto)
            self.control._redimensionar(
                self.renderizador._ancho, self.renderizador._alto
            )
            self.dibujar_fotograma()

        # Un tamaño menor que el mínimo se sube al mínimo.
        self.assertEqual(self.renderizador._ancho, _ANCHO_MINIMO)
        self.assertEqual(self.renderizador._alto, _ALTO_MINIMO)

    def test_un_cambio_de_tamano_por_debajo_del_minimo_vuelve_al_minimo(self) -> None:
        """Comprueba que la ventana no se queda más pequeña que el mínimo.

        El gestor de ventanas puede dejar que el usuario encoja la ventana por
        debajo de ``_ANCHO_MINIMO`` y ``_ALTO_MINIMO``. Al recibir ese
        ``VIDEORESIZE``, el renderizador tiene que devolverla al tamaño mínimo.
        """
        pygame.display.set_mode((300, 200), pygame.RESIZABLE)
        evento = pygame.event.Event(pygame.VIDEORESIZE, w=300, h=200)

        self.assertTrue(self.renderizador._gestionar_evento(evento))

        self.assertEqual(
            self.renderizador._pantalla.get_size(), (_ANCHO_MINIMO, _ALTO_MINIMO)
        )
        self.dibujar_fotograma()

    def test_el_mundo_deja_al_panel_el_espacio_que_ocupa(self) -> None:
        """Comprueba que el mundo termina justo donde empieza el panel.

        El panel cambia de tamaño con la ventana, y con él el espacio que ocupa: el
        renderizador tiene que reservar exactamente ese espacio, y todas las
        localizaciones tienen que quedar por encima de él.
        """
        for ancho, alto in ((800, 600), (1400, 850), (1960, 1000), (3000, 1400)):
            with self.subTest(ancho=ancho, alto=alto):
                self.renderizador._redimensionar(ancho, alto)
                self.control._redimensionar(
                    self.renderizador._ancho, self.renderizador._alto
                )
                self.renderizador._reservar_panel_control(self.control._alto_panel)

                arriba_panel = (
                    self.control._boton_reproducir._rectangulo.y
                    - 2 * self.control._alto_linea_info
                )
                self.assertEqual(self.renderizador._alto_mundo, arriba_panel)

                radio = self.renderizador._radio_localizacion
                for _, y in self.renderizador._posiciones_localizaciones.values():
                    self.assertLessEqual(y + radio, arriba_panel)

                self.dibujar_fotograma()
