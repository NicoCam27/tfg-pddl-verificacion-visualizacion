from __future__ import annotations

from typing import TYPE_CHECKING, override

from simulador_pddl.acciones.accion import Accion
from simulador_pddl.objetos.utilidades_objetos import (
    _validar_brazo_en_dron,
    _validar_objeto_brazo,
    _validar_objeto_caja,
    _validar_objeto_dron,
    _validar_objeto_transportador,
)

if TYPE_CHECKING:
    from simulador_pddl.objetos import Brazo, Caja, Dron, Transportador, _ObjetoDominio


class PonerCajaEnTransportador(Accion):
    """Acción de poner caja en transportador en el dominio de logística con drones.

    El dron mete la caja que sujeta con uno de sus brazos en un transportador que
    está en su localización. La caja está dentro del transportador cuando
    termina la acción. Desde el inicio, se reserva un hueco en el transportador y
    no se puede coger el transportador.

    Mientras dura, ocupa solo el brazo: el dron puede hacer a la vez otra acción
    con otro brazo, pero no otra con el mismo brazo ni moverse.

    Args:
        dron: El dron que mete la caja en el transportador.
        brazo: El brazo con el que se mete la caja en el transportador (tiene que
            pertenecer al dron).
        caja: La caja que se mete en el transportador (la tiene que sujetar el
            brazo).
        transportador: El transportador en el que se mete la caja (ningún dron
            puede estar sujetándolo, y tiene que tener un hueco libre).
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
        transportador: Transportador,
        inicio_sim: float,
        duracion_sim: float = 1.0,
        desc: str | None = None,
    ) -> None:
        _validar_objeto_dron(dron)
        _validar_objeto_brazo(brazo)
        _validar_objeto_caja(caja)
        _validar_objeto_transportador(transportador)
        _validar_brazo_en_dron(dron, brazo)

        self._dron = dron
        self._brazo = brazo
        self._caja = caja
        self._transportador = transportador

        super().__init__(inicio_sim=inicio_sim, duracion_sim=duracion_sim, desc=desc)

    # ------------------------------------------------------------------
    # Fases de la acción
    # ------------------------------------------------------------------

    @override
    def _iniciar_ejecucion(self) -> str | None:
        """Reserva un hueco del transportador para la caja (``at start``).

        La caja sigue en el brazo y el transportador no se puede coger hasta el
        final de la acción.
        """
        try:
            self._dron._iniciar_poner_caja_en_transportador(
                self._brazo, self._caja, self._transportador
            )
            self._iniciada = True
        except ValueError as e:
            return str(e)
        else:
            return None

    @override
    def _terminar_ejecucion(self) -> None:
        """Saca la caja del brazo y la mete en el transportador (``at end``).

        Desde este momento, el transportador se puede volver a coger.

        No puede fallar: lo que exige la acción se comprueba al empezar y sigue
        siendo cierto hasta el final, así que no hay ningún error que devolver.
        """
        self._dron._terminar_poner_caja_en_transportador(
            self._brazo, self._caja, self._transportador
        )
        self._terminada = True

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def brazo(self) -> Brazo:
        """El brazo con el que se mete la caja en el transportador."""
        return self._brazo

    @property
    def caja(self) -> Caja:
        """La caja que se mete en el transportador."""
        return self._caja

    @property
    def transportador(self) -> Transportador:
        """El transportador en el que se mete la caja."""
        return self._transportador

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoDominio]:
        return {
            "dron": self._dron,
            "brazo": self._brazo,
            "caja": self._caja,
            "transportador": self._transportador,
        }
