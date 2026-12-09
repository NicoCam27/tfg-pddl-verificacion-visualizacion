"""Pruebas de los tamaños mínimos de la ventana: las fuentes y lo que se pulsa."""

from __future__ import annotations

from unittest import mock

import pygame

from regression.visualizacion.escenario_visual import (
    EscenarioDeDibujo,
    EscenarioDePanelLateral,
    evento_raton,
)
from simulador_pddl.visualizacion.panel_control import (
    PanelControl,
)
from simulador_pddl.visualizacion.panel_lateral import (
    PanelLateral,
)
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ANCHO_MINIMO,
    _LADO_MINIMO_PULSABLE,
    _TAMANO_MINIMO_FUENTE,
)


class TestFuentesMinimas(EscenarioDeDibujo):
    """Ninguna fuente se dibuja más pequeña que el mínimo."""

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


class TestLadoMinimoPulsable(EscenarioDePanelLateral):
    """Lo que se pulsa con el ratón no mide menos que el mínimo."""

    def test_todo_lo_que_se_pulsa_mide_al_menos_el_minimo(self) -> None:
        """Comprueba que lo que se pulsa en los paneles mide al menos el mínimo.

        Con la ventana más pequeña, los botones de los dos paneles, las pestañas y
        las filas del plan miden al menos ``_LADO_MINIMO_PULSABLE`` de alto y de
        ancho, y cada tramo del deslizador, de ancho. La barra de la lista no
        cuenta: la rueda del ratón hace lo mismo.
        """
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        control = PanelControl(ancho, alto)
        lateral = PanelLateral(ancho, alto, control._alto_panel)
        lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)
        )
        lateral._dibujar(pygame.Surface((ancho, alto)), self.mundo._simulacion)

        pulsables = {
            "botón del panel lateral": lateral._boton._rectangulo,
            **{
                f"botón {boton._texto}": boton._rectangulo
                for boton in (
                    control._boton_reproducir,
                    control._boton_pausar,
                    control._boton_reiniciar,
                )
            },
            **{
                f"pestaña {pestana}": rectangulo
                for pestana, rectangulo in lateral._rectangulos_pestanas.items()
            },
            **{
                f"fila {numero}": fila
                for numero, (fila, _) in enumerate(lateral._filas_plan, start=1)
            },
        }
        for nombre, rectangulo in pulsables.items():
            with self.subTest(pulsable=nombre):
                self.assertGreaterEqual(rectangulo.width, _LADO_MINIMO_PULSABLE)
                self.assertGreaterEqual(rectangulo.height, _LADO_MINIMO_PULSABLE)
        self.assertGreaterEqual(control._deslizador._ancho_tramo, _LADO_MINIMO_PULSABLE)
