"""visualizacion: Las pruebas del paquete ``simulador_pddl.visualizacion``.

Se ejecutan sin pantalla: este módulo elige el controlador de vídeo ``"dummy"`` de
SDL, que no necesita ventana. Python lo ejecuta antes que cualquier prueba del
directorio, así que las dos variables quedan puestas antes de que se importe pygame.
"""

import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
