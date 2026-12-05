"""Los contenidos y las localizaciones que comparten las pruebas.

Ni un contenido ni una localización cambian al ejecutar un plan, y los dos se
comparan por su nombre, así que todas las pruebas pueden usar los mismos.
"""

from simulador_pddl.objetos import Contenido, Localizacion

COMIDA = Contenido("comida")
MEDICINA = Contenido("medicina")
AGUA = Contenido("agua")

DEPOSITO = Localizacion("deposito")
LOCALIZACION1 = Localizacion("localizacion1")
LOCALIZACION2 = Localizacion("localizacion2")

# La localización a la que apunta un objetivo.
META = Localizacion("meta")
