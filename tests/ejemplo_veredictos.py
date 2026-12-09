"""Cinco comprobaciones sobre los mismos objetos, una por cada veredicto.

Un dron tiene que llevar una caja de comida del depósito a ``persona1``, en
``localizacion1``. Los objetos son siempre los mismos. Cambia el plan, si se
dan objetivos o hasta dónde se ejecuta, y con ello el veredicto:

- ``"VÁLIDO"``: el dron coge la caja, va a ``localizacion1`` y la entrega.
- ``"NO RESUELVE"``: en lugar de entregar la caja, la suelta en
  ``localizacion1``. El plan se ejecuta entero, pero la persona no la recibe.
- ``"NO EJECUTABLE"``: el dron intenta entregar la caja sin haber salido del
  depósito, y esa acción falla.
- ``"EJECUTABLE"``: el plan válido, comprobado sin objetivos.
- ``"INCOMPLETO"``: el plan válido, detenido en t=2, antes de la entrega.

De cada una imprime el informe: el veredicto, el resultado de la ejecución y el
estado de los objetivos.

Los objetos se escriben una vez, en ``crear_problema()``, y esa función se llama
una vez por comprobación: ``Mundo`` cambia los objetos que recibe al ejecutar el
plan, así que cada comprobación necesita objetos nuevos.
"""

from types import SimpleNamespace

from simulador_pddl import *


def crear_problema():
    """Crea los objetos del problema: cada llamada crea objetos nuevos."""
    p = SimpleNamespace()
    p.deposito = Localizacion("deposito")
    p.localizacion1 = Localizacion("localizacion1")
    p.comida = Contenido("comida")
    p.brazo = Brazo("izquierdo")
    p.dron = Dron("dron1", p.deposito, [p.brazo])
    p.caja = Caja("caja1", p.deposito, p.comida)
    p.persona = Persona("persona1", p.localizacion1, p.comida)
    return p


def crear_objetivos(p):
    """Crea los objetivos del problema ``p``."""
    return [PersonaTieneContenido(p.persona, p.comida)]


def plan_valido(p):
    """Coge la caja, la lleva a localizacion1 y la entrega."""
    return [
        CogerCaja(p.dron, p.brazo, p.caja, inicio_sim=0, duracion_sim=1),
        Mover(p.dron, p.deposito, p.localizacion1, inicio_sim=1, duracion_sim=1),
        EntregarCaja(p.dron, p.brazo, p.caja, p.persona, inicio_sim=2, duracion_sim=1),
    ]


def plan_que_no_resuelve(p):
    """Coge la caja y la lleva a localizacion1, pero la suelta sin entregarla."""
    return [
        CogerCaja(p.dron, p.brazo, p.caja, inicio_sim=0, duracion_sim=1),
        Mover(p.dron, p.deposito, p.localizacion1, inicio_sim=1, duracion_sim=1),
        Soltar(p.dron, p.brazo, p.caja, inicio_sim=2, duracion_sim=1),
    ]


def plan_no_ejecutable(p):
    """Coge la caja e intenta entregarla desde el depósito, sin ir a localizacion1."""
    return [
        CogerCaja(p.dron, p.brazo, p.caja, inicio_sim=0, duracion_sim=1),
        EntregarCaja(p.dron, p.brazo, p.caja, p.persona, inicio_sim=1, duracion_sim=1),
    ]


def crear_mundo(p, acciones, objetivos):
    """Crea el mundo del problema ``p`` con un plan y unos objetivos."""
    return Mundo(
        acciones=acciones,
        localizaciones=[p.deposito, p.localizacion1],
        drones=[p.dron],
        cajas=[p.caja],
        personas=[p.persona],
        contenidos=[p.comida],
        objetivos=objetivos,
    )


def mostrar(comprobacion, informe):
    """Imprime qué se ha comprobado y el resumen de su informe."""
    print(comprobacion)
    print(informe.resumen())
    print("=" * 63, end="\n\n")


# Tres planes distintos para el mismo problema, con sus objetivos
for crear_plan in (plan_valido, plan_que_no_resuelve, plan_no_ejecutable):
    p = crear_problema()  # Objetos nuevos para cada plan
    mundo = crear_mundo(p, crear_plan(p), crear_objetivos(p))
    mostrar(crear_plan.__name__, mundo.verificar())

# El plan válido, sin objetivos: solo se comprueba que se ejecuta entero
p = crear_problema()
mundo = crear_mundo(p, plan_valido(p), objetivos=None)
mostrar("plan_valido, sin objetivos", mundo.verificar())

# El plan válido, detenido en t=2: la entrega acaba de empezar y no ha terminado
p = crear_problema()
mundo = crear_mundo(p, plan_valido(p), crear_objetivos(p))
mostrar("plan_valido, hasta t=2", mundo.avanzar_hasta(2))
