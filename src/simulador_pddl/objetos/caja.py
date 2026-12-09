from __future__ import annotations

from typing import TYPE_CHECKING

from simulador_pddl.objetos.utilidades_objetos import (
    _con_articulo,
    _con_preposicion_a,
    _validar_objeto_contenido,
    _validar_objeto_localizacion,
)
from simulador_pddl.tipos_basicos import _validar_cadena

if TYPE_CHECKING:
    from simulador_pddl.objetos.contenido import Contenido
    from simulador_pddl.objetos.dron import Dron
    from simulador_pddl.objetos.localizacion import Localizacion
    from simulador_pddl.objetos.persona import Persona
    from simulador_pddl.objetos.transportador import Transportador


class Caja:
    """Caja representa una caja en el dominio de logística con drones.

    Una caja puede estar disponible en una localización, sujeta por el brazo de
    un dron, dentro de un transportador o entregada a una persona: ``estado`` y
    ``propietario_actual`` dicen en qué situación está y quién la tiene. Se mueve
    con quien la lleva, así que siempre tiene una localización. Se compara por
    identidad, así que las acciones tienen que usar este mismo objeto, no otro
    creado con el mismo nombre.

    Args:
        nombre: El nombre de la caja en el dominio.
        localizacion: La localización donde empieza la caja.
        contenido: Lo que contiene la caja, p. ej. ``Contenido("comida")``. La
            caja solo se puede entregar a una persona que lo necesite.
    """

    DISPONIBLE = "disponible"
    TRANSPORTADA = "transportada"
    ENTREGADA = "entregada"

    def __init__(
        self, nombre: str, localizacion: Localizacion, contenido: Contenido
    ) -> None:
        _validar_cadena(nombre, "nombre")
        _validar_objeto_localizacion(localizacion)
        _validar_objeto_contenido(contenido)

        self._nombre = nombre
        self._localizacion = localizacion
        self._contenido = contenido
        self._estado = self.DISPONIBLE
        self._propietario_actual: Dron | Transportador | Persona | None = None

    def __repr__(self) -> str:
        return f"Caja({self._nombre!r})"

    def __str__(self) -> str:
        propietario_actual = (
            self._propietario_actual.nombre
            if self._propietario_actual is not None
            else None
        )
        return (
            f"Caja(nombre={self._nombre}, localizacion={self._localizacion}, "
            f"contenido={self._contenido}, estado={self._estado}, "
            f"propietario_actual={propietario_actual})"
        )

    # ------------------------------------------------------------------
    # Propietario
    # ------------------------------------------------------------------

    def _asignar_a(self, propietario: Dron | Transportador) -> None:
        """Asigna la caja a un dron o a un transportador, si está disponible.

        Raises:
            ValueError: Si la caja no estaba disponible.
        """
        if self._estado != self.DISPONIBLE:
            msg_propietario_caja = (
                f"{_con_articulo(self)} no se puede coger, "
                f"pertenece {_con_preposicion_a(self._describir_propietario())}"
            )
            raise ValueError(msg_propietario_caja)

        self._estado = self.TRANSPORTADA
        self._propietario_actual = propietario

    def _entregar_a(self, persona: Persona) -> None:
        """Entrega la caja a una persona: desde ahora la persona es su propietaria.

        Aquí no se comprueba nada: la caja tiene que estar disponible y en la
        localización de la persona. Lo garantiza ``Dron._terminar_entregar_caja()``,
        que llega aquí a través de ``Persona._anadir_caja_poseida()``.
        """
        self._estado = self.ENTREGADA
        self._propietario_actual = persona

    def _liberar(self) -> None:
        """Deja la caja disponible otra vez.

        Aquí no se comprueba nada: la caja se libera siempre de su propietario
        actual, que es el dron cuyo brazo la sujeta o el transportador que la
        tiene dentro.
        """
        self._estado = self.DISPONIBLE
        self._propietario_actual = None

    def _describir_propietario(self) -> str:
        """Devuelve el propietario actual con su tipo, p. ej. ``"el dron dron1"``.

        Lo usan los mensajes de error, porque nombran cada objeto con su tipo, y
        siempre con una caja que no está disponible, así que tiene propietario.
        Si no lo tuviera, devolvería ``"nadie"``.
        """
        if self._propietario_actual is None:
            return "nadie"
        return _con_articulo(self._propietario_actual)

    # ------------------------------------------------------------------
    # Movimiento
    # ------------------------------------------------------------------

    def _mover(self, destino: Localizacion) -> None:
        """Cambia la localización de la caja.

        Aquí no se comprueba nada. La caja solo se mueve con su propietario: la
        mueven ``Dron._mover()``, si la sujeta un brazo del dron, o
        ``Transportador._mover()``, si está dentro del transportador. Los dos
        cambian antes su propia localización, así que la caja acaba donde está
        su propietario.
        """
        self._localizacion = destino

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def nombre(self) -> str:
        """El nombre de la caja."""
        return self._nombre

    @property
    def localizacion(self) -> Localizacion:
        """La localización donde está ahora la caja."""
        return self._localizacion

    @property
    def contenido(self) -> Contenido:
        """Lo que contiene la caja, p. ej. ``Contenido("comida")``."""
        return self._contenido

    @property
    def estado(self) -> str:
        """El estado de la caja: ``DISPONIBLE``, ``TRANSPORTADA`` o ``ENTREGADA``.

        ``DISPONIBLE``: en una localización, sin propietario. ``TRANSPORTADA``:
        la sujeta el brazo de un dron o está dentro de un transportador (también
        cuando nadie lleva el transportador). ``ENTREGADA``: la posee una persona.
        """
        return self._estado

    @property
    def propietario_actual(self) -> Dron | Transportador | Persona | None:
        """El propietario de la caja, o ``None`` si la caja está disponible.

        El propietario es el dron que sujeta la caja con uno de sus brazos, el
        transportador en el que está la caja, o la persona a la que se entregó.
        """
        return self._propietario_actual
