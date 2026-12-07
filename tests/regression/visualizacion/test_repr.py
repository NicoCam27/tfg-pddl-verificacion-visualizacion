"""Pruebas de ``repr()`` del renderizador y de los dos paneles."""

from __future__ import annotations

from regression.visualizacion.escenario_visual import (
    TAMANO_VENTANA,
    EscenarioDeDibujo,
    EscenarioDePanelLateral,
)


class TestReprDeLaVentana(EscenarioDeDibujo):
    """``repr()`` del renderizador, el panel de control, un botón y el deslizador."""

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


class TestReprDelPanelLateral(EscenarioDePanelLateral):
    """``repr()`` del panel lateral."""

    def test_repr(self) -> None:
        """Comprueba ``repr()`` del panel lateral."""
        self.assertEqual(
            repr(self.lateral), "PanelLateral(abierto=False, pestana='Plan')"
        )
