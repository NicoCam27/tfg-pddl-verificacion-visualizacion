"""objetos: Los objetos del dominio de logística con drones.

Un problema se compone de estos objetos:

    Localizacion: un lugar.
    Dron: se mueve entre localizaciones, llevando lo que sujetan sus brazos.
    Brazo: pertenece a un dron y sujeta como mucho una caja o un transportador.
    Caja: tiene un contenido que una persona puede necesitar.
    Contenido: lo que contiene una caja (p. ej. comida).
    Persona: está en una localización, necesita algunos contenidos
        (``necesidades``) y conserva las cajas que se le entregan
        (``cajas_poseidas``).
    Transportador: guarda hasta ``capacidad`` cajas y puede ir sujeto por el
        brazo de un dron.

Una ``Localizacion`` y un ``Contenido`` se comparan por nombre, mientras que el
resto de objetos se comparan por identidad. Cada objeto muestra en propiedades de
solo lectura sus datos fijos (p. ej. ``caja.contenido`` o
``transportador.capacidad``) y su estado actual (p. ej. ``dron.localizacion`` o
``persona.cajas_poseidas``), que solo cambia la simulación.
``_ObjetoDominio`` es el tipo de cualquiera de ellos, para las anotaciones de la
biblioteca.
"""

from simulador_pddl.objetos.brazo import Brazo
from simulador_pddl.objetos.caja import Caja
from simulador_pddl.objetos.contenido import Contenido
from simulador_pddl.objetos.dron import Dron
from simulador_pddl.objetos.localizacion import Localizacion
from simulador_pddl.objetos.persona import Persona
from simulador_pddl.objetos.transportador import Transportador

# Cualquier objeto del dominio
type _ObjetoDominio = (
    Brazo | Caja | Contenido | Dron | Localizacion | Persona | Transportador
)

__all__ = [
    "Brazo",
    "Caja",
    "Contenido",
    "Dron",
    "Localizacion",
    "Persona",
    "Transportador",
]
