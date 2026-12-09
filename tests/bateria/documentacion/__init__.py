"""documentacion: Las pruebas de los ejemplos y los valores que se enseñan al usuario.

``test_docstrings.py`` lee constantes de un módulo que importa pygame. No lo
inicia, pero pygame escribe un saludo al importarse: este módulo lo evita, porque
Python lo ejecuta antes que cualquier prueba del directorio.
"""

import os

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
