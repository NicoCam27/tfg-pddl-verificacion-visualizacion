from __future__ import annotations

from typing import TYPE_CHECKING, override

from simulador_pddl.acciones.accion import Accion
from simulador_pddl.acciones.utilidades_acciones import (
    _validar_localizaciones_distintas,
)
from simulador_pddl.objetos.utilidades_objetos import (
    _validar_objeto_dron,
    _validar_objeto_localizacion,
)

if TYPE_CHECKING:
    from simulador_pddl.objetos import Dron, Localizacion, _ObjetoDominio


class Mover(Accion):
    """Acción de mover en el dominio de logística con drones.

    El dron se desplaza de una localización a otra, llevando consigo lo que
    sujeten sus brazos.

    Mientras dura, ocupa el dron entero: el dron no puede empezar ninguna otra
    acción hasta que termine.

    Args:
        dron: El dron que se mueve.
        origen: La localización de salida (tiene que ser la localización actual
            del dron).
        destino: La localización de llegada (tiene que ser distinta del origen).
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
        origen: Localizacion,
        destino: Localizacion,
        inicio_sim: float,
        duracion_sim: float = 1.0,
        desc: str | None = None,
    ) -> None:
        _validar_objeto_dron(dron)
        _validar_objeto_localizacion(origen, "origen")
        _validar_objeto_localizacion(destino, "destino")
        _validar_localizaciones_distintas(origen, destino)

        self._dron = dron
        self._origen = origen
        self._destino = destino

        super().__init__(inicio_sim=inicio_sim, duracion_sim=duracion_sim, desc=desc)

    # ------------------------------------------------------------------
    # Fases de la acción
    # ------------------------------------------------------------------

    @override
    def _iniciar_ejecucion(self) -> str | None:
        """Comprueba el origen del dron: ``Mover`` no tiene efectos ``at start``.

        Que el dron esté en el origen es una condición ``at start``, así que un
        origen incorrecto falla aquí, en ``inicio_sim``. Todo el efecto se aplica en
        ``_terminar_ejecucion()``. No hace falta reservar nada al inicio:
        ``Simulacion._error_de_solapamiento()`` ya impide que el dron empiece otra
        acción mientras se mueve.
        """
        try:
            self._dron._exigir_en(self._origen)
            self._iniciada = True
        except ValueError as e:
            return str(e)
        else:
            return None

    @override
    def _terminar_ejecucion(self) -> None:
        """Mueve al destino el dron y todo lo que lleva consigo (``at end``).

        No puede fallar: lo que exige la acción se comprueba al empezar y sigue
        siendo cierto hasta el final, así que no hay ningún error que devolver.
        """
        self._dron._mover(self._destino)
        self._terminada = True

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def origen(self) -> Localizacion:
        """La localización de salida."""
        return self._origen

    @property
    def destino(self) -> Localizacion:
        """La localización de llegada."""
        return self._destino

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoDominio]:
        return {
            "dron": self._dron,
            "origen": self._origen,
            "destino": self._destino,
        }
