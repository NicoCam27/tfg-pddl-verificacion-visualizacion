from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from simulador_pddl.objetos import (
        Caja,
        Dron,
        Persona,
        Transportador,
        _ObjetoDominio,
    )


def _copiar_valor(valor: object) -> object:
    """Devuelve una copia de ``valor`` si es una lista, y el propio ``valor`` si no.

    Las listas ya se guardan como copias al capturar, y se vuelven a copiar al
    restaurar. Si la instantánea y el mundo compartieran una lista, cambiar el
    mundo después de un reinicio cambiaría también la instantánea, y un segundo
    reinicio ya no volvería al estado inicial.

    La copia es superficial a propósito: los objetos de la lista siguen siendo
    las mismas instancias que reciben las acciones del plan.
    """
    if isinstance(valor, list):
        return list(valor)
    return valor


class InstantaneaMundo:
    """InstantaneaMundo guarda el estado de los objetos para restaurarlo después.

    ``Simulacion`` crea una instantánea al construirse, con
    ``InstantaneaMundo._capturar()`` (no con el constructor), y en ``_reiniciar()``
    la usa para devolver los objetos al estado guardado, en las mismas instancias:
    son las que reciben las acciones del plan.

    El estado guardado es el inicial del problema: el que tienen los objetos al
    construir el ``Mundo``, no el que tenían al crearse. Los dos solo difieren si
    otro mundo ya los usó.

    No guarda el estado de las acciones ni el de la propia simulación (el reloj,
    el error): ``Simulacion._reiniciar()`` los devuelve siempre al principio de
    una ejecución, con el reloj a 0, sin error y con todas las acciones sin
    empezar (``Accion._reiniciar()``). Las acciones están siempre así al construir
    la simulación, porque ``Mundo`` rechaza una acción que ya empezó en otro mundo.

    Args:
        registros: Para cada objeto (el propio objeto, no una copia), el valor
            de cada uno de sus atributos privados que una simulación puede
            cambiar, indexado por el nombre del atributo.
    """

    def __init__(self, registros: dict[_ObjetoDominio, dict[str, object]]) -> None:
        self._registros = registros

    def __repr__(self) -> str:
        return f"InstantaneaMundo(objetos={len(self._registros)})"

    @classmethod
    def _capturar(
        cls,
        drones: list[Dron],
        cajas: list[Caja],
        personas: list[Persona],
        transportadores: list[Transportador],
    ) -> InstantaneaMundo:
        """Devuelve una instantánea con el estado actual de los objetos del mundo.

        Los brazos no se pasan aparte: se capturan a través de sus drones. Las
        listas no se comprueban aquí: ``Simulacion`` las valida al construirse,
        antes de capturar. ``transportadores`` nunca es ``None``: en un problema
        sin transportadores, ``Simulacion`` pasa una lista vacía.
        """
        registros: dict[_ObjetoDominio, dict[str, object]] = {}

        # Solo se captura el estado que una simulación puede cambiar. Los
        # nombres, los contenidos de las cajas, las capacidades de los
        # transportadores, los brazos de un dron y la localización de una persona
        # se fijan al crear cada objeto y nada los cambia después (sus propiedades
        # son de solo lectura y ningún método de la biblioteca los modifica), así
        # que un reinicio nunca necesita restaurarlos. Lo que al capturar suele
        # estar vacío (las reservas de los brazos y las cargas y descargas en
        # curso) también se captura, para que un reinicio a mitad de una acción
        # lo vacíe.
        for caja in cajas:
            registros[caja] = {
                "_localizacion": caja.localizacion,
                "_estado": caja.estado,
                "_propietario_actual": caja.propietario_actual,
            }

        for dron in drones:
            registros[dron] = {
                "_localizacion": dron.localizacion,
            }
            for brazo in dron.brazos:
                registros[brazo] = {
                    "_caja": brazo.caja,
                    "_transportador": brazo.transportador,
                }

        for transportador in transportadores:
            registros[transportador] = {
                "_localizacion": transportador.localizacion,
                "_cajas_dentro": transportador.cajas_dentro,
                "_cajas_entrantes": list(transportador._cajas_entrantes),
                "_cajas_salientes": list(transportador._cajas_salientes),
                "_propietario_actual": transportador.propietario_actual,
                "_brazo_actual": transportador.brazo_actual,
            }

        for persona in personas:
            registros[persona] = {
                "_necesidades": persona.necesidades,
                "_cajas_poseidas": persona.cajas_poseidas,
            }

        return cls(registros)

    def _restaurar(self) -> None:
        """Restaura el estado guardado en cada objeto capturado.

        Los atributos privados se escriben directamente, no mediante los métodos
        de los objetos, por dos razones. Muchos métodos solo cambian el estado en
        un sentido, el de la ejecución, y no tienen un método inverso:
        ``Persona._anadir_caja_poseida()`` quita una necesidad, pero ninguno la
        devuelve. Además, los que sí servirían tienen efectos o comprobaciones
        propios de la ejecución: ``Dron._mover()`` mueve también lo que lleva el
        dron, y ``Caja._asignar_a()`` exige que la caja esté disponible, así que
        habría que liberarla antes y el orden de las llamadas importaría. La
        instantánea guarda un estado que era coherente en conjunto, así que
        escribirlo atributo a atributo, en cualquier orden, recupera ese estado
        coherente.

        Las listas se escriben como copias (``_copiar_valor()``), para que la
        instantánea sirva para más de un reinicio.
        """
        for objeto_dominio, valores in self._registros.items():
            for atributo, valor in valores.items():
                setattr(objeto_dominio, atributo, _copiar_valor(valor))
