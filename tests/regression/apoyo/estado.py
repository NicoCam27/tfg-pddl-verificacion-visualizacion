"""El estado completo de los objetos, para comprobar que no cambia o que se restaura."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence


def estado_de(objetos: Sequence[object]) -> list[dict[str, Any]]:
    """Devuelve todos los atributos de cada objeto, con las listas copiadas.

    La ejecución cambia las listas dentro del propio objeto. Sin copiarlas, el estado
    devuelto cambiaría con ellas, y compararlo después no detectaría nada.
    """
    return [
        {
            atributo: list(valor) if isinstance(valor, list) else valor
            for atributo, valor in vars(objeto).items()
        }
        for objeto in objetos
    ]
