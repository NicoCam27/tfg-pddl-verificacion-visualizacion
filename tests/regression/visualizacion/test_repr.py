"""Pruebas de ``repr()`` del renderizador y de los dos paneles."""

from __future__ import annotations

import unittest

import pygame

from regression.visualizacion.escenario_visual import (
    OTRO_TAMANO,
    EscenarioDePanelLateral,
    evento_raton,
)
from simulador_pddl.visualizacion.panel_control import PanelControl
from simulador_pddl.visualizacion.renderizador import Renderizador


class TestReprDeLaVentana(unittest.TestCase):
    """``repr()`` del renderizador, el panel de control, un botón y el deslizador.

    Ningún objeto está como recién creado en la ventana por defecto, para que
    ``repr()`` tenga que leer su estado.
    """

    def setUp(self) -> None:
        """Arranca pygame y crea el panel de control de una ventana de otro tamaño."""
        pygame.init()
        self.addCleanup(pygame.quit)
        self.control = PanelControl(*OTRO_TAMANO)

    def test_renderizador(self) -> None:
        """Comprueba que el renderizador muestra el tamaño de su ventana."""
        self.assertEqual(
            repr(Renderizador(*OTRO_TAMANO)), "Renderizador(ancho=1000, alto=700)"
        )

    def test_panel_de_control(self) -> None:
        """Comprueba que el panel de control muestra el tamaño de su ventana."""
        self.assertEqual(repr(self.control), "PanelControl(ancho=1000, alto=700)")

    def test_boton(self) -> None:
        """Comprueba que un botón muestra su etiqueta y si está activado."""
        self.control._permitir_reproducir(puede=False)

        self.assertEqual(
            repr(self.control._boton_reproducir),
            "Boton('Reproducir', activado=False)",
        )
        self.assertEqual(
            repr(self.control._boton_pausar), "Boton('Pausar', activado=True)"
        )

    def test_deslizador(self) -> None:
        """Comprueba que el deslizador muestra la velocidad elegida."""
        deslizador = self.control._deslizador
        marca_2x = (round(deslizador._x + 3 * deslizador._ancho_tramo), deslizador._y)

        self.control._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, marca_2x))

        self.assertEqual(repr(deslizador), "Deslizador(valor=2)")


class TestReprDelPanelLateral(EscenarioDePanelLateral):
    """``repr()`` del panel lateral."""

    def test_panel_lateral(self) -> None:
        """Comprueba que el panel muestra si está abierto y su pestaña.

        Recién creado y después de abrirlo y cambiar de pestaña.
        """
        self.assertEqual(
            repr(self.lateral), "PanelLateral(abierto=False, pestana='Plan')"
        )

        self.pulsar_boton_del_panel()
        self.elegir_pestana("Objetos")

        self.assertEqual(
            repr(self.lateral), "PanelLateral(abierto=True, pestana='Objetos')"
        )
