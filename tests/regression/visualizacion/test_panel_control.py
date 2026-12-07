"""Pruebas del ``PanelControl``: sus botones, su deslizador y los textos que muestra."""

from __future__ import annotations

import math
import unittest

import pygame

from regression.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO
from regression.visualizacion.escenario_visual import (
    EscenarioDeDibujo,
    crear_mundo_con_dos_brazos,
    crear_mundo_de_entrega,
    evento_raton,
)
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Dron,
    Mundo,
)
from simulador_pddl.visualizacion.panel_control import (
    PanelControl,
    _texto_estado,
    _texto_recuento_acciones,
)
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
    _LADO_MINIMO_PULSABLE,
    _MARGEN_ETIQUETA_BOTON,
)


class TestPanelControl(EscenarioDeDibujo):
    """Los botones y el deslizador de velocidad, y lo que ocupa el panel."""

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


class TestTextosDelPanelDeControl(unittest.TestCase):
    """La línea de estado y el recuento de acciones que muestra el panel."""

    def test_la_linea_de_estado_es_la_ultima_accion_que_empezo(self) -> None:
        """Comprueba que la línea de estado da la última acción que empezó.

        Antes de empezar, y otra vez después de reiniciar, dice que la simulación
        está preparada. Si dos acciones empiezan en el mismo instante, da la que va
        después en el plan, que es la que empieza la última.
        """
        mundo = crear_mundo_de_entrega()
        simulacion = mundo._simulacion
        coger, mover, entregar = simulacion._acciones
        casos = {
            0: coger.desc,
            1.5: mover.desc,
            math.inf: entregar.desc,
        }
        self.assertEqual(_texto_estado(simulacion), "Simulación preparada")
        for instante, esperado in casos.items():
            with self.subTest(instante=instante):
                mundo.avanzar_hasta(instante)
                self.assertEqual(_texto_estado(simulacion), esperado)
        mundo.reiniciar()
        self.assertEqual(_texto_estado(simulacion), "Simulación preparada")

        izquierdo, derecho = Brazo("izquierdo"), Brazo("derecho")
        dron = Dron("dron1", DEPOSITO, [izquierdo, derecho])
        caja1 = Caja("caja1", DEPOSITO, COMIDA)
        caja2 = Caja("caja2", DEPOSITO, COMIDA)
        segunda = CogerCaja(dron, derecho, caja2, 0)
        mundo = Mundo(
            acciones=[CogerCaja(dron, izquierdo, caja1, 0), segunda],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja1, caja2],
            personas=[],
            contenidos=[COMIDA],
        )
        mundo.avanzar_hasta(0)
        self.assertEqual(_texto_estado(mundo._simulacion), segunda.desc)

    def test_el_recuento_del_panel_de_control_cuadra_con_la_lista(self) -> None:
        """Comprueba que el recuento de acciones dice lo mismo que la lista del plan.

        Mientras el plan se ejecuta, el recuento muestra las acciones pendientes, en
        curso y terminadas. Si falla una acción, ya no hay ninguna en curso: muestra
        las interrumpidas y la que falló.
        """
        mundo = crear_mundo_de_entrega()
        mundo.avanzar_hasta(1.5)
        self.assertEqual(
            _texto_recuento_acciones(mundo._simulacion),
            "Pendientes: 1 | En curso: 1 | Terminadas: 1/3",
        )

        mundo = crear_mundo_con_dos_brazos()
        mundo.avanzar_hasta(math.inf)
        self.assertEqual(
            _texto_recuento_acciones(mundo._simulacion),
            "Pendientes: 1 | Interrumpidas: 1 | Fallida: 1 | Terminadas: 0/3",
        )
