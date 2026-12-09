from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from simulador_pddl.objetos import (
        Contenido,
        Dron,
        Localizacion,
        Persona,
        Transportador,
    )

# Los objetos a los que puede referirse un objetivo: nunca un brazo ni una caja.
type _ObjetoReferenciado = Contenido | Dron | Localizacion | Persona | Transportador


class Objetivo(ABC):
    """Clase base abstracta de los objetivos de un problema.

    Un objetivo es un predicado de la sección ``:goal`` de un problema PDDL. Se
    evalúa sobre el estado actual de los objetos, no sobre una copia.

    Solo la biblioteca define subclases, así que sus métodos son privados. Una
    subclase debe implementar ``objetos``, ``_se_cumple()``, ``_describir()`` y
    ``_explicar_fallo()``. Además, puede sobrescribir ``_validar_alcanzable()``
    si hay estados iniciales en los que no se puede lograr el objetivo.

    Los objetos de cada subclase son propiedades de solo lectura: ``Mundo``
    comprueba los objetivos una sola vez, al construirse, y cambiarlos después
    dejaría sin efecto esas comprobaciones.
    """

    def __str__(self) -> str:
        """Devuelve la descripción del objetivo."""
        return self._describir()

    # ------------------------------------------------------------------
    # Evaluación y descripción
    # ------------------------------------------------------------------

    @abstractmethod
    def _se_cumple(self) -> bool:
        """Devuelve si el objetivo se cumple en este momento.

        ``Simulacion._evaluar_objetivos()`` lo llama al construir y al reiniciar la
        simulación y después de cada suceso (inicio o final de una acción) que se
        aplica sin errores. Cuando el plan termina, la última llamada da el estado
        final, que decide el veredicto. Las anteriores permiten que el informe diga
        cuándo se logró el objetivo y cuándo dejó de cumplirse (``logrado_en`` y
        ``roto_en`` de ``EstadoObjetivo``).
        """

    @abstractmethod
    def _describir(self) -> str:
        """Devuelve lo que exige el objetivo, como una afirmación.

        Es el texto con el que aparece el objetivo en el resumen del informe, en
        el panel lateral de la ventana y en los errores que lanza ``Mundo`` al
        construirse. En minúscula y sin punto final, porque se inserta en otros
        textos, p. ej. ``"el dron dron1 está en la localización deposito"``.
        """

    @abstractmethod
    def _explicar_fallo(self) -> str:
        """Devuelve por qué el objetivo no se cumple en este momento.

        ``EstadoObjetivo`` lo llama cada vez que observa el objetivo y no se
        cumple, y guarda el texto en ``explicacion_fallo``, que el informe y el
        panel lateral muestran debajo del objetivo. Como ``_describir()``, en
        minúscula y sin punto final.
        """

    def _validar_alcanzable(self) -> None:
        """Lanza ``ValueError`` si ningún plan puede lograr el objetivo.

        ``Simulacion`` lo llama al construirse, sobre el estado inicial y después
        de comprobar que los objetos del objetivo se declararon. Por defecto no
        hace nada: un objetivo solo lo sobrescribe si hay estados iniciales en los
        que no se puede lograr, para rechazar el problema en lugar de dar el plan
        por no válido.
        """
        return

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def objetos(self) -> dict[str, _ObjetoReferenciado]:
        """Los objetos del dominio que menciona el objetivo, indexados por su rol.

        Cada rol se llama como el parámetro del constructor que recibe el objeto.
        ``Simulacion`` comprueba con ellos que el objetivo solo menciona objetos
        declarados. Es de solo lectura: se construye a partir de los atributos de
        la subclase en cada llamada, así que cambiar el diccionario devuelto no
        cambia el objetivo.
        """
