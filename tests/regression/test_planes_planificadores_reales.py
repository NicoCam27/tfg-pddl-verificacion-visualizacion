"""Pruebas que ejecutan los planes de planificadores reales y comprueban su veredicto.

Hay dos grupos de planes. Los de ``planes_reales/``, junto a este fichero, son
de problemas escritos para estas pruebas, resueltos con ff, LAMA, LPG-td y
OPTIC-CLP, y están en el repositorio: se ejecutan siempre. Uno de ellos resuelve
el problema temporal con un dominio mal planteado a propósito. Cada script define
``mundo``.

Los de ``tests/tests_private/real_tests/`` son de problemas que no se pueden
publicar, así que ese directorio no está en el repositorio, y sin él su prueba se
omite. Al cargarse, cada script define ``acciones``, ``ubicaciones``, ``drones``,
``cajas``, ``personas``, ``contenidos``, ``objetivos`` y, si hay transportadores,
``transportadores``. Su bloque ``if __name__ == "__main__"``, que abre la ventana
de pygame, no se ejecuta porque los scripts se cargan con otro ``run_name``.

Se espera ``"VÁLIDO"``, salvo en el script que define ``veredicto_esperado``: el
plan de un dominio mal planteado se traduce sin retocarlo, y la biblioteca debe
detectar el error.
"""

from __future__ import annotations

import contextlib
import io
import logging
import runpy
import unittest
from pathlib import Path
from typing import TYPE_CHECKING, Any

from simulador_pddl import Mundo
from simulador_pddl.simulacion import InformeVerificacion

if TYPE_CHECKING:
    from collections.abc import Callable

# Los planes de problemas propios, que están en el repositorio.
PLANES_PUBLICOS = Path(__file__).resolve().parent / "planes_reales"

# Los planes de problemas que no se pueden publicar: el directorio no está en el
# repositorio.
PRUEBAS_REALES = Path(__file__).resolve().parent.parent / "tests_private" / "real_tests"


class TestPlanesPlanificadoresReales(unittest.TestCase):
    """Cada plan traducido de un planificador da el veredicto esperado."""

    def setUp(self) -> None:
        """Silencia la narración de los drones."""
        # La narración de los drones (logging) ocuparía miles de líneas: aquí solo
        # importa el veredicto.
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)

    def comprobar_planes(
        self, directorio: Path, crear_mundo: Callable[[dict[str, Any]], Mundo]
    ) -> None:
        """Comprueba que cada script de ``directorio`` da el veredicto esperado.

        El veredicto esperado es ``"VÁLIDO"``, salvo que el script defina
        ``veredicto_esperado``.

        Args:
            directorio: El directorio con los scripts, que se buscan también en sus
                subdirectorios.
            crear_mundo: Devuelve el mundo de un script a partir de las variables
                que define.
        """
        scripts = sorted(
            script
            for script in directorio.rglob("*.py")
            if script.name != "__init__.py"
        )

        # Si el directorio estuviera vacío, el bucle no comprobaría nada y la prueba
        # pasaría sin haber ejecutado ningún plan.
        self.assertTrue(scripts, f"no se han encontrado scripts en {directorio}")

        for script in scripts:
            with self.subTest(script=str(script.relative_to(directorio))):
                # run_path vuelve a ejecutar el script, así que cada plan se simula
                # sobre objetos recién creados.
                variables = runpy.run_path(str(script), run_name="real_test")
                mundo = crear_mundo(variables)
                # El plan de un dominio mal planteado no es válido: su script
                # declara el veredicto que debe dar.
                esperado = variables.get(
                    "veredicto_esperado", InformeVerificacion.VALIDO
                )

                with contextlib.redirect_stdout(io.StringIO()):
                    informe = mundo.simulacion_texto()

                self.assertEqual(informe.veredicto, esperado, informe.resumen())

    def test_los_planes_reales_publicos_dan_el_veredicto_esperado(self) -> None:
        """Comprueba que cada script de ``planes_reales/`` da el veredicto esperado."""
        self.comprobar_planes(PLANES_PUBLICOS, lambda plan: plan["mundo"])

    def test_todos_los_planes_reales_dan_el_veredicto_esperado(self) -> None:
        """Comprueba que cada script de ``real_tests/`` da el veredicto esperado."""
        if not PRUEBAS_REALES.is_dir():
            self.skipTest(f"el directorio {PRUEBAS_REALES} no existe")

        def crear_mundo(plan: dict[str, Any]) -> Mundo:
            return Mundo(
                acciones=plan["acciones"],
                localizaciones=plan["ubicaciones"],
                drones=plan["drones"],
                cajas=plan["cajas"],
                personas=plan["personas"],
                contenidos=plan["contenidos"],
                # Solo los problemas con transportadores definen esta lista.
                transportadores=plan.get("transportadores"),
                objetivos=plan["objetivos"],
            )

        self.comprobar_planes(PRUEBAS_REALES, crear_mundo)


if __name__ == "__main__":
    unittest.main()
