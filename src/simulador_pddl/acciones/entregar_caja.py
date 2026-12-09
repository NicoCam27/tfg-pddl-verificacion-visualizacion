from __future__ import annotations

from typing import TYPE_CHECKING, override

from simulador_pddl.acciones.accion import Accion
from simulador_pddl.objetos.utilidades_objetos import (
    _validar_brazo_en_dron,
    _validar_objeto_brazo,
    _validar_objeto_caja,
    _validar_objeto_dron,
    _validar_objeto_persona,
)

if TYPE_CHECKING:
    from simulador_pddl.objetos import Brazo, Caja, Dron, Persona, _ObjetoDominio


class EntregarCaja(Accion):
    """Acción de entregar caja en el dominio de logística con drones.

    El dron entrega la caja que sujeta con uno de sus brazos a una persona que
    está en su localización. La persona tiene la caja cuando termina la acción.

    Mientras dura, ocupa solo el brazo: el dron puede hacer a la vez otra acción
    con otro brazo, pero no otra con el mismo brazo ni moverse.

    Args:
        dron: El dron que entrega la caja.
        brazo: El brazo que sujeta ahora la caja (tiene que pertenecer al dron).
        caja: La caja que se entrega (la tiene que sujetar el brazo).
        persona: La persona que recibe la caja (tiene que necesitar su contenido).
        inicio_sim: El instante de la simulación en el que empieza la acción.
            Tiene que ser un número finito, 0 o mayor. En un plan clásico, el
            índice del paso.
        duracion_sim: Opcional. La duración de la acción en la simulación.
            Tiene que ser un número finito mayor que 0. Por defecto es 1, la
            duración de un paso en un plan clásico.
        desc: Opcional. Una descripción de la acción que se muestra al usuario.
            Si es ``None`` (por defecto), se genera automáticamente.
    """

    def __init__(
        self,
        dron: Dron,
        brazo: Brazo,
        caja: Caja,
        persona: Persona,
        inicio_sim: float,
        duracion_sim: float = 1.0,
        desc: str | None = None,
    ) -> None:
        _validar_objeto_dron(dron)
        _validar_objeto_brazo(brazo)
        _validar_objeto_caja(caja)
        _validar_objeto_persona(persona)
        _validar_brazo_en_dron(dron, brazo)

        self._dron = dron
        self._brazo = brazo
        self._caja = caja
        self._persona = persona

        super().__init__(inicio_sim=inicio_sim, duracion_sim=duracion_sim, desc=desc)

    # ------------------------------------------------------------------
    # Fases de la acción
    # ------------------------------------------------------------------

    @override
    def _iniciar_ejecucion(self) -> str | None:
        """Comprueba que la caja se puede entregar (``at start``).

        La caja sigue en el brazo hasta el final de la acción.
        """
        try:
            self._dron._iniciar_entregar_caja(self._brazo, self._caja, self._persona)
            self._iniciada = True
        except ValueError as e:
            return str(e)
        else:
            return None

    @override
    def _terminar_ejecucion(self) -> str | None:
        """Entrega la caja a la persona y deja libre el brazo (``at end``)."""
        try:
            self._dron._terminar_entregar_caja(self._brazo, self._caja, self._persona)
            self._terminada = True
        except ValueError as e:
            return str(e)
        else:
            return None

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def brazo(self) -> Brazo:
        """El brazo que sujeta ahora la caja."""
        return self._brazo

    @property
    def caja(self) -> Caja:
        """La caja que se entrega."""
        return self._caja

    @property
    def persona(self) -> Persona:
        """La persona que recibe la caja."""
        return self._persona

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoDominio]:
        return {
            "dron": self._dron,
            "brazo": self._brazo,
            "caja": self._caja,
            "persona": self._persona,
        }
