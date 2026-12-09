from __future__ import annotations

from typing import TYPE_CHECKING, override

from simulador_pddl.acciones.accion import Accion
from simulador_pddl.objetos.utilidades_objetos import (
    _validar_brazo_en_dron,
    _validar_objeto_brazo,
    _validar_objeto_caja,
    _validar_objeto_dron,
)

if TYPE_CHECKING:
    from simulador_pddl.objetos import Brazo, Caja, Dron, _ObjetoDominio


class Soltar(Accion):
    """Acción de soltar en el dominio de logística con drones.

    El dron deja en su localización la caja que sujeta con uno de sus brazos, sin
    entregarla a una persona. La caja vuelve a estar disponible cuando termina la
    acción.

    Mientras dura, ocupa solo el brazo: el dron puede hacer a la vez otra acción
    con otro brazo, pero no otra con el mismo brazo ni moverse.

    Args:
        dron: El dron que sujeta ahora la caja.
        brazo: El brazo que sujeta ahora la caja (tiene que pertenecer al dron).
        caja: La caja que se suelta (la tiene que sujetar el brazo).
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
        inicio_sim: float,
        duracion_sim: float = 1.0,
        desc: str | None = None,
    ) -> None:
        _validar_objeto_dron(dron)
        _validar_objeto_brazo(brazo)
        _validar_objeto_caja(caja)
        _validar_brazo_en_dron(dron, brazo)

        self._dron = dron
        self._brazo = brazo
        self._caja = caja

        super().__init__(inicio_sim=inicio_sim, duracion_sim=duracion_sim, desc=desc)

    # ------------------------------------------------------------------
    # Fases de la acción
    # ------------------------------------------------------------------

    @override
    def _iniciar_ejecucion(self) -> str | None:
        """Comprueba que se puede soltar la caja (``at start``).

        La caja sigue en el brazo hasta el final de la acción.
        """
        try:
            self._dron._iniciar_soltar(self._brazo, self._caja)
            self._iniciada = True
        except ValueError as e:
            return str(e)
        else:
            return None

    @override
    def _terminar_ejecucion(self) -> None:
        """Suelta la caja, que vuelve a estar disponible (``at end``).

        No puede fallar: lo que exige la acción se comprueba al empezar y sigue
        siendo cierto hasta el final, así que no hay ningún error que devolver.
        """
        self._dron._terminar_soltar(self._brazo, self._caja)
        self._terminada = True

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def brazo(self) -> Brazo:
        """El brazo que sujeta ahora la caja."""
        return self._brazo

    @property
    def caja(self) -> Caja:
        """La caja que se suelta."""
        return self._caja

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoDominio]:
        return {"dron": self._dron, "brazo": self._brazo, "caja": self._caja}
