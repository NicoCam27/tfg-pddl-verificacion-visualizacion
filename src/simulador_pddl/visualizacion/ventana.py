"""El bucle de la ventana de pygame de la simulación visual."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from simulador_pddl.visualizacion.panel_control import PanelControl
from simulador_pddl.visualizacion.panel_lateral import PanelLateral
from simulador_pddl.visualizacion.renderizador import Renderizador

if TYPE_CHECKING:
    from simulador_pddl.acciones.accion import Accion
    from simulador_pddl.simulacion.simulacion import Simulacion
    from simulador_pddl.visualizacion.panel_control import _ComandoPanel


def _ejecutar_ventana(
    simulacion: Simulacion, ancho: int | None, alto: int | None, titulo: str, fps: int
) -> None:
    """Abre la ventana, muestra en ella ``simulacion`` y vuelve al cerrarla.

    Solo la llama ``Mundo.simulacion_visual()``, que ya ha comprobado los
    argumentos. Crea el ``Renderizador``, el ``PanelControl`` y el
    ``PanelLateral``. En cada fotograma, envía cada evento de pygame al
    renderizador (un cambio de tamaño), al panel lateral (su botón, sus pestañas,
    el desplazamiento de la lista de cada pestaña y las acciones del plan) o al
    panel de control (los botones y el deslizador), avanza la simulación, si se
    está reproduciendo, el tiempo real transcurrido multiplicado por la velocidad
    del deslizador, y dibuja el mundo, los dos paneles y, por último, la ayuda
    emergente.
    """
    # pygame se arranca aquí porque lo necesitan las tres clases: el renderizador
    # para abrir la ventana y los paneles para crear sus fuentes. Todo lo demás va
    # dentro del try, para que pygame se apague aunque falle la construcción de un
    # panel.
    pygame.init()
    try:
        renderizador = Renderizador(ancho=ancho, alto=alto, titulo=titulo)
        renderizador._poner_localizaciones(simulacion._localizaciones)

        control = PanelControl(renderizador._ancho, renderizador._alto)
        # El renderizador reserva el alto del panel para no dibujar el mundo
        # debajo.
        renderizador._reservar_panel_control(control._alto_panel)
        # El panel lateral empieza cerrado, pero su botón ya ocupa la esquina
        # superior derecha del mundo.
        lateral = PanelLateral(
            renderizador._ancho, renderizador._alto, control._alto_panel
        )
        renderizador._reservar_panel_lateral(
            lateral._ancho_ocupado, lateral._ancho_esquina
        )
        # "Reproducir" se crea activado, pero puede no quedar nada que reproducir
        # (p. ej. si simulacion_texto() ya ejecutó el plan). Se iguala aquí al
        # estado de la simulación para que el primer fotograma ya lo respete.
        control._boton_reproducir._activado = simulacion._puede_reproducir
        reloj = pygame.time.Clock()

        en_curso = True
        while en_curso:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    en_curso = False
                    break

                # Un cambio de tamaño lo gestiona el renderizador. Después se
                # recolocan los dos paneles, que conservan la velocidad elegida y
                # si el panel lateral está abierto, y el renderizador les reserva
                # su nuevo tamaño, que cambia con el de la ventana.
                if renderizador._gestionar_evento(evento):
                    control._redimensionar(renderizador._ancho, renderizador._alto)
                    renderizador._reservar_panel_control(control._alto_panel)
                    lateral._redimensionar(
                        renderizador._ancho, renderizador._alto, control._alto_panel
                    )
                    renderizador._reservar_panel_lateral(
                        lateral._ancho_ocupado, lateral._ancho_esquina
                    )
                    continue

                # Al abrir o cerrar el panel lateral, cambia el ancho del mundo.
                if lateral._gestionar_evento(evento):
                    renderizador._reservar_panel_lateral(
                        lateral._ancho_ocupado, lateral._ancho_esquina
                    )
                    continue

                # Al pulsar una acción de la lista del plan, la simulación salta a
                # su inicio.
                accion = lateral._accion_pulsada(evento)
                if accion is not None:
                    _saltar_a_accion(simulacion, accion)
                    continue

                _aplicar_comando(simulacion, control._gestionar_evento(evento))

            # El break anterior solo sale del for: este sale también del while,
            # sin actualizar ni dibujar otro fotograma.
            if not en_curso:
                break

            # tick() espera lo necesario para no pasar de fps y devuelve los
            # milisegundos reales desde el fotograma anterior. Se usa tiempo real
            # para que solo el deslizador acelere o frene la simulación.
            dt = reloj.tick(fps) / 1000.0

            simulacion._velocidad = control._deslizador._valor
            simulacion._actualizar(dt)

            # "Reproducir" se atenúa cuando no hay nada que reproducir (el plan ha
            # terminado o ha fallado una acción), para que se vea sin pulsarlo.
            control._boton_reproducir._activado = simulacion._puede_reproducir

            renderizador._dibujar(simulacion)
            control._dibujar(renderizador._pantalla, simulacion)
            lateral._dibujar(renderizador._pantalla, simulacion)
            # La ayuda emergente se dibuja la última, para que quede encima del
            # botón del panel lateral cuando está cerrado y del mensaje de error.
            renderizador._dibujar_ayuda()

            pygame.display.flip()
    finally:
        pygame.quit()


def _aplicar_comando(simulacion: Simulacion, comando: _ComandoPanel | None) -> None:
    """Aplica el comando de un botón del panel de control, si lo hay.

    ``comando`` solo es ``"reproducir"`` si queda algo que reproducir: si no, el
    botón está desactivado y ``PanelControl`` no cuenta el clic.
    """
    if comando == "reproducir":
        simulacion._reproducir()
    elif comando == "pausar":
        simulacion._pausar()
    elif comando == "reiniciar":
        # Es lo mismo que hace Mundo.reiniciar(): si un día hiciera algo más,
        # habría que hacerlo también aquí.
        simulacion._reiniciar()


def _saltar_a_accion(simulacion: Simulacion, accion: Accion) -> None:
    """Lleva la simulación al instante en que empieza ``accion``, en pausa.

    Reinicia la simulación y la avanza hasta ese instante, así que ``accion``
    queda recién empezada, con todo lo anterior ya aplicado. Si una acción
    anterior falla, la simulación se detiene en ella. Reinicia siempre, también
    cuando bastaría con avanzar porque la acción es posterior al instante actual:
    el resultado es el mismo, porque lo que pasa en un instante no depende de cómo
    se ha llegado a él. Así no hay que distinguir si la acción ya ha empezado
    (habría que volver atrás) o si el plan ya ha fallado (no se podría avanzar).
    """
    simulacion._reiniciar()
    simulacion._avanzar_hasta(accion.inicio_sim)
