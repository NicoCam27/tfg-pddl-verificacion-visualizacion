"""Prueba de que ejecutar un plan sin ventana no necesita pygame."""

from __future__ import annotations

import contextlib
import io
import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock


class TestSinPygame(unittest.TestCase):
    """Ejecutar un plan sin ventana no importa pygame."""

    def test_ejecutar_sin_ventana_no_importa_pygame(self) -> None:
        """Comprueba que ``verificar()`` y ``simulacion_texto()`` no importan pygame.

        ``Mundo`` importa la ventana dentro de ``simulacion_visual()``, para que
        quien solo verifica un plan o lo simula en texto no necesite pygame. Otras
        pruebas ya han importado pygame y la biblioteca, así que se quitan de la
        caché de módulos y pygame se bloquea: con ``None`` en ``sys.modules``,
        ``import pygame`` lanza ``ModuleNotFoundError``. Después se ejecuta el
        ejemplo básico, que vuelve a importar la biblioteca y usa
        ``simulacion_texto()``, y ``verificar()`` sobre su mundo.
        ``patch.dict`` deja ``sys.modules`` como estaba al terminar.
        """
        ejemplo = Path(__file__).resolve().parents[1] / "ejemplo_basico.py"
        with mock.patch.dict(sys.modules):
            for nombre in list(sys.modules):
                if nombre.split(".")[0] in ("pygame", "simulador_pddl"):
                    del sys.modules[nombre]
            sys.modules["pygame"] = None  # type: ignore[assignment]

            with contextlib.redirect_stdout(io.StringIO()):
                variables = runpy.run_path(str(ejemplo))
            variables["nuevo_mundo"].reiniciar()
            variables["nuevo_mundo"].verificar()
