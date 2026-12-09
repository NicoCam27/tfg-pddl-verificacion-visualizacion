from __future__ import annotations

from typing import TYPE_CHECKING, override

from simulador_pddl.objetivos.objetivo import Objetivo
from simulador_pddl.objetos.utilidades_objetos import (
    _con_articulo,
    _describir_necesidades,
    _validar_objeto_contenido,
    _validar_objeto_persona,
)

if TYPE_CHECKING:
    from simulador_pddl.objetivos.objetivo import _ObjetoReferenciado
    from simulador_pddl.objetos import Contenido, Persona


class PersonaTieneContenido(Objetivo):
    """Objetivo persona tiene contenido del dominio de logística con drones.

    Se cumple cuando la persona posee al menos una caja con ``contenido``. Una
    persona empieza sin cajas y solo posee las que se le entregan, así que el
    objetivo se logra cuando termina un ``EntregarCaja`` (``at end``) con una caja
    de ese contenido. Como ``EntregarCaja`` solo entrega cajas con algo que la
    persona necesita, ``Mundo`` rechaza el objetivo si ``contenido`` no es una de
    sus necesidades: ningún plan podría lograrlo.

    Args:
        persona: La persona que tiene que poseer la caja.
        contenido: El contenido que tiene que tener la caja, p. ej.
            ``Contenido("comida")``.
    """

    def __init__(self, persona: Persona, contenido: Contenido) -> None:
        _validar_objeto_persona(persona)
        _validar_objeto_contenido(contenido)

        self._persona = persona
        self._contenido = contenido

    def __repr__(self) -> str:
        return f"PersonaTieneContenido({self._persona!r}, {self._contenido!r})"

    # ------------------------------------------------------------------
    # Evaluación y descripción
    # ------------------------------------------------------------------

    @override
    def _se_cumple(self) -> bool:
        return any(
            caja.contenido == self._contenido for caja in self._persona.cajas_poseidas
        )

    @override
    def _describir(self) -> str:
        return (
            f"{_con_articulo(self._persona)} posee una caja con "
            f"{_con_articulo(self._contenido)}"
        )

    @override
    def _explicar_fallo(self) -> str:
        cajas_poseidas = self._persona.cajas_poseidas

        if not cajas_poseidas:
            return f"{_con_articulo(self._persona)} no posee ninguna caja"

        # Se muestra el contenido de cada caja porque la persona puede necesitar
        # varios contenidos: puede haber recibido cajas con uno de ellos y no con
        # el que pide el objetivo. Este método solo se llama si el objetivo no se
        # cumple, así que ninguna caja tiene ese contenido.
        texto_cajas = ", ".join(
            f"{caja.nombre} ('{caja.contenido}')" for caja in cajas_poseidas
        )

        if len(cajas_poseidas) == 1:
            return (
                f"{_con_articulo(self._persona)} posee la caja {texto_cajas}, "
                f"que no tiene {_con_articulo(self._contenido)}"
            )
        return (
            f"{_con_articulo(self._persona)} posee las cajas {texto_cajas}, "
            f"pero ninguna tiene {_con_articulo(self._contenido)}"
        )

    @override
    def _validar_alcanzable(self) -> None:
        """Lanza ``ValueError`` si la persona no necesita ``contenido``.

        Una persona solo recibe cajas con algo que necesita, y sus necesidades
        nunca aumentan, así que sin esa necesidad el objetivo solo se puede
        cumplir si ya se cumple (la persona posee ya una caja con ``contenido``).
        Como una persona empieza sin cajas, eso solo ocurre si el mundo se
        construye sobre objetos que otro mundo ya usó. En ese caso el objetivo está
        logrado, así que no se rechaza como inalcanzable.
        """
        if self._se_cumple() or self._contenido in self._persona.necesidades:
            return

        msg_objetivo_inalcanzable = (
            f"el objetivo {self._describir()!r} no se puede lograr: "
            f"{_con_articulo(self._persona)} "
            f"{_describir_necesidades(self._persona.necesidades)}, y solo se le "
            "pueden entregar cajas con algo que necesita"
        )
        raise ValueError(msg_objetivo_inalcanzable)

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def persona(self) -> Persona:
        """La persona que tiene que poseer la caja."""
        return self._persona

    @property
    def contenido(self) -> Contenido:
        """El contenido que tiene que tener una de las cajas de la persona."""
        return self._contenido

    @property
    @override
    def objetos(self) -> dict[str, _ObjetoReferenciado]:
        return {"persona": self._persona, "contenido": self._contenido}
