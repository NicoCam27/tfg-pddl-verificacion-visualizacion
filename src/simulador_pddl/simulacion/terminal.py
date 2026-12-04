"""La ejecución de un plan en la terminal, sin pygame."""

from __future__ import annotations

import logging
import math
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from simulador_pddl.simulacion.simulacion import Simulacion
    from simulador_pddl.simulacion.verificacion import InformeVerificacion


def _ejecutar_en_terminal(simulacion: Simulacion) -> InformeVerificacion:
    """Ejecuta el plan en la terminal, imprimiendo cada inicio y final de acción.

    Solo la llama ``Mundo.simulacion_texto()``. Si una acción falla, imprime
    también una línea ``NO INICIA`` o ``NO TERMINA`` con ella, en el instante en que
    falló, antes del error.

    Returns:
        El ``InformeVerificacion`` de la ejecución. Su veredicto nunca es
        ``"INCOMPLETO"``, porque la ejecución siempre llega al final del plan o se
        detiene en la primera acción que falla.
    """
    # Los drones narran mediante logging, no con print(), para que la biblioteca no
    # diga nada cuando la usa otro código. Esta función es para la terminal, así
    # que activa esa narración. basicConfig no hace nada si quien llama ya ha
    # configurado logging.
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)

    # Solo durante esta ejecución: al terminar vuelven a None, para que una
    # ejecución posterior con otro método no imprima nada en la terminal.
    simulacion._al_iniciar_accion = lambda accion: print(
        f"[t={simulacion._tiempo_simulacion:6.2f}s] INICIA  {accion.desc}"
    )
    simulacion._al_terminar_accion = lambda accion: print(
        f"[t={simulacion._tiempo_simulacion:6.2f}s] TERMINA {accion.desc}"
    )

    try:
        print(f"Simulación preparada: {len(simulacion._acciones)} acciones")

        # Sin ventana no hay fotogramas que animar, así que no hace falta avanzar
        # por tics: la ejecución va de suceso en suceso, cada uno en su instante
        # exacto, hasta que termina el plan o falla una acción.
        simulacion._avanzar_hasta(math.inf)

        accion_fallida = simulacion._accion_fallida
        if accion_fallida is not None:
            # La acción que falla no se narra como INICIA ni como TERMINA, porque
            # esas líneas solo se imprimen cuando el suceso se aplica. Se narra
            # aquí, en el instante en que falló: si había empezado, lo que no pudo
            # hacer es terminar.
            fase = "NO TERMINA" if accion_fallida.iniciada else "NO INICIA"
            print(
                f"[t={simulacion._tiempo_simulacion:6.2f}s] {fase} "
                f"{accion_fallida.desc}"
            )
            print(f"\nError en la simulación: {simulacion._error}")
        else:
            print(f"\nEjecución terminada en t={simulacion._tiempo_simulacion:.2f}s")

        informe = simulacion._crear_informe()

        print()
        print(informe.resumen())

        return informe
    finally:
        simulacion._al_iniciar_accion = None
        simulacion._al_terminar_accion = None
