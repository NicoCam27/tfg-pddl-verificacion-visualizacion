"""visualizacion: La ventana de pygame de la simulación visual.

``Renderizador`` dibuja en la ventana las localizaciones, los drones, las cajas,
las personas y los transportadores de una ``Simulacion``, el mensaje de error si
falla una acción y, al pasar el ratón por encima de las cajas, los
transportadores o las personas, una ayuda con sus detalles.

``PanelControl`` es la barra de la parte inferior de la ventana, con los botones
de reproducir, pausar y reiniciar, el deslizador de velocidad y dos líneas de
texto (el recuento de acciones y una línea de estado, con la última acción que empezó).

``PanelLateral`` es el panel plegable del lado derecho, que se abre con un botón
en la esquina superior derecha y muestra el tiempo simulado, el estado del plan,
cuántos objetivos se cumplen y tres pestañas: las acciones del plan, que se
pueden pulsar para saltar a su inicio, los objetivos y los objetos.

``ventana.py`` tiene el bucle de la ventana, que crea los tres, reparte los
eventos, avanza la simulación y dibuja cada fotograma. Lo llama
``Mundo.simulacion_visual()``.

``utilidades_visualizacion.py`` reúne las medidas que valen para toda la ventana
(sus tamaños, los límites de su escala y los mínimos de lo que se pulsa y del
texto), para tenerlas en un solo sitio, y lo que usa más de una de las tres
clases: la función que calcula la escala de la ventana, la que dice cómo va una
acción del plan, ``Boton`` y las funciones que acortan un texto y describen una
caja. Los colores compartidos están en ``colores.py``.

Solo ``ventana.py`` crea las tres clases, así que el paquete no exporta nada. Todos
sus módulos salvo ``colores.py`` importan pygame, y por eso ``Mundo`` solo importa
``ventana.py`` dentro de ``simulacion_visual()``.
"""

__all__: list[str] = []
