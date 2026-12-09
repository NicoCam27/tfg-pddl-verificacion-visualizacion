"""Plan de OPTIC-CLP para el problema temporal, con un dominio mal planteado.

El dominio es el temporal con un fallo puesto a propósito: coger-caja y
entregar-caja solo exigen que el dron esté en la localización al empezar, sin la
condición (over all (dron-en ?d ?l)). El problema es el mismo.

Plan tal cual lo devuelve OPTIC-CLP con la opción ``-N``, que devuelve el primer plan
que encuentra sin optimizar su calidad (instante, acción y duración):

    0.000: (coger-caja dron1 derecho1 caja3 deposito)  [1.000]
    0.000: (coger-caja dron1 izquierdo1 caja2 deposito)  [1.000]
    0.000: (coger-caja dron2 brazo2 caja1 deposito)  [1.000]
    0.001: (mover dron1 deposito loc3)  [2.000]
    0.001: (mover dron2 deposito loc1)  [2.000]
    2.002: (entregar-caja dron1 derecho1 caja3 persona3 loc3 agua)  [1.000]
    2.002: (entregar-caja dron2 brazo2 caja1 persona1 loc1 comida)  [1.000]
    2.003: (mover dron2 loc1 deposito)  [2.000]
    2.003: (mover dron1 loc3 loc2)  [2.000]
    4.004: (entregar-caja dron1 izquierdo1 caja2 persona2 loc2 medicina)  [1.000]
    4.005: (mover dron1 loc2 deposito)  [2.000]

Se usan sus instantes y duraciones, sin retocarlos. OPTIC aprovecha el fallo: cada
dron empieza a volar 0.001 después de empezar a coger su caja, y 0.001 después de
empezar cada entrega, aunque esas acciones duran 1. Para el
dominio el plan es correcto, pero un dron no puede irse mientras coge o entrega
una caja: en la biblioteca, un Mover no puede solaparse con otra acción del mismo
dron, así que la simulación se detiene en t=0.001 y el veredicto es
``"NO EJECUTABLE"``.
"""

from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Contenido,
    Dron,
    DronEnLocalizacion,
    EntregarCaja,
    Localizacion,
    Mover,
    Mundo,
    Persona,
    PersonaTieneContenido,
)

deposito = Localizacion("deposito")
loc1 = Localizacion("loc1")
loc2 = Localizacion("loc2")
loc3 = Localizacion("loc3")

izquierdo1 = Brazo("izquierdo1")
derecho1 = Brazo("derecho1")
brazo2 = Brazo("brazo2")
dron1 = Dron("dron1", deposito, [izquierdo1, derecho1])
dron2 = Dron("dron2", deposito, [brazo2])

comida = Contenido("comida")
medicina = Contenido("medicina")
agua = Contenido("agua")

caja1 = Caja("caja1", deposito, comida)
caja2 = Caja("caja2", deposito, medicina)
caja3 = Caja("caja3", deposito, agua)

persona1 = Persona("persona1", loc1, comida)
persona2 = Persona("persona2", loc2, medicina)
persona3 = Persona("persona3", loc3, agua)

acciones = [
    CogerCaja(dron1, derecho1, caja3, 0, 1),
    CogerCaja(dron1, izquierdo1, caja2, 0, 1),
    CogerCaja(dron2, brazo2, caja1, 0, 1),
    Mover(dron1, deposito, loc3, 0.001, 2),
    Mover(dron2, deposito, loc1, 0.001, 2),
    EntregarCaja(dron1, derecho1, caja3, persona3, 2.002, 1),
    EntregarCaja(dron2, brazo2, caja1, persona1, 2.002, 1),
    Mover(dron2, loc1, deposito, 2.003, 2),
    Mover(dron1, loc3, loc2, 2.003, 2),
    EntregarCaja(dron1, izquierdo1, caja2, persona2, 4.004, 1),
    Mover(dron1, loc2, deposito, 4.005, 2),
]

mundo = Mundo(
    acciones=acciones,
    localizaciones=[deposito, loc1, loc2, loc3],
    drones=[dron1, dron2],
    cajas=[caja1, caja2, caja3],
    personas=[persona1, persona2, persona3],
    contenidos=[comida, medicina, agua],
    objetivos=[
        PersonaTieneContenido(persona1, comida),
        PersonaTieneContenido(persona2, medicina),
        PersonaTieneContenido(persona3, agua),
        DronEnLocalizacion(dron1, deposito),
        DronEnLocalizacion(dron2, deposito),
    ],
)

# El dominio está mal planteado: la biblioteca debe rechazar el plan.
veredicto_esperado = "NO EJECUTABLE"
# La acción que no puede empezar y la que se lo impide.
error_esperado = (
    "Mover(dron=dron1, origen=deposito, destino=loc3,",
    "CogerCaja(dron=dron1, brazo=derecho1, caja=caja3,",
)
