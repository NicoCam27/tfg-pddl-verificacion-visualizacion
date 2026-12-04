from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

import pygame

from simulador_pddl.visualizacion.colores import _COLOR_TEXTO
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _EN_EJECUCION,
    _FALLIDA,
    _INTERRUMPIDA,
    _LADO_MINIMO_PULSABLE,
    _SIN_EMPEZAR,
    _TERMINADA,
    Boton,
    _clase_accion,
    _escala_ventana,
    _tamano_fuente,
    _truncar,
)

if TYPE_CHECKING:
    from simulador_pddl.simulacion.simulacion import Simulacion

# Los colores que solo usa el panel de control. Los que comparte con otras partes
# de la ventana están en colores.py.
_COLOR_BARRA_DESLIZADOR = (50, 50, 50)
_COLOR_MARCA_DESLIZADOR = (110, 110, 110)
_COLOR_MANDO_DESLIZADOR = (70, 130, 255)

# Medidas del deslizador, en píxeles.
_GROSOR_BARRA_DESLIZADOR = 4
_GROSOR_MARCA_DESLIZADOR = 1
# Espacio entre el mando y la etiqueta de velocidad.
_SEPARACION_ETIQUETA_DESLIZADOR = 6

# Espacio entre las dos líneas de texto del panel, en píxeles.
_INTERLINEADO_PANEL = 4


def _texto_recuento_acciones(simulacion: Simulacion) -> str:
    """Devuelve cuántas acciones del plan hay en cada estado, como texto.

    Clasifica cada acción con ``_clase_accion()``, como la lista del plan del panel
    lateral. Mientras no falla ninguna acción, da las pendientes, las que están en
    curso y las terminadas. Si falla una, ninguna sigue en curso: da las
    interrumpidas y la que falló.
    """
    cuentas = Counter(
        _clase_accion(accion, simulacion) for accion in simulacion._acciones
    )
    if cuentas[_FALLIDA]:
        empezadas = (
            f"Interrumpidas: {cuentas[_INTERRUMPIDA]} | Fallida: {cuentas[_FALLIDA]}"
        )
    else:
        empezadas = f"En curso: {cuentas[_EN_EJECUCION]}"
    return (
        f"Pendientes: {cuentas[_SIN_EMPEZAR]} | {empezadas} | "
        f"Terminadas: {cuentas[_TERMINADA]}/{len(simulacion._acciones)}"
    )


def _texto_estado(simulacion: Simulacion) -> str:
    """Devuelve la línea de estado: la descripción de la última acción que empezó.

    Las acciones empiezan en orden temporal y, en el mismo instante, en el orden
    del plan, así que la última es la que empezó más tarde y, si empataron, la que
    va después en el plan. Si todavía no ha empezado ninguna, devuelve
    ``"Simulación preparada"``.
    """
    ultima = None
    for accion in simulacion._acciones:
        if accion.iniciada and (
            ultima is None or accion.inicio_sim >= ultima.inicio_sim
        ):
            ultima = accion
    return "Simulación preparada" if ultima is None else ultima.desc


class Deslizador:
    """Deslizador es la barra con la que el usuario elige la velocidad de reproducción.

    Ofrece siete velocidades fijas, de 0.25x a 16x, y cada una es el doble de la
    anterior. Empieza en 1x.

    Se crea sin posición ni tamaño: ``_colocar()`` se los da antes de dibujarlo.
    """

    # Las velocidades que se pueden elegir, de la más lenta a la más rápida.
    _VELOCIDADES: tuple[float, ...] = (0.25, 0.5, 1, 2, 4, 8, 16)

    def __init__(self) -> None:
        self._arrastrando = False
        self._indice = self._VELOCIDADES.index(1)  # Empieza en 1x

        # Los pone _colocar(), a partir del tamaño de la ventana.
        self._x: int
        self._y: int
        self._ancho: int
        self._radio_mando: int
        self._fuente: pygame.font.Font

    def __repr__(self) -> str:
        return f"Deslizador(valor={self._valor!r})"

    # ------------------------------------------------------------------
    # Tamaño y disposición
    # ------------------------------------------------------------------

    def _colocar(
        self, x: int, y: int, ancho: int, tamano_fuente: int, radio_mando: int
    ) -> None:
        """Da al deslizador su posición, su longitud, su fuente y el radio del mando.

        ``x`` es el extremo izquierdo de la barra e ``y`` la altura a la que se
        dibuja, en coordenadas de la ventana. ``ancho`` y ``radio_mando`` se expresan
        en píxeles.
        """
        self._x = x
        self._y = y
        self._ancho = ancho
        self._fuente = pygame.font.SysFont(None, tamano_fuente)
        self._radio_mando = radio_mando

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------

    def _dibujar(self, pantalla: pygame.Surface) -> None:
        """Dibuja la barra, una marca por cada velocidad, el mando y la etiqueta."""
        pygame.draw.line(
            pantalla,
            _COLOR_BARRA_DESLIZADOR,
            (self._x, self._y),
            (self._x + self._ancho, self._y),
            _GROSOR_BARRA_DESLIZADOR,
        )

        ancho_tramo = self._ancho_tramo

        # Una marca por velocidad disponible, para que se vea dónde encaja el mando.
        # Cada marca mide lo mismo que el radio del mando, centrada en la barra.
        for indice in range(len(self._VELOCIDADES)):
            x_marca = int(self._x + indice * ancho_tramo)
            pygame.draw.line(
                pantalla,
                _COLOR_MARCA_DESLIZADOR,
                (x_marca, self._y - self._radio_mando // 2),
                (x_marca, self._y + self._radio_mando // 2),
                _GROSOR_MARCA_DESLIZADOR,
            )

        x_mando = self._x + self._indice * ancho_tramo

        # Mando
        pygame.draw.circle(
            pantalla,
            _COLOR_MANDO_DESLIZADOR,
            (int(x_mando), self._y),
            self._radio_mando,
        )

        texto = self._fuente.render(f"Velocidad: {self._valor}x", True, _COLOR_TEXTO)

        # Etiqueta con la velocidad
        pantalla.blit(
            texto,
            (self._x, self._y + self._radio_mando + _SEPARACION_ETIQUETA_DESLIZADOR),
        )

    # ------------------------------------------------------------------
    # Eventos
    # ------------------------------------------------------------------

    def _gestionar_evento(self, evento: pygame.event.Event) -> None:
        """Lleva el mando a la velocidad más cercana al pulsar o arrastrar."""
        clic_izquierdo = (
            evento.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)
            and evento.button == pygame.BUTTON_LEFT
        )

        if clic_izquierdo and evento.type == pygame.MOUSEBUTTONDOWN:
            # Un clic en cualquier punto de la barra mueve el mando hasta allí, así
            # que no hace falta acertar en él. La zona de clic deja un margen de un
            # radio del mando alrededor de la barra, para que el mando entero se pueda
            # pulsar, incluso en las puntas.
            x_raton, y_raton = evento.pos
            desplazamiento_y = y_raton - self._y

            limite_izquierdo_zona_clic = self._x - self._radio_mando
            limite_derecho_zona_clic = self._x + self._ancho + self._radio_mando
            en_zona_clic = (
                limite_izquierdo_zona_clic <= x_raton <= limite_derecho_zona_clic
                and abs(desplazamiento_y) <= self._radio_mando
            )

            if en_zona_clic:
                self._arrastrando = True
                self._indice = self._indice_mas_cercano(x_raton)

        elif clic_izquierdo and evento.type == pygame.MOUSEBUTTONUP:
            self._arrastrando = False

        elif evento.type == pygame.MOUSEMOTION and self._arrastrando:
            # Al arrastrar ya no hace falta estar en la zona de clic: el índice solo
            # depende de la posición x del ratón, aunque se aleje de la barra.
            x_raton, _ = evento.pos
            self._indice = self._indice_mas_cercano(x_raton)

    def _indice_mas_cercano(self, x_raton: int) -> int:
        """Devuelve el índice de la velocidad más cercana a ``x_raton``.

        Si ``x_raton`` queda fuera de la barra, cuenta como el extremo más próximo,
        es decir, la velocidad más lenta o la más rápida. Ocurre al pulsar en el margen
        de la zona de clic y al arrastrar el ratón más allá de la barra.
        """
        x = min(max(x_raton, self._x), self._x + self._ancho)
        return round((x - self._x) / self._ancho_tramo)

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def _ancho_tramo(self) -> float:
        """La distancia en píxeles entre dos velocidades consecutivas de la barra."""
        return self._ancho / (len(self._VELOCIDADES) - 1)

    @property
    def _valor(self) -> float:
        """La velocidad elegida, p. ej. ``2`` para el doble de la velocidad normal."""
        return self._VELOCIDADES[self._indice]


class PanelControl:
    """PanelControl es la barra de controles de la parte inferior de la ventana.

    Tiene los botones de reproducir, pausar y reiniciar, el deslizador de
    velocidad y dos líneas de texto: el recuento de acciones y una línea de
    estado, con la última acción que empezó. Guarda si la simulación se está
    reproduciendo y a qué velocidad: ``_ejecutar_ventana()`` lo lee en cada
    fotograma para saber cuánto avanzarla.

    Args:
        ancho_ventana: El ancho de la ventana, en píxeles.
        alto_ventana: El alto de la ventana, en píxeles.
    """

    def __init__(self, ancho_ventana: int, alto_ventana: int) -> None:
        # Los controles se crean sin posición ni tamaño: _redimensionar() los coloca.
        self._boton_reproducir = Boton("Reproducir")
        self._boton_pausar = Boton("Pausar")
        self._boton_reiniciar = Boton("Reiniciar")

        self._deslizador = Deslizador()

        # Si la simulación avanza en cada fotograma. Empieza en pausa: el plan
        # solo avanza después de pulsar reproducir.
        self._reproduciendo = False

        # Los pone _redimensionar(), a partir del tamaño de la ventana.
        self._ancho: int
        self._alto: int
        self._fuente_info: pygame.font.Font
        self._margen_info: int
        self._alto_linea_info: int
        self._alto_panel: int

        self._redimensionar(ancho_ventana, alto_ventana)

    def __repr__(self) -> str:
        return f"PanelControl(ancho={self._ancho!r}, alto={self._alto!r})"

    # ------------------------------------------------------------------
    # Tamaño y disposición
    # ------------------------------------------------------------------

    def _redimensionar(self, ancho_ventana: int, alto_ventana: int) -> None:
        """Coloca los controles y las líneas de texto para una ventana de ese tamaño.

        Lo llama ``__init__()`` y, después, ``_ejecutar_ventana()`` cada vez que
        cambia el tamaño de la ventana. Las medidas se escalan con la escala de la
        ventana, la misma que la del mundo (ver ``_escala_ventana()``). Los botones
        miden su ancho de diseño escalado, y el deslizador ocupa el resto del ancho.

        La ventana mide al menos ``_ANCHO_MINIMO`` de ancho, así que los controles
        no necesitan un ancho mínimo propio: incluso con ese ancho, la etiqueta más
        larga cabe en su botón y cada tramo del deslizador mide más de
        ``_LADO_MINIMO_PULSABLE`` (24 píxeles), el tamaño mínimo de un objetivo de
        clic que recomienda WCAG 2.2. El alto de los botones sí tiene ese mínimo, y
        las fuentes, el de ``_tamano_fuente()``.
        """
        self._ancho = ancho_ventana
        self._alto = alto_ventana

        escala = _escala_ventana(self._ancho, self._alto)

        # Cada medida es su valor de diseño (a escala 1) multiplicado por la escala.
        # Todas están en píxeles salvo los tamaños de fuente: el texto dibujado es más
        # bajo, y su alto real lo da get_height() (por eso se usa en _alto_linea_info).
        margen_lateral = int(20 * escala)
        separacion_botones = int(12 * escala)
        ancho_boton = int(140 * escala)
        alto_boton = max(_LADO_MINIMO_PULSABLE, int(40 * escala))
        tamano_fuente_botones = _tamano_fuente(23, escala)
        # La franja de los botones va del borde superior de los botones al borde
        # inferior de la ventana: incluye el margen de debajo.
        alto_franja_botones = int(62 * escala)
        separacion_botones_deslizador = int(34 * escala)
        tamano_fuente_deslizador = _tamano_fuente(20, escala)
        radio_mando = int(10 * escala)
        tamano_fuente_info = _tamano_fuente(21, escala)

        # Botones: los tres seguidos, desde el margen izquierdo, a la misma altura.
        y_botones = self._alto - alto_franja_botones

        x_reproducir = margen_lateral
        x_pausar = x_reproducir + ancho_boton + separacion_botones
        x_reiniciar = x_pausar + ancho_boton + separacion_botones

        for boton, x_boton in (
            (self._boton_reproducir, x_reproducir),
            (self._boton_pausar, x_pausar),
            (self._boton_reiniciar, x_reiniciar),
        ):
            boton._colocar(
                x_boton, y_botones, ancho_boton, alto_boton, tamano_fuente_botones
            )

        # Deslizador: ocupa lo que queda a la derecha de los botones, hasta el margen
        # derecho, con la barra a media altura de los botones.
        x_deslizador = x_reiniciar + ancho_boton + separacion_botones_deslizador
        ancho_deslizador = self._ancho - x_deslizador - margen_lateral
        y_deslizador = y_botones + alto_boton // 2

        self._deslizador._colocar(
            x_deslizador,
            y_deslizador,
            ancho_deslizador,
            tamano_fuente=tamano_fuente_deslizador,
            radio_mando=radio_mando,
        )

        # Líneas de texto: _dibujar() las pone justo encima de los botones, con el
        # mismo margen izquierdo.
        self._fuente_info = pygame.font.SysFont(None, tamano_fuente_info)
        self._margen_info = margen_lateral
        self._alto_linea_info = self._fuente_info.get_height() + _INTERLINEADO_PANEL

        # El alto del panel, desde el borde inferior de la ventana: los botones y
        # las dos líneas de texto que tienen encima. El renderizador lo reserva para
        # no dibujar el mundo debajo.
        self._alto_panel = alto_franja_botones + 2 * self._alto_linea_info

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------

    def _dibujar(self, pantalla: pygame.Surface, simulacion: Simulacion) -> None:
        """Dibuja los controles, el recuento de acciones y la línea de estado."""
        # Cada control se dibuja a sí mismo, en el sitio que le dio _colocar().
        self._boton_reproducir._dibujar(pantalla)
        self._boton_pausar._dibujar(pantalla)
        self._boton_reiniciar._dibujar(pantalla)
        self._deslizador._dibujar(pantalla)

        # Dos líneas de texto justo encima de los botones: arriba el recuento de
        # acciones y, debajo, la línea de estado. Si no caben entre los dos márgenes
        # laterales, se cortan con "...".
        ancho_texto = self._ancho - 2 * self._margen_info
        y_botones = self._boton_reproducir._rectangulo.y

        lineas = (
            (
                _texto_recuento_acciones(simulacion),
                y_botones - 2 * self._alto_linea_info,
            ),
            (_texto_estado(simulacion), y_botones - self._alto_linea_info),
        )
        for texto, y_linea in lineas:
            linea = self._fuente_info.render(
                _truncar(self._fuente_info, texto, ancho_texto), True, _COLOR_TEXTO
            )
            pantalla.blit(linea, (self._margen_info, y_linea))

    # ------------------------------------------------------------------
    # Eventos y reproducción
    # ------------------------------------------------------------------

    def _gestionar_evento(self, evento: pygame.event.Event) -> bool:
        """Gestiona ``evento`` y devuelve si pulsa el botón de reiniciar.

        El deslizador elige la velocidad, y los botones de reproducir y pausar, si la
        simulación avanza. ``_ejecutar_ventana()`` lee las dos cosas en cada
        fotograma (``_velocidad`` y ``_reproduciendo``). Reiniciar detiene la
        reproducción, pero la simulación la reinicia ``_ejecutar_ventana()``, porque
        el panel no la cambia.

        Returns:
            ``True`` si ``evento`` pulsa el botón de reiniciar, ``False`` en
            cualquier otro caso.
        """
        # El deslizador recibe todos los eventos, porque un arrastre sigue aunque el
        # ratón salga de la barra.
        self._deslizador._gestionar_evento(evento)

        # Los botones no se solapan, así que un clic solo puede caer en uno de ellos.
        if self._boton_reproducir._pulsado(evento):
            self._reproduciendo = True
        elif self._boton_pausar._pulsado(evento):
            self._pausar()
        elif self._boton_reiniciar._pulsado(evento):
            self._pausar()
            return True
        return False

    def _pausar(self) -> None:
        """Deja de reproducir la simulación."""
        self._reproduciendo = False

    def _permitir_reproducir(self, *, puede: bool) -> None:
        """Activa el botón de reproducir si ``puede`` es verdadero, y lo atenúa si no.

        Un botón atenuado no cuenta los clics. Si no se puede reproducir, porque el
        plan ha terminado o ha fallado una acción, además se detiene la reproducción.
        """
        self._boton_reproducir._activado = puede
        if not puede:
            self._pausar()

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def _velocidad(self) -> float:
        """La velocidad elegida en el deslizador, p. ej. ``2`` para el doble."""
        return self._deslizador._valor
