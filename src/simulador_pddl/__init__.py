"""simulador_pddl: Simula, verifica y visualiza planes de logística con drones.

La biblioteca ejecuta un plan generado por un planificador PDDL, clásico (una
secuencia de pasos) o temporal (acciones con inicio y duración), sobre los objetos
de un problema. El plan se escribe como una lista de acciones de esta biblioteca
(ver ``simulador_pddl.acciones``). La biblioteca devuelve un informe que dice si
el plan se puede ejecutar y, si el problema tiene objetivos, si los logra. También
puede mostrar la ejecución en la terminal o en una ventana de pygame.

Todo lo necesario para usar la biblioteca se puede importar desde aquí:
    Objetos: Localizacion, Dron, Brazo, Caja, Contenido, Persona, Transportador.
    Acciones: Mover, CogerCaja, EntregarCaja, Soltar, CogerTransportador,
        SoltarTransportador, MoverTransportador, PonerCajaEnTransportador,
        SacarCajaDeTransportador.
    Objetivos: PersonaTieneContenido, DronEnLocalizacion,
        TransportadorEnLocalizacion.
    Mundo: recibe el plan y el problema, los comprueba, ejecuta el plan y devuelve
        su informe, con el veredicto.
    Informe: InformeVerificacion (lo devuelve Mundo: el veredicto, hasta qué
        instante se ejecutó el plan y, si falla una acción, cuál y por qué) y
        EstadoObjetivo (si se cumple cada objetivo y cuándo).

``Accion`` y ``Objetivo`` son las clases base abstractas de las acciones y los
objetivos. Se exportan para anotar tipos, p. ej. una función que construye un plan
(``def crear_plan() -> list[Accion]``), no para definir acciones u objetivos nuevos.

Ejemplo:
    from simulador_pddl import (
        Brazo, Caja, CogerCaja, Contenido, Dron, EntregarCaja, Localizacion,
        Mover, Mundo, Persona, PersonaTieneContenido,
    )

    deposito = Localizacion("deposito")
    localizacion1 = Localizacion("localizacion1")
    comida = Contenido("comida")
    brazo_izquierdo = Brazo("brazo-izquierdo")
    dron1 = Dron("dron1", deposito, [brazo_izquierdo])
    caja1 = Caja("caja1", deposito, comida)
    persona1 = Persona("persona1", localizacion1, comida)

    acciones = [
        CogerCaja(dron1, brazo_izquierdo, caja1, inicio_sim=0, duracion_sim=1),
        Mover(dron1, deposito, localizacion1, inicio_sim=1, duracion_sim=2),
        EntregarCaja(dron1, brazo_izquierdo, caja1, persona1, inicio_sim=3),
    ]
    objetivos = [PersonaTieneContenido(persona1, comida)]

    mundo = Mundo(
        acciones=acciones,
        localizaciones=[deposito, localizacion1],
        drones=[dron1],
        cajas=[caja1],
        personas=[persona1],
        contenidos=[comida],
        objetivos=objetivos,
    )
    informe = mundo.simulacion_texto()
    print(informe.veredicto)  # VÁLIDO
"""

from simulador_pddl.acciones import (
    Accion,
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    Mover,
    MoverTransportador,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
    SoltarTransportador,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetivos import (
    DronEnLocalizacion,
    Objetivo,
    PersonaTieneContenido,
    TransportadorEnLocalizacion,
)
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)
from simulador_pddl.simulacion import EstadoObjetivo, InformeVerificacion

__all__ = [
    "Accion",
    "Brazo",
    "Caja",
    "CogerCaja",
    "CogerTransportador",
    "Contenido",
    "Dron",
    "DronEnLocalizacion",
    "EntregarCaja",
    "EstadoObjetivo",
    "InformeVerificacion",
    "Localizacion",
    "Mover",
    "MoverTransportador",
    "Mundo",
    "Objetivo",
    "Persona",
    "PersonaTieneContenido",
    "PonerCajaEnTransportador",
    "SacarCajaDeTransportador",
    "Soltar",
    "SoltarTransportador",
    "Transportador",
    "TransportadorEnLocalizacion",
]
