from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from simulador_pddl.visualizacion.colores import _COLOR_BORDE, _COLOR_TEXTO

if TYPE_CHECKING:
    from simulador_pddl.acciones.accion import Accion
    from simulador_pddl.objetos.caja import Caja
    from simulador_pddl.simulacion.simulacion import Simulacion

# El tamaño inicial de la ventana, en píxeles, y también el de diseño: a este
# tamaño la escala es 1, y todo lo que se dibuja crece o encoge en proporción
# a él.
_ANCHO_POR_DEFECTO = 1400
_ALTO_POR_DEFECTO = 850

# El tamaño mínimo de la ventana, en píxeles: uno menor se sube a este. Con él,
# los controles de los dos paneles aún caben y se pueden pulsar.
_ANCHO_MINIMO = 800
_ALTO_MINIMO = 600

# Lo mínimo que mide, en píxeles, todo lo que se pulsa en los paneles, a lo ancho
# y a lo alto: el tamaño mínimo de un objetivo de clic que recomienda WCAG 2.2. La
# barra de la lista del panel lateral puede ser más estrecha, porque la rueda del
# ratón hace lo mismo.
_LADO_MINIMO_PULSABLE = 24

# El tamaño mínimo, en puntos, de todas las fuentes de la ventana, para que el
# texto se lea con la ventana al mínimo.
_TAMANO_MINIMO_FUENTE = 18

# Límites de la escala de la ventana (ver _escala_ventana()). Por debajo de la
# mínima encogerían las medidas que no tienen un mínimo propio, y por encima de la
# máxima todo crecería sin necesidad.
_ESCALA_MINIMA = 0.6
_ESCALA_MAXIMA = 1.8

# Los colores del botón. Los que comparte con otras partes de la ventana están en
# colores.py.
_COLOR_BOTON = (180, 180, 180)
_COLOR_BOTON_DESACTIVADO = (120, 120, 120)

# Medidas del botón, en píxeles.
_RADIO_ESQUINA_BOTON = 8
_GROSOR_BORDE_BOTON = 2
# Espacio entre la etiqueta y cada lado del botón.
_MARGEN_ETIQUETA_BOTON = 4

# Cómo va cada acción del plan (ver _clase_accion()). Si falla una acción, las que
# estaban en ejecución ya no van a terminar: quedan interrumpidas.
_SIN_EMPEZAR = "sin empezar"
_EN_EJECUCION = "en ejecución"
_TERMINADA = "terminada"
_INTERRUMPIDA = "interrumpida"
_FALLIDA = "fallida"


def _escala_ventana(ancho_ventana: int, alto_ventana: int) -> float:
    """Devuelve cuánto escalar los tamaños de diseño para una ventana de ese tamaño.

    Es el menor de los dos cocientes respecto a la ventana por defecto, el del
    ancho y el del alto, para que todo quepa en las dos direcciones, limitado
    entre ``_ESCALA_MINIMA`` y ``_ESCALA_MAXIMA``. Vale para el mundo y para los
    dos paneles: así los paneles ocupan la misma parte de la ventana a cualquier
    tamaño, también en una ventana ancha y baja.
    """
    escala_sin_limitar = min(
        ancho_ventana / _ANCHO_POR_DEFECTO, alto_ventana / _ALTO_POR_DEFECTO
    )
    return max(_ESCALA_MINIMA, min(_ESCALA_MAXIMA, escala_sin_limitar))


def _tamano_fuente(tamano_diseno: int, escala: float) -> int:
    """Devuelve el tamaño de una fuente, en puntos, para una escala.

    Es ``tamano_diseno`` (el tamaño a escala 1) multiplicado por ``escala``, pero
    nunca menos que ``_TAMANO_MINIMO_FUENTE``.
    """
    return max(_TAMANO_MINIMO_FUENTE, int(tamano_diseno * escala))


def _truncar(fuente: pygame.font.Font, texto: str, ancho_maximo: int) -> str:
    """Devuelve ``texto`` ajustado a ``ancho_maximo`` píxeles de ancho.

    Si es más ancho, se acorta y termina en ``"..."``. Lo usan los textos de la
    ventana que pueden no caber en su sitio: los de los dos paneles y el mensaje de
    error que dibuja el ``Renderizador``.
    """
    if fuente.size(texto)[0] <= ancho_maximo:
        return texto

    while texto and fuente.size(texto + "...")[0] > ancho_maximo:
        texto = texto[:-1]

    return texto + "..."


def _clase_accion(accion: Accion, simulacion: Simulacion) -> str:
    """Devuelve cómo va una acción del plan.

    Puede estar sin empezar, en ejecución, terminada, interrumpida o fallida. La
    acción que falló está fallida, tanto si falló al empezar como al terminar.
    Las demás que estaban en ejecución ya no van a terminar, así que quedan
    interrumpidas, y las que no habían empezado siguen sin empezar. La usan el
    recuento de acciones del panel de control y la lista del plan del panel
    lateral.
    """
    if accion is simulacion._accion_fallida:
        return _FALLIDA
    if accion.terminada:
        return _TERMINADA
    if accion.iniciada:
        return _INTERRUMPIDA if simulacion._tiene_error else _EN_EJECUCION
    return _SIN_EMPEZAR


def _describir_caja(caja: Caja) -> str:
    """Devuelve la caja como texto, p. ej. ``"caja1 (comida)"``.

    Lo usan las ayudas emergentes del mundo y los detalles del panel lateral.
    """
    return f"{caja.nombre} ({caja.contenido})"


class Boton:
    """Boton es un botón de la ventana que se puede pulsar.

    Se crea sin posición ni tamaño: ``_colocar()`` se los da antes de dibujarlo.

    Args:
        texto: La etiqueta del botón.
    """

    def __init__(self, texto: str) -> None:
        self._activado = True
        self._texto = texto

        # Los pone _colocar(), a partir del tamaño de la ventana.
        self._rectangulo: pygame.Rect
        self._fuente: pygame.font.Font

    def __repr__(self) -> str:
        return f"Boton({self._texto!r}, activado={self._activado!r})"

    def _colocar(
        self, x: int, y: int, ancho: int, alto: int, tamano_fuente: int
    ) -> None:
        """Da al botón su posición, su tamaño y el tamaño de su etiqueta, en píxeles.

        ``x`` e ``y`` son su esquina superior izquierda, en coordenadas de la ventana.
        """
        self._rectangulo = pygame.Rect(x, y, ancho, alto)
        self._fuente = pygame.font.SysFont(None, tamano_fuente)

    def _dibujar(self, pantalla: pygame.Surface) -> None:
        """Dibuja el botón en ``pantalla``, más oscuro si está desactivado."""
        color = _COLOR_BOTON if self._activado else _COLOR_BOTON_DESACTIVADO

        # Relleno
        pygame.draw.rect(
            pantalla, color, self._rectangulo, border_radius=_RADIO_ESQUINA_BOTON
        )
        # Borde
        pygame.draw.rect(
            pantalla,
            _COLOR_BORDE,
            self._rectangulo,
            _GROSOR_BORDE_BOTON,
            border_radius=_RADIO_ESQUINA_BOTON,
        )

        ancho_etiqueta = self._rectangulo.width - 2 * _MARGEN_ETIQUETA_BOTON
        etiqueta = _truncar(self._fuente, self._texto, ancho_etiqueta)
        texto = self._fuente.render(etiqueta, True, _COLOR_TEXTO)

        # Etiqueta, centrada en el botón
        pantalla.blit(texto, texto.get_rect(center=self._rectangulo.center))

    def _pulsado(self, evento: pygame.event.Event) -> bool:
        """Devuelve si ``evento`` es un clic izquierdo dentro del botón.

        Un botón desactivado nunca cuenta como pulsado, así que devuelve ``False``.
        """
        if not self._activado:
            return False

        return (
            evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == pygame.BUTTON_LEFT
            and self._rectangulo.collidepoint(evento.pos)
        )
