"""simulacion: El motor que ejecuta y verifica un plan.

``Mundo`` es el punto de entrada público de la biblioteca. Sus métodos que
ejecutan el plan devuelven un ``InformeVerificacion``. El paquete exporta los dos
tipos del informe, que son de solo lectura:

    InformeVerificacion: el informe de una ejecución, con su veredicto
        (``informe.veredicto``).
    EstadoObjetivo: si un objetivo se cumple y, si no, por qué, y cuándo se
        logró y dejó de cumplirse por última vez (``informe.estados_objetivos``).

Por debajo, ``Mundo`` usa ``Simulacion`` (``simulacion.simulacion``), que
comprueba el problema y el plan al construirse y, cuando ``Mundo`` se lo pide,
aplica sus acciones a lo largo del tiempo y construye el informe. ``Simulacion``
usa a su vez ``InstantaneaMundo`` (``simulacion.instantanea``), que captura el estado
del mundo al construir la simulación para que ``Mundo.reiniciar()`` pueda volver a
él. ``Simulacion`` solo la usa ``Mundo``, e ``InstantaneaMundo`` solo la usa
``Simulacion``, así que el paquete no exporta ninguna de las dos.
"""

from simulador_pddl.simulacion.verificacion import EstadoObjetivo, InformeVerificacion

__all__ = [
    "EstadoObjetivo",
    "InformeVerificacion",
]
