"""objetos: Los objetos del dominio de logística con drones.

Un problema se compone de estos objetos:

    Localizacion: un lugar.
    Dron: se mueve entre localizaciones, llevando lo que sujetan sus brazos.
    Brazo: pertenece a un dron. Sujeta una caja o lleva un transportador.
    Caja: tiene un contenido que una persona puede necesitar.
    Contenido: lo que contiene una caja (p. ej. comida).
    Persona: está en una localización, necesita el contenido de algunas cajas y
        conserva las que se le entregan (``cajas_poseidas``).
    Transportador: guarda cajas y puede ir sujeto por el brazo de un dron.

Una ``Localizacion`` y un ``Contenido`` se comparan por nombre, mientras que el
resto de objetos se comparan por identidad. Cada objeto muestra en propiedades de
solo lectura los datos con los que se creó (p. ej. ``caja.contenido`` o
``transportador.capacidad``), que no cambian, y su estado actual (p. ej.
``dron.localizacion`` o ``persona.cajas_poseidas``), que solo cambian las acciones
al ejecutar el plan. ``ObjetoDominio`` es el tipo de cualquiera de ellos.
"""

from simulador_pddl.objetos.brazo import Brazo
from simulador_pddl.objetos.caja import Caja
from simulador_pddl.objetos.contenido import Contenido
from simulador_pddl.objetos.dron import Dron
from simulador_pddl.objetos.localizacion import Localizacion
from simulador_pddl.objetos.persona import Persona
from simulador_pddl.objetos.transportador import Transportador

# Cualquier objeto del dominio (lo usan las acciones, los objetivos y la simulación).
type ObjetoDominio = (
    Brazo | Caja | Contenido | Dron | Localizacion | Persona | Transportador
)

__all__ = [
    "Brazo",
    "Caja",
    "Contenido",
    "Dron",
    "Localizacion",
    "ObjetoDominio",
    "Persona",
    "Transportador",
]
