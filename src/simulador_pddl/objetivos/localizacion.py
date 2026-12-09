from __future__ import annotations

from typing import TYPE_CHECKING, override

from simulador_pddl.objetivos.objetivo import Objetivo
from simulador_pddl.objetos import Dron, Transportador
from simulador_pddl.objetos.utilidades_objetos import (
    _con_articulo,
    _validar_objeto_dron,
    _validar_objeto_localizacion,
    _validar_objeto_transportador,
)

if TYPE_CHECKING:
    from simulador_pddl.objetivos.objetivo import _ObjetoReferenciado
    from simulador_pddl.objetos import Localizacion


class EnLocalizacion[T: (Dron, Transportador)](Objetivo):
    """Clase base de los objetivos sobre la localización de un objeto.

    Se cumple cuando el objeto está en ``localizacion``. Una subclase debe
    validar su objeto antes de llamar a ``EnLocalizacion.__init__()``, que solo
    valida la localización, porque solo la subclase sabe qué tipo de objeto
    acepta. Además, debe implementar ``objetos``.

    Args:
        objeto_dominio: El dron o el transportador cuya localización se comprueba.
        localizacion: La localización donde tiene que estar el objeto al final
            del plan.
    """

    def __init__(self, objeto_dominio: T, localizacion: Localizacion) -> None:
        _validar_objeto_localizacion(localizacion)

        self._objeto_dominio: T = objeto_dominio
        self._localizacion = localizacion

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}({self._objeto_dominio!r}, {self._localizacion!r})"
        )

    # ------------------------------------------------------------------
    # Evaluación y descripción
    # ------------------------------------------------------------------

    @override
    def _se_cumple(self) -> bool:
        return self._objeto_dominio.localizacion == self._localizacion

    @override
    def _describir(self) -> str:
        return (
            f"{_con_articulo(self._objeto_dominio)} está en "
            f"{_con_articulo(self._localizacion)}"
        )

    @override
    def _explicar_fallo(self) -> str:
        return (
            f"{_con_articulo(self._objeto_dominio)} está en "
            f"{_con_articulo(self._objeto_dominio.localizacion)}, no en "
            f"{_con_articulo(self._localizacion)}"
        )

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def localizacion(self) -> Localizacion:
        """La localización donde tiene que estar el objeto al final del plan."""
        return self._localizacion


class DronEnLocalizacion(EnLocalizacion[Dron]):
    """Objetivo dron en localización del dominio de logística con drones.

    Se cumple cuando el dron está en ``localizacion``. Un dron que vuela sigue en
    su origen hasta que termina el movimiento, porque ``Mover`` y
    ``MoverTransportador`` cambian su localización al final (``at end``).

    Args:
        dron: El dron cuya localización se comprueba.
        localizacion: La localización donde tiene que estar el dron al final del
            plan.
    """

    def __init__(self, dron: Dron, localizacion: Localizacion) -> None:
        _validar_objeto_dron(dron)
        super().__init__(dron, localizacion)

    @property
    def dron(self) -> Dron:
        """El dron cuya localización se comprueba."""
        return self._objeto_dominio

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoReferenciado]:
        return {"dron": self._objeto_dominio, "localizacion": self._localizacion}


class TransportadorEnLocalizacion(EnLocalizacion[Transportador]):
    """Objetivo transportador en localización del dominio de logística con drones.

    Se cumple cuando el transportador está en ``localizacion``. Un transportador
    que un dron lleva consigo sigue en su origen hasta que termina el
    movimiento, porque ``Mover`` y ``MoverTransportador`` cambian su
    localización al final (``at end``).

    Args:
        transportador: El transportador cuya localización se comprueba.
        localizacion: La localización donde tiene que estar el transportador al
            final del plan.
    """

    def __init__(
        self, transportador: Transportador, localizacion: Localizacion
    ) -> None:
        _validar_objeto_transportador(transportador)
        super().__init__(transportador, localizacion)

    @property
    def transportador(self) -> Transportador:
        """El transportador cuya localización se comprueba."""
        return self._objeto_dominio

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoReferenciado]:
        return {
            "transportador": self._objeto_dominio,
            "localizacion": self._localizacion,
        }
