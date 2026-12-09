"""Los colores que comparten varias partes de la ventana.

Cada color se escribe aquí una sola vez, para que lo mismo se vea igual en toda
la ventana: un dron tiene el mismo color en el mundo dibujado y en el panel
lateral, y un estado (cumplido, roto, fallido...) el mismo en el estado del plan
y en las listas de acciones y de objetivos. Los colores que solo usa una parte de
la ventana siguen en su módulo.
"""

# Un color RGB.
type _Color = tuple[int, int, int]

# El texto y los bordes.
_COLOR_TEXTO = (0, 0, 0)
_COLOR_BORDE = (0, 0, 0)

# El texto sobre un fondo oscuro o de color: el nombre de una localización, las
# cuentas de cajas por entregar y de personas de cada localización, la ocupación
# de un transportador y el estado del plan.
_COLOR_TEXTO_CLARO = (255, 255, 255)

# Los objetos del problema, en el mundo dibujado y en la pestaña de objetos del
# panel lateral.
_COLOR_DRON = (70, 130, 255)
_COLOR_CAJA = (200, 135, 0)
_COLOR_CAJA_ENTREGADA = (150, 100, 0)
_COLOR_PERSONA = (40, 160, 80)
_COLOR_PERSONA_NECESIDADES_CUBIERTAS = (25, 100, 50)
_COLOR_TRANSPORTADOR = (90, 90, 170)

# Los estados del plan, de los objetivos y de las acciones, por lo que significan.
# Algo que ha salido bien: un plan válido, un objetivo cumplido o una acción
# terminada.
_COLOR_EXITO = (30, 140, 60)
# Algo que no ha salido del todo bien, sin ser un fallo: un plan que no resuelve
# el problema, un objetivo roto o una acción interrumpida.
_COLOR_AVISO = (215, 120, 0)
# Un fallo: un plan no ejecutable, un objetivo no logrado o una acción fallida.
_COLOR_FALLO = (200, 30, 30)
# Un estado que no se puede valorar como éxito ni como fallo: un plan
# ejecutable, que no tiene objetivos con los que juzgarlo, o una acción en
# ejecución, que aún no ha terminado.
_COLOR_NEUTRO = (50, 100, 200)
# Algo que todavía no ha empezado o no se ha decidido: un plan sin empezar, un
# objetivo pendiente o una acción sin empezar.
_COLOR_PENDIENTE = (150, 150, 155)
