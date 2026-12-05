"""Pruebas de la simulación visual con pygame, sin pantalla.

Usan el controlador de vídeo ``"dummy"`` de SDL, que no necesita ventana. Dibujan
todos los fotogramas de un plan pequeño, comprueban cómo se reparten la ventana y
el panel, manejan la ventana con clics programados, validan los argumentos de
``Mundo.simulacion_visual()`` y comprueban que su docstring da los tamaños de la
ventana. Son las únicas pruebas que llegan al código de
dibujo, así que un error que solo aparece al dibujar un fotograma (p. ej.
llamar a ``Font.render()`` con argumentos por nombre, que pygame no acepta) se
encuentra aquí. No comprueban la imagen dibujada, solo posiciones y tamaños.
"""

from __future__ import annotations

import itertools
import logging
import math
import os
import unittest
from typing import TYPE_CHECKING
from unittest import mock

# Las dos tienen que ponerse antes de que pygame arranque su sistema de vídeo.
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    CogerTransportador,
    Contenido,
    Dron,
    EntregarCaja,
    Localizacion,
    Mover,
    MoverTransportador,
    Mundo,
    Persona,
    PersonaTieneContenido,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion
from simulador_pddl.visualizacion import renderizador
from simulador_pddl.visualizacion.panel_control import PanelControl
from simulador_pddl.visualizacion.panel_lateral import PanelLateral
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
    _LADO_MINIMO_PULSABLE,
    _MARGEN_ETIQUETA_BOTON,
    _TAMANO_MINIMO_FUENTE,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from simulador_pddl import Accion
    from simulador_pddl.visualizacion.renderizador import _LineaAyuda

# Los contenidos de los problemas de este módulo. Un contenido no cambia al
# ejecutar un plan, así que todas las pruebas pueden compartirlos.
COMIDA = Contenido("comida")
MEDICINA = Contenido("medicina")
CONTENIDOS = (COMIDA, MEDICINA)


TAMANO_VENTANA = (1000, 700)


def crear_mundo() -> Mundo:
    """Crea un mundo cuyo plan usa dos brazos, un transportador y dos personas.

    Llega a todos los tipos de dibujo: cajas en una localización, en un brazo, en
    un transportador y entregadas, un transportador en una localización y
    llevado, y un dron que se mueve entre localizaciones.
    """
    deposito = Localizacion("deposito")
    loc1 = Localizacion("loc1")
    loc2 = Localizacion("loc2")
    izquierda = Brazo("izquierda")
    derecha = Brazo("derecha")
    dron = Dron("dron1", deposito, [izquierda, derecha])
    caja1 = Caja("caja1", deposito, COMIDA)
    caja2 = Caja("caja2", deposito, MEDICINA)
    transportador = Transportador("transportador1", deposito, 2)
    persona1 = Persona("persona1", loc1, COMIDA)
    persona2 = Persona("persona2", loc2, [MEDICINA])

    acciones = [
        CogerCaja(dron, izquierda, caja1, 0, 1),
        PonerCajaEnTransportador(dron, izquierda, caja1, transportador, 1, 1),
        CogerCaja(dron, izquierda, caja2, 2, 1),
        MoverTransportador(dron, derecha, transportador, deposito, loc1, 3, 2),
        SacarCajaDeTransportador(dron, derecha, caja1, transportador, 5, 1),
        EntregarCaja(dron, derecha, caja1, persona1, 6, 1),
        Mover(dron, loc1, loc2, 7, 2),
        EntregarCaja(dron, izquierda, caja2, persona2, 9, 1),
    ]
    objetivos = [
        PersonaTieneContenido(persona1, COMIDA),
        PersonaTieneContenido(persona2, MEDICINA),
    ]

    return Mundo(
        acciones=acciones,
        localizaciones=[deposito, loc1, loc2],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona1, persona2],
        contenidos=CONTENIDOS,
        transportadores=[transportador],
        objetivos=objetivos,
    )


def evento_raton(tipo_evento: int, posicion: tuple[int, int]) -> pygame.event.Event:
    """Devuelve un evento ``tipo_evento`` del botón izquierdo en ``posicion``."""
    return pygame.event.Event(tipo_evento, pos=posicion, button=pygame.BUTTON_LEFT)


class TestDibujoSinPantalla(unittest.TestCase):
    """El renderizador y el panel dibujan cada fotograma sin lanzar errores."""

    def setUp(self) -> None:
        """Silencia el registro y crea el mundo, el renderizador y el panel."""
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.mundo = crear_mundo()
        self.simulacion = self.mundo._simulacion
        pygame.init()
        self.addCleanup(pygame.quit)
        self.renderizador = Renderizador(*TAMANO_VENTANA)
        self.renderizador._poner_localizaciones(self.simulacion._localizaciones)
        self.control = PanelControl(self.renderizador._ancho, self.renderizador._alto)

    def dibujar_fotograma(self) -> None:
        """Dibuja una vez la simulación, el panel de control y la ayuda emergente."""
        self.renderizador._dibujar(self.simulacion)
        self.control._dibujar(self.renderizador._pantalla, self.simulacion)
        self.renderizador._dibujar_ayuda()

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

    def test_un_nombre_largo_se_acorta_al_circulo_y_la_ayuda_lo_da_entero(
        self,
    ) -> None:
        """Comprueba que el nombre de una localización cabe en su círculo.

        Un nombre más ancho que el círculo se acorta y termina en ``"..."``, y uno
        corto se dibuja entero. Con el ratón sobre la localización, su ayuda da el
        nombre entero.
        """
        largo = Localizacion("deposito_central_de_la_ciudad_norte_y_alrededores")
        corto = Localizacion("loc1")
        mundo = Mundo(
            acciones=[],
            localizaciones=[largo, corto],
            drones=[],
            cajas=[],
            personas=[],
            contenidos=CONTENIDOS,
        )
        self.renderizador._poner_localizaciones(mundo._simulacion._localizaciones)
        fuente = self.renderizador._fuente
        posicion = self.renderizador._posiciones_localizaciones[largo]

        with (
            mock.patch.object(
                self.renderizador, "_fuente", mock.Mock(wraps=fuente)
            ) as fuente_espiada,
            mock.patch("pygame.mouse.get_pos", return_value=posicion),
        ):
            self.renderizador._dibujar(mundo._simulacion)

        # Los nombres que se han dibujado, en el orden de las localizaciones.
        nombre_largo, nombre_corto = (
            llamada.args[0] for llamada in fuente_espiada.render.call_args_list
        )
        self.assertTrue(nombre_largo.endswith("..."))
        self.assertLessEqual(
            fuente.size(nombre_largo)[0], 2 * self.renderizador._radio_localizacion
        )
        self.assertEqual(nombre_corto, "loc1")

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(self.renderizador._ayuda, ([largo.nombre], mock.ANY))

    def test_la_ayuda_es_la_del_elemento_de_encima(self) -> None:
        """Comprueba que, si dos elementos se solapan, se ve la ayuda del de encima.

        Un dron que lleva un transportador pasa por encima de otro suelto en su
        destino. Donde los dos se solapan, la ayuda tiene que ser la del que lleva,
        que se dibuja después y es el que se ve.
        """
        deposito = Localizacion("deposito")
        destino = Localizacion("destino")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        llevado = Transportador("llevado", deposito, 2)
        suelto = Transportador("suelto", destino, 2)
        mundo = Mundo(
            acciones=[
                CogerTransportador(dron, brazo, llevado, inicio_sim=0, duracion_sim=1),
                Mover(dron, deposito, destino, inicio_sim=1, duracion_sim=10),
            ],
            localizaciones=[deposito, destino],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=CONTENIDOS,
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

    def test_lo_que_sujeta_un_dron_va_en_fila_sin_solaparse(self) -> None:
        """Comprueba que lo que sujeta un dron va en una fila, sin solaparse.

        Un dron con tres brazos coge dos transportadores y una caja a la vez. A
        mitad de las acciones, los transportadores ya van con él, porque se cogen
        ``at start``, y la caja todavía no. Al terminar van los tres, en el orden de
        los brazos, sin que ninguno pise a otro (ni con el contorno de los
        transportadores), y la ayuda de cada transportador es la suya.
        """
        deposito = Localizacion("deposito")
        brazos = [Brazo(f"brazo{numero}") for numero in range(1, 4)]
        dron = Dron("dron1", deposito, brazos)
        primero = Transportador("transportador1", deposito, 2)
        segundo = Transportador("transportador2", deposito, 2)
        caja = Caja("caja1", deposito, COMIDA)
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
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=CONTENIDOS,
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
        deposito = Localizacion("deposito")
        brazos = [Brazo("brazo1"), Brazo("brazo2")]
        dron = Dron("dron1", deposito, brazos)
        transportador = Transportador("transportador1", deposito, 2)
        caja = Caja("caja1", deposito, COMIDA)
        persona = Persona("persona1", deposito, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerTransportador(
                    dron, brazos[0], transportador, inicio_sim=0, duracion_sim=1
                ),
                CogerCaja(dron, brazos[1], caja, inicio_sim=0, duracion_sim=1),
            ],
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[persona],
            contenidos=CONTENIDOS,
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
        deposito = Localizacion("deposito")
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        con_cajas = Transportador("transportador1", deposito, 2)
        sin_cajas = Transportador("transportador2", deposito, 2)
        caja = Caja("caja1", deposito, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
                PonerCajaEnTransportador(
                    dron, brazo, caja, con_cajas, inicio_sim=1, duracion_sim=1
                ),
            ],
            localizaciones=[deposito],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=CONTENIDOS,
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
            contenidos=CONTENIDOS,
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
        deposito = Localizacion("deposito")
        localizaciones = [deposito, *(Localizacion(f"loc{i}") for i in range(3))]
        brazo = Brazo("brazo")
        dron = Dron("dron1", deposito, [brazo])
        transportador = Transportador("transportador1", deposito, 40)
        cajas = [Caja(f"caja{i}", deposito, COMIDA) for i in range(40)]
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
            contenidos=CONTENIDOS,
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

    def test_se_dibuja_el_mensaje_de_error(self) -> None:
        """Comprueba que se dibujan mensajes de error cortos y largos.

        Se llama a ``_dibujar_error()`` directamente porque ``_dibujar()`` solo lo
        llama cuando hay un error, y este mundo no tiene ninguno.
        """
        self.dibujar_fotograma()
        self.renderizador._dibujar_error("corto")
        # Más largo que el ancho de la ventana, así que hay que cortarlo.
        self.renderizador._dibujar_error("un mensaje de error muy largo " * 40)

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

    def test_los_controles_caben_en_la_ventana_mas_estrecha(self) -> None:
        """Comprueba que los controles se pueden usar con el ancho mínimo de ventana.

        ``PanelControl`` no impone un ancho mínimo a los botones ni al deslizador,
        porque la ventana nunca es más estrecha que ``_ANCHO_MINIMO``.
        Si ese mínimo bajara, esta prueba avisaría de que ya no basta: cada etiqueta
        tiene que caber en su botón y cada tramo del deslizador tiene que medir al
        menos 24 píxeles, el tamaño mínimo de un objetivo de clic de WCAG 2.2.
        """
        self.renderizador._redimensionar(1, 1)
        self.control._redimensionar(self.renderizador._ancho, self.renderizador._alto)
        self.assertEqual(self.control._ancho, _ANCHO_MINIMO)

        for boton in (
            self.control._boton_reproducir,
            self.control._boton_pausar,
            self.control._boton_reiniciar,
        ):
            with self.subTest(boton=boton._texto):
                ancho_etiqueta = boton._fuente.size(boton._texto)[0]
                ancho_disponible = boton._rectangulo.width - 2 * _MARGEN_ETIQUETA_BOTON
                self.assertLessEqual(ancho_etiqueta, ancho_disponible)

        deslizador = self.control._deslizador
        self.assertGreaterEqual(deslizador._ancho_tramo, _LADO_MINIMO_PULSABLE)
        self.assertLessEqual(deslizador._x + deslizador._ancho, self.control._ancho)

        self.dibujar_fotograma()

    def test_el_panel_ocupa_la_misma_parte_del_alto_en_una_ventana_baja(
        self,
    ) -> None:
        """Comprueba que el panel de control no crece en una ventana ancha y baja.

        El panel se escala igual que el mundo, con el menor de los cocientes del
        ancho y del alto. En una ventana ancha y baja ocupa la misma parte del alto
        que en la ventana por defecto, y no más, como pasaría si se escalara solo
        con el ancho.
        """

        def parte_del_alto(ancho: int, alto: int) -> float:
            return PanelControl(ancho, alto)._alto_panel / alto

        por_defecto = parte_del_alto(_ANCHO_POR_DEFECTO, _ALTO_POR_DEFECTO)
        self.assertAlmostEqual(parte_del_alto(1900, 700), por_defecto, delta=0.01)

    def test_ninguna_fuente_baja_del_minimo(self) -> None:
        """Comprueba que ninguna fuente de la ventana baja del tamaño mínimo.

        Con la ventana más pequeña, la escala de cada fuente daría tamaños menores
        que el mínimo. Se crean el renderizador y los dos paneles, y cada fuente que
        piden a pygame tiene que medir al menos ``_TAMANO_MINIMO_FUENTE``.
        """
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        with mock.patch(
            "pygame.font.SysFont", wraps=pygame.font.SysFont
        ) as crear_fuente:
            pygame.init()
            self.addCleanup(pygame.quit)
            Renderizador(ancho, alto)
            control = PanelControl(ancho, alto)
            PanelLateral(ancho, alto, control._alto_panel)

        # Cada llamada es SysFont(nombre, tamano): args[1] es el tamaño.
        tamanos = [llamada.args[1] for llamada in crear_fuente.call_args_list]
        # Las tres del mundo, las de los tres botones, el deslizador y las líneas
        # del panel de control, y las cuatro del panel lateral y su botón.
        self.assertGreaterEqual(len(tamanos), 12)
        self.assertGreaterEqual(min(tamanos), _TAMANO_MINIMO_FUENTE)

    def test_repr_de_la_ventana_y_del_panel(self) -> None:
        """Comprueba ``repr()`` del renderizador, el panel, un botón y el deslizador."""
        ancho, alto = TAMANO_VENTANA
        self.assertEqual(
            repr(self.renderizador), f"Renderizador(ancho={ancho}, alto={alto})"
        )
        self.assertEqual(
            repr(self.control), f"PanelControl(ancho={ancho}, alto={alto})"
        )
        self.assertEqual(
            repr(self.control._boton_reproducir), "Boton('Reproducir', activado=True)"
        )
        self.assertEqual(repr(self.control._deslizador), "Deslizador(valor=1)")

    def test_el_panel_atiende_clics_y_arrastres(self) -> None:
        """Comprueba que los botones y el deslizador del panel responden al ratón.

        Reproducir y pausar ponen en marcha y detienen la reproducción. Reiniciar
        también la detiene, y es lo único que el panel devuelve, porque la
        simulación la reinicia la ventana. El deslizador cambia la velocidad al
        pulsarlo y al arrastrarlo.
        """
        clics = {
            nombre: evento_raton(pygame.MOUSEBUTTONDOWN, boton._rectangulo.center)
            for nombre, boton in (
                ("reproducir", self.control._boton_reproducir),
                ("pausar", self.control._boton_pausar),
                ("reiniciar", self.control._boton_reiniciar),
            )
        }
        self.assertFalse(self.control._reproduciendo)
        self.assertFalse(self.control._gestionar_evento(clics["reproducir"]))
        self.assertTrue(self.control._reproduciendo)
        self.assertFalse(self.control._gestionar_evento(clics["pausar"]))
        self.assertFalse(self.control._reproduciendo)
        self.control._gestionar_evento(clics["reproducir"])
        self.assertTrue(self.control._gestionar_evento(clics["reiniciar"]))
        self.assertFalse(self.control._reproduciendo)

        # Si la simulación se estaba reproduciendo y ya no queda nada que
        # reproducir, se detiene, y el botón de reproducir deja de responder.
        self.control._gestionar_evento(clics["reproducir"])
        self.control._permitir_reproducir(puede=False)
        self.assertFalse(self.control._reproduciendo)
        self.assertFalse(self.control._gestionar_evento(clics["reproducir"]))
        self.assertFalse(self.control._reproduciendo)

        # Pulsar en el extremo derecho de la barra elige la velocidad más rápida.
        deslizador = self.control._deslizador
        y = self.control._boton_pausar._rectangulo.centery
        extremo_derecho = (deslizador._x + deslizador._ancho, y)
        self.control._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, extremo_derecho)
        )
        self.assertEqual(self.control._velocidad, 16)

        # Arrastrar hasta el borde izquierdo elige la más lenta.
        self.control._gestionar_evento(evento_raton(pygame.MOUSEMOTION, (0, y)))
        self.control._gestionar_evento(evento_raton(pygame.MOUSEBUTTONUP, (0, y)))
        self.assertEqual(self.control._velocidad, 0.25)
        self.dibujar_fotograma()

    def test_solo_el_boton_izquierdo_del_raton_cuenta(self) -> None:
        """Comprueba que otros botones del ratón no pulsan ni cambian la velocidad.

        La rueda del ratón también produce eventos ``MOUSEBUTTONDOWN``, con los
        botones 4 y 5, así que, si no se mirara qué botón es, girar la rueda sobre el
        deslizador cambiaría la velocidad.
        """
        deslizador = self.control._deslizador
        y = self.control._boton_pausar._rectangulo.centery
        extremo_derecho = (deslizador._x + deslizador._ancho, y)
        otros_botones = (
            pygame.BUTTON_MIDDLE,
            pygame.BUTTON_RIGHT,
            pygame.BUTTON_WHEELUP,
            pygame.BUTTON_WHEELDOWN,
        )

        for boton_raton in otros_botones:
            with self.subTest(boton_raton=boton_raton):
                clic_en_boton = pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    pos=self.control._boton_reproducir._rectangulo.center,
                    button=boton_raton,
                )
                self.control._gestionar_evento(clic_en_boton)
                self.assertFalse(self.control._reproduciendo)

                clic_en_barra = pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN, pos=extremo_derecho, button=boton_raton
                )
                self.control._gestionar_evento(clic_en_barra)
                self.assertEqual(self.control._velocidad, 1)
                self.assertFalse(self.control._deslizador._arrastrando)

        # Soltar otro botón mientras se arrastra con el izquierdo no termina el
        # arrastre.
        self.control._gestionar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, pos=extremo_derecho, button=pygame.BUTTON_LEFT
            )
        )
        self.control._gestionar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONUP, pos=extremo_derecho, button=pygame.BUTTON_RIGHT
            )
        )
        self.control._gestionar_evento(
            pygame.event.Event(
                pygame.MOUSEMOTION, pos=(0, y), button=pygame.BUTTON_LEFT
            )
        )
        self.assertEqual(self.control._velocidad, 0.25)


class TestSimulacionVisualSinPantalla(unittest.TestCase):
    """``simulacion_visual()`` como la usaría un usuario, con eventos programados."""

    def setUp(self) -> None:
        """Silencia el registro y crea el mundo."""
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        self.mundo = crear_mundo()

    def ejecutar_ventana(
        self,
        fotogramas: int,
        eventos_en: dict[int, list[pygame.event.Event]] | None = None,
    ) -> InformeVerificacion:
        """Ejecuta ``simulacion_visual()`` durante un número de fotogramas, sin usuario.

        Se sustituyen los eventos y el reloj de pygame: cada fotograma recibe los
        eventos que se le dan, un evento ``QUIT`` cierra la ventana tras el último
        fotograma y cada fotograma cuenta como 0.25 segundos simulados, sin importar
        lo que tarde de verdad. Así la ejecución es rápida y da el mismo resultado en
        todas las máquinas.

        Args:
            fotogramas: Cuántos fotogramas pasan antes de que se cierre la ventana.
            eventos_en: Los eventos que recibe cada fotograma, con su índice
                (desde 0) como clave. Por defecto, ninguno.

        Returns:
            El ``InformeVerificacion`` que devuelve ``simulacion_visual()`` cuando
            se cierra la ventana.
        """
        eventos_en = eventos_en or {}
        eventos = [eventos_en.get(fotograma, []) for fotograma in range(fotogramas)]
        eventos.append([pygame.event.Event(pygame.QUIT)])
        reloj = mock.Mock()
        reloj.tick.return_value = 250

        with (
            mock.patch("pygame.event.get", side_effect=eventos),
            mock.patch("pygame.time.Clock", return_value=reloj),
        ):
            return self.mundo.simulacion_visual(*TAMANO_VENTANA)

    def test_la_ventana_reserva_para_el_panel_lo_que_ocupa(self) -> None:
        """Comprueba que se reserva el alto del panel al abrir y al redimensionar.

        ``simulacion_visual()`` tiene que avisar al renderizador al crear el panel
        y cada vez que el panel se vuelve a colocar tras un cambio de tamaño.
        """
        pygame.init()
        alto_panel = PanelControl(*TAMANO_VENTANA)._alto_panel
        cambio_tamano = pygame.event.Event(
            pygame.VIDEORESIZE, w=TAMANO_VENTANA[0], h=TAMANO_VENTANA[1]
        )

        with mock.patch.object(
            Renderizador,
            "_reservar_panel_control",
            autospec=True,
            side_effect=Renderizador._reservar_panel_control,
        ) as reservar_panel:
            self.ejecutar_ventana(3, {1: [cambio_tamano]})

        self.assertEqual(reservar_panel.call_count, 2)
        for llamada in reservar_panel.call_args_list:
            self.assertEqual(llamada.args[1], alto_panel)

    def test_el_boton_del_panel_lateral_le_reserva_su_ancho(self) -> None:
        """Comprueba que abrir y cerrar el panel lateral cambia el ancho del mundo.

        Al crear la ventana, el panel está cerrado y solo se reserva la esquina de
        su botón. Cada clic en el botón vuelve a avisar al renderizador.
        """
        pygame.init()
        alto_panel = PanelControl(*TAMANO_VENTANA)._alto_panel
        lateral = PanelLateral(*TAMANO_VENTANA, alto_panel)
        clic = evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)

        with mock.patch.object(
            Renderizador,
            "_reservar_panel_lateral",
            autospec=True,
            side_effect=Renderizador._reservar_panel_lateral,
        ) as reservar_panel_lateral:
            self.ejecutar_ventana(3, {0: [clic], 1: [clic]})

        llamadas = [
            llamada.args[1:] for llamada in reservar_panel_lateral.call_args_list
        ]
        cerrado = (0, lateral._ancho_esquina)
        abierto = (lateral._rectangulo.width, 0)
        self.assertEqual(llamadas, [cerrado, abierto, cerrado])

    def test_al_redimensionar_el_panel_lateral_sigue_abierto(self) -> None:
        """Comprueba que un cambio de tamaño conserva el panel lateral abierto.

        Después del cambio de tamaño, la ventana tiene que volver a reservar el
        ancho del panel abierto, no solo la esquina de su botón. Con el controlador
        ``"dummy"`` la ventana no cambia de tamaño de verdad, como en
        ``test_la_ventana_reserva_para_el_panel_lo_que_ocupa``, pero se recorre el
        mismo código.
        """
        pygame.init()
        alto_panel = PanelControl(*TAMANO_VENTANA)._alto_panel
        lateral = PanelLateral(*TAMANO_VENTANA, alto_panel)
        clic = evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)
        cambio_tamano = pygame.event.Event(
            pygame.VIDEORESIZE, w=TAMANO_VENTANA[0], h=TAMANO_VENTANA[1]
        )

        with mock.patch.object(
            Renderizador,
            "_reservar_panel_lateral",
            autospec=True,
            side_effect=Renderizador._reservar_panel_lateral,
        ) as reservar_panel_lateral:
            self.ejecutar_ventana(3, {0: [clic], 1: [cambio_tamano]})

        llamadas = [
            llamada.args[1:] for llamada in reservar_panel_lateral.call_args_list
        ]
        cerrado = (0, lateral._ancho_esquina)
        abierto = (lateral._rectangulo.width, 0)
        self.assertEqual(llamadas, [cerrado, abierto, abierto])

    def test_la_ayuda_se_dibuja_encima_del_boton_del_panel(self) -> None:
        """Comprueba que la ayuda emergente es lo último que se dibuja.

        La ayuda nunca sale de la zona del mundo, así que no puede quedar encima
        del panel de control ni del panel lateral abierto. Con el panel cerrado,
        en cambio, su botón está dentro de esa zona, en la esquina superior
        derecha, y taparía la ayuda si esta se dibujara antes.
        """
        orden: list[str] = []

        def anotar(nombre: str, metodo: Callable[..., None]) -> Callable[..., None]:
            def anotado(*args: object) -> None:
                orden.append(nombre)
                metodo(*args)

            return anotado

        with (
            mock.patch.object(
                Renderizador, "_dibujar", anotar("mundo", Renderizador._dibujar)
            ),
            mock.patch.object(
                PanelControl, "_dibujar", anotar("control", PanelControl._dibujar)
            ),
            mock.patch.object(
                PanelLateral, "_dibujar", anotar("lateral", PanelLateral._dibujar)
            ),
            mock.patch.object(
                Renderizador,
                "_dibujar_ayuda",
                anotar("ayuda", Renderizador._dibujar_ayuda),
            ),
        ):
            self.ejecutar_ventana(2)

        self.assertEqual(orden, ["mundo", "control", "lateral", "ayuda"] * 2)

    def clic(self, nombre_boton: str) -> pygame.event.Event:
        """Devuelve un clic izquierdo en el centro del botón ``nombre_boton``.

        La ventana crea su propio panel de control, al que la prueba no tiene
        acceso. Como los botones se colocan solo según el tamaño de la ventana,
        se construye otro panel del mismo tamaño para saber dónde estará el botón.
        """
        pygame.init()
        boton = getattr(PanelControl(*TAMANO_VENTANA), nombre_boton)
        return evento_raton(pygame.MOUSEBUTTONDOWN, boton._rectangulo.center)

    def test_pygame_se_apaga_aunque_falle_la_creacion_de_un_panel(self) -> None:
        """Comprueba que la ventana apaga pygame aunque falle antes del bucle.

        Si la construcción del panel de control lanza una excepción, la excepción
        llega a quien llamó a ``simulacion_visual()``, pero pygame queda apagado,
        porque la ventana lo arranca y lo apaga ella misma.
        """
        with (
            mock.patch(
                "simulador_pddl.visualizacion.ventana.PanelControl",
                side_effect=RuntimeError("fallo al crear el panel"),
            ),
            self.assertRaises(RuntimeError),
        ):
            self.mundo.simulacion_visual()

        self.assertFalse(pygame.get_init())

    def test_plan_reproducido_hasta_el_final_es_valido(self) -> None:
        """Comprueba que un plan reproducido hasta el final es ``"VÁLIDO"``."""
        informe = self.ejecutar_ventana(
            fotogramas=60, eventos_en={0: [self.clic("_boton_reproducir")]}
        )
        self.assertEqual(informe.veredicto, informe.VALIDO)

    def test_ventana_cerrada_antes_de_tiempo_es_incompleto(self) -> None:
        """Comprueba que cerrar la ventana antes de tiempo da ``"INCOMPLETO"``."""
        informe = self.ejecutar_ventana(
            fotogramas=4, eventos_en={0: [self.clic("_boton_reproducir")]}
        )
        self.assertEqual(informe.veredicto, informe.INCOMPLETO)

    def test_nada_avanza_hasta_pulsar_reproducir(self) -> None:
        """Comprueba que el plan no avanza antes de pulsar reproducir."""
        informe = self.ejecutar_ventana(fotogramas=60)
        self.assertEqual(informe.veredicto, informe.INCOMPLETO)
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 0)

    def test_boton_reproducir_ejecuta_el_plan(self) -> None:
        """Comprueba que pulsar reproducir ejecuta el plan hasta el final."""
        informe = self.ejecutar_ventana(
            fotogramas=60, eventos_en={0: [self.clic("_boton_reproducir")]}
        )
        self.assertEqual(informe.veredicto, informe.VALIDO)

    def test_boton_pausar_detiene_el_plan(self) -> None:
        """Comprueba que el botón de pausar detiene el plan donde estaba."""
        informe = self.ejecutar_ventana(
            fotogramas=60,
            eventos_en={
                0: [self.clic("_boton_reproducir")],
                8: [self.clic("_boton_pausar")],
            },
        )
        self.assertEqual(informe.veredicto, informe.INCOMPLETO)
        # Se ejecutaron los fotogramas 0 a 7, a 0.25 segundos cada uno.
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 2.0)

    def test_pulsar_una_accion_del_plan_salta_a_su_inicio(self) -> None:
        """Comprueba que la ventana salta al inicio de la acción pulsada, en pausa.

        Saber dónde queda cada fila exigiría dibujar el panel, así que se sustituye
        ``_accion_pulsada()``: devuelve la acción solo para un evento concreto, que
        llega cuando el plan ya ha pasado de ella.
        """
        accion = self.mundo._simulacion._acciones[2]
        pulsar_accion = pygame.event.Event(pygame.USEREVENT)

        def accion_pulsada(
            _panel: PanelLateral, evento: pygame.event.Event
        ) -> Accion | None:
            return accion if evento is pulsar_accion else None

        with mock.patch.object(
            PanelLateral, "_accion_pulsada", autospec=True, side_effect=accion_pulsada
        ):
            self.ejecutar_ventana(
                fotogramas=30,
                eventos_en={
                    0: [self.clic("_boton_reproducir")],
                    20: [pulsar_accion],
                },
            )

        # Los fotogramas siguientes no avanzan el plan, así que ha quedado en pausa.
        simulacion = self.mundo._simulacion
        self.assertEqual(simulacion._tiempo_simulacion, accion.inicio_sim)
        self.assertTrue(accion.iniciada)
        self.assertFalse(accion.terminada)

    def test_boton_reiniciar_vuelve_al_principio(self) -> None:
        """Comprueba que pulsar reiniciar vuelve al instante 0, en pausa."""
        self.ejecutar_ventana(
            fotogramas=60,
            eventos_en={
                0: [self.clic("_boton_reproducir")],
                8: [self.clic("_boton_reiniciar")],
            },
        )
        # Los fotogramas siguientes no avanzan el plan, así que ha quedado en pausa.
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 0)


class TestArgumentosDeEjecucion(unittest.TestCase):
    """Un tipo incorrecto es un ``TypeError``, un valor incorrecto un ``ValueError``."""

    def setUp(self) -> None:
        """Crea el mundo."""
        self.mundo = crear_mundo()

    def test_fps_tiene_que_ser_un_entero(self) -> None:
        """Comprueba que un ``fps`` de tipo incorrecto lanza ``TypeError``."""
        for fps in ("60", 30.0, None, True):
            with self.subTest(fps=fps), self.assertRaises(TypeError):
                self.mundo.simulacion_visual(fps=fps)  # type: ignore[arg-type]

    def test_tamano_de_ventana_tiene_que_ser_un_entero(self) -> None:
        """Comprueba que un ``ancho`` o ``alto`` de tipo incorrecto lanza ``TypeError``.

        ``True`` y ``False`` también se rechazan, aunque ``bool`` sea una subclase
        de ``int``.
        """
        for tamano in ("800", 800.0, True, False):
            for argumento in ("ancho", "alto"):
                with (
                    self.subTest(argumento=argumento, tamano=tamano),
                    self.assertRaises(TypeError),
                ):
                    self.mundo.simulacion_visual(**{argumento: tamano})  # type: ignore[arg-type]

    def test_titulo_tiene_que_ser_una_cadena(self) -> None:
        """Comprueba que un ``titulo`` que no es una cadena lanza ``TypeError``."""
        for titulo in (5, None, b"titulo"):
            with self.subTest(titulo=titulo), self.assertRaises(TypeError):
                self.mundo.simulacion_visual(titulo=titulo)  # type: ignore[arg-type]

    def test_fps_tiene_que_ser_mayor_que_cero(self) -> None:
        """Comprueba que un ``fps`` de 0 o menos lanza ``ValueError``."""
        for fps in (0, -5):
            with self.subTest(fps=fps), self.assertRaises(ValueError):
                self.mundo.simulacion_visual(fps=fps)


class TestDocumentacionDeLaVentana(unittest.TestCase):
    """El docstring de ``Mundo.simulacion_visual()`` da los tamaños de la ventana."""

    def test_el_docstring_da_los_tamanos_de_la_ventana(self) -> None:
        """Comprueba que el docstring da los cuatro tamaños de la ventana.

        El docstring escribe los valores, porque las constantes son privadas. Si
        cambia una de ellas, esta prueba falla hasta que se cambie también el
        docstring.
        """
        # Los espacios se unifican, para que la prueba no dependa de dónde se
        # parten las líneas del docstring.
        documentacion = " ".join((Mundo.simulacion_visual.__doc__ or "").split())
        frases = (
            f"usa {_ANCHO_POR_DEFECTO}. Un ancho menor que {_ANCHO_MINIMO} se sube",
            f"usa {_ALTO_POR_DEFECTO}. Un alto menor que {_ALTO_MINIMO} se sube",
        )
        for frase in frases:
            with self.subTest(frase=frase):
                self.assertIn(frase, documentacion)


if __name__ == "__main__":
    unittest.main()
