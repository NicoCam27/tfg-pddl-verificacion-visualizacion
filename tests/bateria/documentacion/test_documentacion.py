"""Pruebas de que el código que se enseña al usuario funciona con la API actual.

Ejecutan los scripts ``tests/ejemplo_*.py`` y comprueban el veredicto de cada
uno. Los ejemplos completos del README son esos mismos scripts: cada uno lleva
antes una marca, ``<!-- ejemplo: tests/ejemplo_basico.py -->``, que en GitHub no se
ve, y una prueba comprueba que el bloque es igual que su script. Así, probar los
scripts prueba también el README. Los bloques del README que no son programas
completos, como los que continúan otro ejemplo o los esquemas con ``...``, no
llevan marca, así que ninguna prueba los comprueba. Si la API cambia y nadie
actualiza un ejemplo, el ejemplo queda roto sin que lo note ninguna otra prueba:
estas fallan.

No abren ninguna ventana: ``Mundo.simulacion_visual()`` se sustituye por una
ejecución sin pantalla hasta el final del plan, que devuelve el mismo informe. La
ventana ya la prueba ``visualizacion/test_ventana.py``. Aquí importa que el ejemplo
construye un plan válido y que llama a la biblioteca como permite su API. La
sustitución conserva la firma del método, así que una llamada con argumentos que
ya no existen sigue fallando.

Las dos últimas comprueban qué nombres exporta el paquete: son los que su
docstring le dice al usuario que puede importar.
"""

from __future__ import annotations

import contextlib
import io
import re
import runpy
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import simulador_pddl
from simulador_pddl import InformeVerificacion, Mundo

# La raíz del repositorio: este fichero está en tests/bateria/documentacion/.
RAIZ = Path(__file__).resolve().parents[3]
README = RAIZ / "README.md"


# Lo que el usuario recibe con ``from simulador_pddl import *``.
NOMBRES_PUBLICOS = {
    # Objetos
    "Localizacion",
    "Dron",
    "Brazo",
    "Caja",
    "Contenido",
    "Persona",
    "Transportador",
    # Acciones, con su clase base
    "Accion",
    "Mover",
    "CogerCaja",
    "EntregarCaja",
    "Soltar",
    "CogerTransportador",
    "SoltarTransportador",
    "MoverTransportador",
    "PonerCajaEnTransportador",
    "SacarCajaDeTransportador",
    # Objetivos, con su clase base
    "Objetivo",
    "PersonaTieneContenido",
    "DronEnLocalizacion",
    "TransportadorEnLocalizacion",
    # El mundo y su informe
    "Mundo",
    "InformeVerificacion",
    "EstadoObjetivo",
}

# El veredicto esperado de cada script de un solo plan.
VEREDICTOS = {
    "ejemplo_basico.py": InformeVerificacion.VALIDO,
    "ejemplo_transportador.py": InformeVerificacion.VALIDO,
    "ejemplo_dos_drones_paralelos.py": InformeVerificacion.VALIDO,
}


def ejecutar_sin_ventana(ruta: Path) -> tuple[dict[str, Any], str]:
    """Ejecuta el script ``ruta`` sin abrir ventanas y sin escribir en la terminal.

    Returns:
        Las variables globales del script al terminar y lo que imprimió.
    """

    def hasta_el_final(mundo: Mundo, *_args: object, **_kwargs: object) -> Any:
        return mundo.verificar()

    salida = io.StringIO()
    with (
        mock.patch.object(
            Mundo, "simulacion_visual", autospec=True, side_effect=hasta_el_final
        ),
        contextlib.redirect_stdout(salida),
    ):
        variables = runpy.run_path(str(ruta), run_name="ejemplo")
    return variables, salida.getvalue()


def leer_readme() -> str:
    """Devuelve el texto del README, sin los retornos de carro de Windows."""
    return README.read_text(encoding="utf-8").replace("\r\n", "\n")


class TestEjemplosDelReadme(unittest.TestCase):
    """Los ejemplos completos del README son los scripts de ejemplo."""

    def test_cada_ejemplo_marcado_es_su_script(self) -> None:
        """Comprueba que cada ejemplo marcado del README es igual que su script.

        Cada marca tiene que ir justo antes de un bloque de código Python, y su
        script tiene que existir: una marca mal escrita o separada de su bloque
        dejaría el ejemplo sin comprobar. Esta prueba solo compara textos: que los
        scripts funcionen lo comprueba ``TestScriptsDeEjemplo``.
        """
        readme = leer_readme()
        ejemplos = re.findall(
            r"<!-- ejemplo: (.*?) -->\n```python\n(.*?)```", readme, re.DOTALL
        )
        self.assertNotEqual(ejemplos, [])
        # Cada comentario que empieza como una marca tiene que ser un ejemplo
        # completo: así se detecta también la marca que no sigue el formato.
        self.assertEqual(readme.count("<!-- ejemplo"), len(ejemplos))

        for ruta, codigo in ejemplos:
            with self.subTest(script=ruta):
                script = RAIZ / ruta
                self.assertTrue(script.is_file(), f"no existe {ruta}")
                self.assertEqual(
                    codigo, script.read_text(encoding="utf-8").replace("\r\n", "\n")
                )

    def test_la_salida_que_muestra_el_readme_es_la_del_ejemplo_basico(self) -> None:
        """Comprueba que el resumen que enseña el README es el que da el ejemplo.

        El README muestra el resumen del informe del ejemplo básico, que es
        ``tests/ejemplo_basico.py``. Si cambia el texto del resumen, el README
        tiene que cambiar con él.
        """
        variables, _ = ejecutar_sin_ventana(RAIZ / "tests" / "ejemplo_basico.py")

        self.assertIn(variables["informe"].resumen(), leer_readme())


class TestScriptsDeEjemplo(unittest.TestCase):
    """Los scripts ``tests/ejemplo_*.py`` se ejecutan y dan su veredicto."""

    def test_todos_los_scripts_de_ejemplo_tienen_su_prueba(self) -> None:
        """Comprueba que no hay ningún script de ejemplo sin comprobar.

        Las otras tres pruebas de la clase nombran los scripts que ejecutan: uno
        nuevo quedaría fuera sin que nadie lo notara.
        """
        scripts = {script.name for script in (RAIZ / "tests").glob("ejemplo_*.py")}

        self.assertEqual(
            scripts,
            {*VEREDICTOS, "ejemplo_varios_planificadores.py", "ejemplo_veredictos.py"},
        )

    def test_cada_script_da_el_veredicto_que_dice_su_documentacion(self) -> None:
        """Comprueba que cada script de un solo plan da el veredicto que documenta.

        El script tiene que dar el veredicto de ``VEREDICTOS``, y su docstring
        tiene que nombrarlo entre comillas dobles, p. ej. ``"VÁLIDO"``. Las
        comillas distinguen ``"EJECUTABLE"`` de ``"NO EJECUTABLE"``.
        """
        for nombre, veredicto in VEREDICTOS.items():
            with self.subTest(script=nombre):
                variables, _ = ejecutar_sin_ventana(RAIZ / "tests" / nombre)
                self.assertEqual(variables["informe"].veredicto, veredicto)
                self.assertIn(f'"{veredicto}"', variables["__doc__"])

    def test_los_dos_planes_de_varios_planificadores_son_validos(self) -> None:
        """Comprueba que el script imprime ``"VÁLIDO"`` para cada uno de sus planes.

        Para cada uno de sus dos planes, el script imprime una línea con el
        nombre del plan, su veredicto, su número de acciones y el instante en que
        termina, p. ej. ``plan_planificador_a - VÁLIDO: 3 acciones, termina en
        t=6``. Se comprueban esas dos líneas, que son las cifras que da el
        docstring del script: A tiene menos acciones y B termina antes.
        """
        _, salida = ejecutar_sin_ventana(
            RAIZ / "tests" / "ejemplo_varios_planificadores.py"
        )

        lineas = {
            "plan_planificador_a": "3 acciones, termina en t=6",
            "plan_planificador_b": "4 acciones, termina en t=4",
        }
        for plan, cifras in lineas.items():
            with self.subTest(plan=plan):
                self.assertIn(
                    f"{plan} - {InformeVerificacion.VALIDO}: {cifras}\n", salida
                )

    def test_cada_comprobacion_de_veredictos_da_el_suyo(self) -> None:
        """Comprueba que ``ejemplo_veredictos.py`` da los cinco veredictos.

        El script hace cinco comprobaciones sobre los mismos objetos. Cada vez
        imprime una línea que dice qué plan ha comprobado y cómo, p. ej.
        ``plan_valido, sin objetivos``, y debajo el resumen del informe, que
        empieza por el veredicto. Se comprueban esas dos líneas las cinco veces.
        """
        _, salida = ejecutar_sin_ventana(RAIZ / "tests" / "ejemplo_veredictos.py")

        veredictos = {
            "plan_valido": InformeVerificacion.VALIDO,
            "plan_que_no_resuelve": InformeVerificacion.NO_RESUELVE,
            "plan_no_ejecutable": InformeVerificacion.NO_EJECUTABLE,
            "plan_valido, sin objetivos": InformeVerificacion.EJECUTABLE,
            "plan_valido, hasta t=2": InformeVerificacion.INCOMPLETO,
        }
        for comprobacion, veredicto in veredictos.items():
            with self.subTest(comprobacion=comprobacion):
                self.assertIn(f"{comprobacion}\nVeredicto: {veredicto}\n", salida)


class TestNombresPublicos(unittest.TestCase):
    """Lo que el usuario importa desde ``simulador_pddl``."""

    def test_el_paquete_exporta_solo_lo_que_usa_el_usuario(self) -> None:
        """Comprueba que el paquete exporta ``NOMBRES_PUBLICOS`` y nada más.

        Son los objetos, las acciones, los objetivos, ``Mundo`` y su informe. Una
        clase que el usuario no maneja, como ``Simulacion``, no está: si se
        exportara, o si dejara de exportarse alguna de las otras, la prueba falla.
        """
        self.assertEqual(set(simulador_pddl.__all__), NOMBRES_PUBLICOS)

    def test_el_docstring_del_paquete_nombra_todo_lo_que_exporta(self) -> None:
        """Comprueba que el docstring del paquete nombra cada nombre público."""
        docstring = simulador_pddl.__doc__ or ""
        for nombre in sorted(NOMBRES_PUBLICOS):
            with self.subTest(nombre=nombre):
                self.assertRegex(docstring, rf"\b{nombre}\b")
