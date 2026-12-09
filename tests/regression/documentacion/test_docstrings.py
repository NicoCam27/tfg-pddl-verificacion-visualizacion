"""Pruebas de los valores que escribe la documentación de la biblioteca."""

from __future__ import annotations

import unittest

from simulador_pddl import Mundo
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
)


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
