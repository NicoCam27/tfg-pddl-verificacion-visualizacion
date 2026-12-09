from __future__ import annotations

from typing import TYPE_CHECKING

from simulador_pddl.objetos.contenido import Contenido
from simulador_pddl.objetos.utilidades_objetos import (
    _validar_necesidades,
    _validar_objeto_localizacion,
)
from simulador_pddl.tipos_basicos import _validar_cadena

if TYPE_CHECKING:
    from simulador_pddl.objetos.caja import Caja
    from simulador_pddl.objetos.localizacion import Localizacion


class Persona:
    """Persona representa una persona en el dominio de logística con drones.

    Una persona no se mueve de su localización y tiene necesidades, que se
    cubren entregándole cajas: solo se le puede entregar una caja con algo que
    necesita, y entonces ese contenido sale de ``necesidades`` y la caja queda en
    ``cajas_poseidas``. Se compara por identidad, así que las acciones y los
    objetivos tienen que usar este mismo objeto, no otro creado con el mismo
    nombre.

    Args:
        nombre: El nombre de la persona en el dominio.
        localizacion: La localización donde está la persona.
        necesidades: Opcional. El contenido que necesita la persona, o una lista o
            una tupla de contenidos sin repeticiones. Por defecto, la persona no
            necesita nada. En todos los casos, ``necesidades`` devuelve una lista.
    """

    def __init__(
        self,
        nombre: str,
        localizacion: Localizacion,
        necesidades: Contenido | list[Contenido] | tuple[Contenido, ...] | None = None,
    ) -> None:
        _validar_cadena(nombre, "nombre")
        _validar_objeto_localizacion(localizacion)
        _validar_necesidades(necesidades)

        self._nombre = nombre
        self._localizacion = localizacion

        # Las necesidades se guardan en una lista propia de la persona, para que
        # los cambios posteriores en la lista de quien llama no la afecten.
        if necesidades is None:
            self._necesidades: list[Contenido] = []
        elif isinstance(necesidades, Contenido):
            self._necesidades = [necesidades]
        else:
            self._necesidades = list(necesidades)

        self._cajas_poseidas: list[Caja] = []

    def __repr__(self) -> str:
        return f"Persona({self._nombre!r})"

    def __str__(self) -> str:
        necesidades = [necesidad.nombre for necesidad in self._necesidades]
        cajas_poseidas = [caja.nombre for caja in self._cajas_poseidas]
        return (
            f"Persona(nombre={self._nombre}, localizacion={self._localizacion}, "
            f"necesidades={necesidades}, cajas_poseidas={cajas_poseidas})"
        )

    # ------------------------------------------------------------------
    # Cajas que posee
    # ------------------------------------------------------------------

    def _anadir_caja_poseida(self, caja: Caja) -> None:
        """Entrega la caja a la persona y quita su contenido de las necesidades.

        Aquí no se comprueba nada: quien llama se asegura de que la persona
        necesita el contenido de la caja.
        """
        self._cajas_poseidas.append(caja)
        caja._entregar_a(self)
        self._necesidades.remove(caja.contenido)

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def nombre(self) -> str:
        """El nombre de la persona."""
        return self._nombre

    @property
    def localizacion(self) -> Localizacion:
        """La localización donde está la persona."""
        return self._localizacion

    @property
    def necesidades(self) -> list[Contenido]:
        """Lo que la persona aún necesita, como copia de la lista interna."""
        return list(self._necesidades)

    @property
    def cajas_poseidas(self) -> list[Caja]:
        """Las cajas entregadas a la persona, como copia de la lista interna."""
        return list(self._cajas_poseidas)
