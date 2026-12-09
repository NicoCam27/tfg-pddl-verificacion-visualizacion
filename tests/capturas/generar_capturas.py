"""Genera las capturas de la ventana que se usan en su validación visual.

Las pruebas de ``bateria/visualizacion/`` comprueban los datos que se dibujan,
posiciones y tamaños, pero ninguna mira la imagen. Este script guarda la imagen de
la ventana en varias situaciones, para comprobar a la vista que en cada una
muestra lo que debe. No comprueba nada: solo hace que las imágenes que se miran
se puedan repetir.

Cada captura sale de la ventana real, ``Mundo.simulacion_visual()``, ejecutada sin
pantalla y sin usuario: los clics están programados y el reloj está fijado, así
que las imágenes son las mismas en cualquier máquina. Se ejecuta con el
directorio en el que se guardan las imágenes. Por ejemplo, desde la raíz del
repositorio:

    python tests/capturas/generar_capturas.py DIRECTORIO
"""

from __future__ import annotations

import argparse
import dataclasses
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest import mock

# La ventana se ejecuta sin pantalla: el controlador de vídeo "dummy" de SDL no
# necesita ventana. Las dos variables tienen que estar puestas antes de importar
# pygame, y por eso las importaciones que siguen no están al principio.
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

# Los mundos de las capturas son los de las pruebas de la ventana, que están en
# el paquete ``bateria`` del directorio ``tests/``. Python solo busca en el
# directorio de este script, así que se añade ``tests/`` a la búsqueda.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame
from bateria.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    LOCALIZACION2,
    MEDICINA,
)
from bateria.visualizacion.escenario_visual import (
    crear_mundo_completo,
    crear_mundo_con_dos_brazos,
    crear_mundo_de_entrega,
    evento_raton,
)

from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Dron,
    DronEnLocalizacion,
    EntregarCaja,
    Mover,
    Mundo,
    Persona,
    PersonaTieneContenido,
)
from simulador_pddl.visualizacion.panel_control import PanelControl
from simulador_pddl.visualizacion.panel_lateral import PanelLateral
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ANCHO_MINIMO,
)

if TYPE_CHECKING:
    from collections.abc import Callable

# El tamaño de la ventana de las capturas, salvo la del tamaño mínimo. Es menor
# que el que tiene por defecto para que el texto se lea en una página impresa:
# ninguna fuente baja de su tamaño mínimo, así que en una imagen más estrecha las
# letras ocupan más. Y es lo bastante grande para que no se corte ningún texto.
TAMANO_CAPTURA = (1000, 700)

# Los segundos que dura cada fotograma, según el reloj fijado. La simulación
# avanza ese tiempo en cada fotograma, porque la velocidad es 1.
SEGUNDOS_POR_FOTOGRAMA = 0.25

# Donde está el ratón cuando no apunta a nada: fuera de la ventana.
RATON_FUERA = (-1, -1)


@dataclasses.dataclass(frozen=True)
class Escenario:
    """Una situación de la ventana de la que se guarda una captura.

    Attributes:
        nombre: El nombre del fichero de la captura, sin extensión.
        crear_mundo: La función que crea el mundo que muestra la ventana.
        instante: El instante de la simulación en el que se guarda la captura,
            múltiplo de ``SEGUNDOS_POR_FOTOGRAMA``, o ``None`` para guardarla
            cuando el plan termina o falla.
        panel_abierto: Si se muestra el panel lateral. La ventana se abre con el
            panel oculto.
        pestana: La pestaña del panel lateral que se elige, si se muestra.
        tamano: El ancho y el alto de la ventana.
        raton_sobre_el_transportador: Si el ratón apunta al primer transportador
            del mundo, para que aparezca su ayuda emergente.
    """

    nombre: str
    crear_mundo: Callable[[], Mundo]
    instante: float | None = None
    panel_abierto: bool = True
    pestana: str = "Plan"
    tamano: tuple[int, int] = TAMANO_CAPTURA
    raton_sobre_el_transportador: bool = False


def crear_mundo_que_no_resuelve() -> Mundo:
    """Crea un mundo cuyo plan se ejecuta entero y deja objetivos sin cumplir.

    Hay que llevar comida a una persona y medicina a otra, y el dron tiene que
    acabar en el depósito, de donde sale. El plan solo entrega la comida: al
    terminar hay un objetivo cumplido, uno que nunca se cumplió (la medicina) y
    uno roto (el dron se fue del depósito y no volvió). Un plan que entregara
    las dos cajas y volviera al depósito los cumpliría todos.
    """
    brazo = Brazo("brazo")
    dron = Dron("dron1", DEPOSITO, [brazo])
    caja1 = Caja("caja1", DEPOSITO, COMIDA)
    caja2 = Caja("caja2", DEPOSITO, MEDICINA)
    persona1 = Persona("persona1", LOCALIZACION1, COMIDA)
    persona2 = Persona("persona2", LOCALIZACION2, MEDICINA)

    return Mundo(
        acciones=[
            CogerCaja(dron, brazo, caja1, 0, 1),
            Mover(dron, DEPOSITO, LOCALIZACION1, 1, 1),
            EntregarCaja(dron, brazo, caja1, persona1, 2, 1),
        ],
        localizaciones=[DEPOSITO, LOCALIZACION1, LOCALIZACION2],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona1, persona2],
        contenidos=[COMIDA, MEDICINA],
        objetivos=[
            PersonaTieneContenido(persona1, COMIDA),
            PersonaTieneContenido(persona2, MEDICINA),
            DronEnLocalizacion(dron, DEPOSITO),
        ],
    )


# El instante 4 es la mitad del ``MoverTransportador`` del mundo completo, que va
# de t=3 a t=5: el dron lleva el transportador con una caja dentro, y otra caja
# en el otro brazo. El instante 5.5 es la mitad del ``SacarCajaDeTransportador``,
# que va de t=5 a t=6: la caja ya no está dentro del transportador, pero sigue
# ocupando su hueco hasta que termina la descarga.
ESCENARIOS = (
    Escenario("plan_valido", crear_mundo_completo),
    Escenario("accion_en_curso", crear_mundo_completo, instante=4),
    Escenario("panel_cerrado", crear_mundo_completo, instante=4, panel_abierto=False),
    Escenario("plan_que_no_resuelve", crear_mundo_que_no_resuelve, pestana="Objetivos"),
    Escenario("plan_que_falla", crear_mundo_con_dos_brazos),
    Escenario(
        "plan_sin_objetivos",
        lambda: crear_mundo_de_entrega(objetivos="ninguno"),
        pestana="Objetivos",
    ),
    Escenario(
        "objetos_y_ayuda",
        crear_mundo_completo,
        instante=4,
        pestana="Objetos",
        raton_sobre_el_transportador=True,
    ),
    Escenario(
        "descarga_en_curso",
        crear_mundo_completo,
        instante=5.5,
        pestana="Objetos",
    ),
    Escenario("objetos_al_terminar", crear_mundo_completo, pestana="Objetos"),
    Escenario(
        "tamano_minimo",
        crear_mundo_completo,
        instante=4,
        tamano=(_ANCHO_MINIMO, _ALTO_MINIMO),
    ),
)


def capturar(escenario: Escenario, directorio: Path) -> Path:
    """Ejecuta la ventana en la situación de ``escenario`` y guarda su imagen.

    Returns:
        El fichero PNG guardado, en ``directorio``.
    """
    destino = directorio / f"{escenario.nombre}.png"
    _VentanaSinUsuario(escenario, destino).ejecutar()
    return destino


class _VentanaSinUsuario:
    """La ventana de un escenario, manejada sin usuario hasta guardar su captura.

    Sustituye los eventos, el reloj y el ratón de pygame. Primero pulsa el botón
    de reproducir y, si el escenario muestra el panel lateral, el botón que lo
    muestra, y después la pestaña del escenario, que no tiene sitio hasta que el
    panel se ha dibujado una vez. La imagen se guarda en el primer fotograma en
    el que el panel está como pide el escenario y la simulación ha llegado a su
    instante, cuando la ventana ha terminado de dibujarlo y va a mostrarlo.
    Después se cierra la ventana.
    """

    def __init__(self, escenario: Escenario, destino: Path) -> None:
        self._escenario = escenario
        self._destino = destino
        self._mundo = escenario.crear_mundo()
        self._simulacion = self._mundo._simulacion
        self._empezada = False
        self._guardada = False
        # Lo que crea la ventana, para saber dónde pulsar y dónde está cada cosa.
        self._renderizador: Renderizador
        self._control: PanelControl
        self._lateral: PanelLateral

    def ejecutar(self) -> None:
        """Abre la ventana y vuelve cuando se ha guardado la captura."""
        reloj = mock.Mock()
        reloj.tick.return_value = 1000 * SEGUNDOS_POR_FOTOGRAMA
        ventana = "simulador_pddl.visualizacion.ventana"
        ancho, alto = self._escenario.tamano
        with (
            mock.patch("pygame.event.get", side_effect=self._entregar_eventos),
            mock.patch("pygame.time.Clock", return_value=reloj),
            mock.patch("pygame.mouse.get_pos", side_effect=self._posicion_del_raton),
            mock.patch("pygame.display.flip", side_effect=self._guardar_si_toca),
            mock.patch(f"{ventana}.Renderizador", side_effect=self._crear_renderizador),
            mock.patch(f"{ventana}.PanelControl", side_effect=self._crear_control),
            mock.patch(f"{ventana}.PanelLateral", side_effect=self._crear_lateral),
        ):
            self._mundo.simulacion_visual(ancho, alto)

    def _crear_renderizador(self, **kwargs: Any) -> Renderizador:
        self._renderizador = Renderizador(**kwargs)
        return self._renderizador

    def _crear_control(self, *args: int) -> PanelControl:
        self._control = PanelControl(*args)
        return self._control

    def _crear_lateral(self, *args: int) -> PanelLateral:
        self._lateral = PanelLateral(*args)
        return self._lateral

    def _entregar_eventos(self) -> list[pygame.event.Event]:
        """Devuelve los eventos del fotograma que empieza."""
        if self._guardada:
            return [pygame.event.Event(pygame.QUIT)]
        if not self._empezada:
            self._empezada = True
            eventos = [_clic_en(self._control._boton_reproducir._rectangulo)]
            if self._escenario.panel_abierto:
                eventos.append(_clic_en(self._lateral._boton._rectangulo))
            return eventos
        if not self._panel_listo():
            pestanas = self._lateral._rectangulos_pestanas
            return [_clic_en(pestanas[self._escenario.pestana])]
        return []

    def _panel_listo(self) -> bool:
        """Devuelve si el panel lateral está como pide el escenario.

        Está oculto, o se muestra con la pestaña del escenario elegida.
        """
        if not self._escenario.panel_abierto:
            return not self._lateral._abierto
        return self._lateral._abierto and (
            self._lateral._pestana == self._escenario.pestana
        )

    def _posicion_del_raton(self) -> tuple[int, int]:
        """Devuelve dónde está el ratón: sobre el transportador o fuera."""
        if not self._escenario.raton_sobre_el_transportador:
            return RATON_FUERA
        posiciones = self._renderizador._obtener_posiciones_dibujo(self._simulacion)
        x, y = posiciones[self._mundo.transportadores[0]]
        return int(x), int(y)

    def _ha_llegado_el_instante(self) -> bool:
        """Devuelve si la simulación está en el instante de la captura."""
        if self._escenario.instante is None:
            return self._simulacion._tiene_error or self._simulacion._terminada
        return self._simulacion._tiempo_simulacion >= self._escenario.instante

    def _guardar_si_toca(self) -> None:
        """Guarda el fotograma recién dibujado si es el de la captura."""
        if self._panel_listo() and self._ha_llegado_el_instante():
            pygame.image.save(pygame.display.get_surface(), self._destino)
            self._guardada = True


def _clic_en(rectangulo: pygame.Rect) -> pygame.event.Event:
    """Devuelve un clic izquierdo en el centro de ``rectangulo``."""
    return evento_raton(pygame.MOUSEBUTTONDOWN, rectangulo.center)


def main() -> None:
    """Guarda la captura de cada escenario en el directorio que se da al script."""
    descripcion = __doc__.splitlines()[0]  # pyright: ignore[reportOptionalMemberAccess]
    analizador_argumentos = argparse.ArgumentParser(description=descripcion)
    analizador_argumentos.add_argument(
        "directorio", type=Path, help="el directorio en el que se guardan las capturas"
    )
    directorio: Path = analizador_argumentos.parse_args().directorio
    directorio.mkdir(parents=True, exist_ok=True)

    for escenario in ESCENARIOS:
        print(capturar(escenario, directorio))


if __name__ == "__main__":
    main()
