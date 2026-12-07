"""Los mundos y la ventana sin pantalla de las pruebas de la simulación visual.

Las pruebas dibujan en una superficie que nadie ve (ver ``__init__.py``). No
comprueban la imagen dibujada, solo posiciones y tamaños.
"""

from __future__ import annotations

import dataclasses
import unittest
from typing import TYPE_CHECKING, Any
from unittest import mock

import pygame

from regression.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
    LOCALIZACION2,
    MEDICINA,
)
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    Dron,
    DronEnLocalizacion,
    EntregarCaja,
    Mover,
    MoverTransportador,
    Mundo,
    Persona,
    PersonaTieneContenido,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Transportador,
)
from simulador_pddl.visualizacion.panel_control import PanelControl
from simulador_pddl.visualizacion.panel_lateral import PanelLateral
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ANCHO_MINIMO,
)

if TYPE_CHECKING:
    from simulador_pddl import Objetivo
    from simulador_pddl.visualizacion.colores import _Color

# El tamaño de la ventana de casi todas las pruebas.
TAMANO_VENTANA = (1000, 700)


def crear_mundo_completo() -> Mundo:
    """Crea un mundo cuyo plan usa dos brazos, un transportador y dos personas.

    Llega a todos los tipos de dibujo: cajas en una localización, en un brazo, en
    un transportador y entregadas, un transportador en una localización y
    llevado, y un dron que se mueve entre localizaciones.
    """
    izquierda = Brazo("izquierda")
    derecha = Brazo("derecha")
    dron = Dron("dron1", DEPOSITO, [izquierda, derecha])
    caja1 = Caja("caja1", DEPOSITO, COMIDA)
    caja2 = Caja("caja2", DEPOSITO, MEDICINA)
    transportador = Transportador("transportador1", DEPOSITO, 2)
    persona1 = Persona("persona1", LOCALIZACION1, COMIDA)
    persona2 = Persona("persona2", LOCALIZACION2, [MEDICINA])

    acciones = [
        CogerCaja(dron, izquierda, caja1, 0, 1),
        PonerCajaEnTransportador(dron, izquierda, caja1, transportador, 1, 1),
        CogerCaja(dron, izquierda, caja2, 2, 1),
        MoverTransportador(dron, derecha, transportador, DEPOSITO, LOCALIZACION1, 3, 2),
        SacarCajaDeTransportador(dron, derecha, caja1, transportador, 5, 1),
        EntregarCaja(dron, derecha, caja1, persona1, 6, 1),
        Mover(dron, LOCALIZACION1, LOCALIZACION2, 7, 2),
        EntregarCaja(dron, izquierda, caja2, persona2, 9, 1),
    ]
    objetivos = [
        PersonaTieneContenido(persona1, COMIDA),
        PersonaTieneContenido(persona2, MEDICINA),
    ]

    return Mundo(
        acciones=acciones,
        localizaciones=[DEPOSITO, LOCALIZACION1, LOCALIZACION2],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona1, persona2],
        contenidos=[COMIDA, MEDICINA],
        transportadores=[transportador],
        objetivos=objetivos,
    )


def crear_mundo_de_entrega(
    *, objetivos: str = "alcanzables", con_error: bool = False
) -> Mundo:
    """Crea un mundo en el que un dron lleva una caja a una persona.

    El dron coge la caja de t=0 a t=1, va del depósito a localizacion1 de t=1 a t=2 y la
    entrega de t=2 a t=3.

    Args:
        objetivos: ``"alcanzables"`` (la persona recibe la comida), ``"uno sin
            lograr"`` (además, el dron tiene que acabar en el depósito, de donde
            se va), ``"de cada clase"`` (además, el dron tiene que acabar en
            localizacion2, adonde nunca va: al terminar hay un objetivo cumplido,
            uno roto y uno que nunca se cumplió) o ``"ninguno"``.
        con_error: Si al final hay un movimiento que sale del depósito, donde el
            dron ya no está, y falla.
    """
    brazo = Brazo("brazo")
    dron = Dron("dron1", DEPOSITO, [brazo])
    caja = Caja("caja1", DEPOSITO, COMIDA)
    persona = Persona("persona1", LOCALIZACION1, COMIDA)

    acciones = [
        CogerCaja(dron, brazo, caja, 0, 1),
        Mover(dron, DEPOSITO, LOCALIZACION1, 1, 1),
        EntregarCaja(dron, brazo, caja, persona, 2, 1),
    ]
    if con_error:
        acciones.append(Mover(dron, DEPOSITO, LOCALIZACION1, 3, 1))

    lista_objetivos: list[Objetivo] = []
    if objetivos != "ninguno":
        lista_objetivos.append(PersonaTieneContenido(persona, COMIDA))
    if objetivos in ("uno sin lograr", "de cada clase"):
        lista_objetivos.append(DronEnLocalizacion(dron, DEPOSITO))
    if objetivos == "de cada clase":
        lista_objetivos.append(DronEnLocalizacion(dron, LOCALIZACION2))

    return Mundo(
        acciones=acciones,
        localizaciones=[DEPOSITO, LOCALIZACION1, LOCALIZACION2],
        drones=[dron],
        cajas=[caja],
        personas=[persona],
        contenidos=[COMIDA],
        objetivos=lista_objetivos,
    )


def crear_mundo_con_dos_brazos() -> Mundo:
    """Crea un mundo cuyo plan falla mientras otra acción está en ejecución.

    Con el brazo izquierdo, el dron coge una caja de t=0 a t=2. Con el derecho,
    que está vacío, intenta entregar otra caja en t=1, y falla al empezar. El
    movimiento de t=3 ya no llega a empezar.
    """
    izquierdo = Brazo("izquierdo")
    derecho = Brazo("derecho")
    dron = Dron("dron1", DEPOSITO, [izquierdo, derecho])
    caja1 = Caja("caja1", DEPOSITO, COMIDA)
    caja2 = Caja("caja2", DEPOSITO, COMIDA)
    persona = Persona("persona1", DEPOSITO, COMIDA)

    return Mundo(
        acciones=[
            CogerCaja(dron, izquierdo, caja1, 0, 2),
            EntregarCaja(dron, derecho, caja2, persona, 1, 1),
            Mover(dron, DEPOSITO, LOCALIZACION1, 3, 1),
        ],
        localizaciones=[DEPOSITO, LOCALIZACION1],
        drones=[dron],
        cajas=[caja1, caja2],
        personas=[persona],
        contenidos=[COMIDA],
    )


def evento_raton(tipo_evento: int, posicion: tuple[int, int]) -> pygame.event.Event:
    """Devuelve un evento ``tipo_evento`` del botón izquierdo en ``posicion``."""
    return pygame.event.Event(tipo_evento, pos=posicion, button=pygame.BUTTON_LEFT)


@dataclasses.dataclass(frozen=True)
class Dibujo:
    """Lo que el renderizador ha dibujado en un fotograma, figura a figura.

    Attributes:
        circulos: De cada círculo, su color, su centro, su radio y el grosor de su
            línea, que es 0 si el círculo está relleno.
        rectangulos: De cada rectángulo, su color, el rectángulo y el grosor de su
            línea, que es 0 si está relleno.
        textos: Los textos, en el orden en que se dibujaron.
        colores: El color de cada círculo y cada rectángulo, juntos y en el orden
            en que se dibujaron: lo que va después queda encima. Hace falta porque
            ``circulos`` y ``rectangulos`` son dos listas y no dicen si un círculo
            se dibujó antes o después que un rectángulo. Para saber si una figura
            tapa a otra se compara la posición de sus colores en esta lista, p. ej.
            con ``colores.index()``.
        cuentas: Cada número de cajas o de personas, con el rectángulo en cuyo
            centro se dibuja. ``textos`` también los tiene, pero sin decir dónde
            está cada uno.
    """

    circulos: list[tuple[_Color, tuple[float, float], int, int]]
    rectangulos: list[tuple[_Color, pygame.Rect, int]]
    textos: list[str]
    colores: list[_Color]
    cuentas: list[tuple[int, pygame.Rect]]

    def circulos_de(self, color: _Color) -> list[tuple[tuple[float, float], int]]:
        """Devuelve el centro y el radio de cada círculo relleno de ese color."""
        return [
            (centro, radio)
            for color_circulo, centro, radio, grosor in self.circulos
            if color_circulo == color and grosor == 0
        ]

    def rectangulos_de(self, color: _Color) -> list[pygame.Rect]:
        """Devuelve cada rectángulo relleno de ese color."""
        return [
            rectangulo
            for color_rectangulo, rectangulo, grosor in self.rectangulos
            if color_rectangulo == color and grosor == 0
        ]

    def contornos_de(self, color: _Color) -> list[pygame.Rect]:
        """Devuelve cada rectángulo de ese color del que solo se dibuja el borde."""
        return [
            rectangulo
            for color_rectangulo, rectangulo, grosor in self.rectangulos
            if color_rectangulo == color and grosor > 0
        ]

    def figuras(self) -> list[pygame.Rect]:
        """Devuelve el rectángulo que ocupa cada figura dibujada.

        De un círculo, el cuadrado que lo rodea.
        """
        cuadrados = [
            pygame.Rect(x - radio, y - radio, 2 * radio, 2 * radio)
            for _, (x, y), radio, _ in self.circulos
        ]
        return cuadrados + [rectangulo for _, rectangulo, _ in self.rectangulos]

    def cuenta_en(self, centro: tuple[float, float]) -> int | None:
        """Devuelve el número dibujado con ese centro, o ``None`` si no hay ninguno."""
        for cuenta, rectangulo in self.cuentas:
            if rectangulo.center == centro:
                return cuenta
        return None

    def cuentas_de(self, color: _Color) -> list[int]:
        """Devuelve el número de cada figura rellena de ese color que lleva uno.

        Las figuras son los rectángulos y los círculos. Las que no llevan número,
        como el cuadrado de una caja que sujeta un dron, no dan ninguno.
        """
        centros: list[tuple[float, float]] = [
            rectangulo.center for rectangulo in self.rectangulos_de(color)
        ]
        centros += [centro for centro, _ in self.circulos_de(color)]
        cuentas = [self.cuenta_en(centro) for centro in centros]
        return [cuenta for cuenta in cuentas if cuenta is not None]


class EscenarioDeDibujo(unittest.TestCase):
    """Base de las pruebas de dibujo: el mundo completo, el renderizador y el panel.

    No tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea el mundo, el renderizador y el panel de control."""
        self.mundo = crear_mundo_completo()
        self.simulacion = self.mundo._simulacion
        pygame.init()
        self.addCleanup(pygame.quit)
        self.renderizador = Renderizador(*TAMANO_VENTANA)
        self.renderizador._poner_localizaciones(self.simulacion._localizaciones)
        self.control = PanelControl(self.renderizador._ancho, self.renderizador._alto)

    def dibujar_fotograma(self) -> None:
        """Dibuja una vez la simulación, el panel de control y la ayuda emergente."""
        self.renderizador._dibujar(self.simulacion)
        self.control._dibujar(self.renderizador._pantalla, self.simulacion)
        self.renderizador._dibujar_ayuda()

    def dibujar_mundo(self, mundo: Mundo | None = None) -> Dibujo:
        """Dibuja un fotograma del mundo y devuelve lo que se ha dibujado.

        Se apunta cada círculo, cada rectángulo y cada texto que el renderizador
        pide a pygame, que los dibuja igualmente. Así una prueba puede preguntar
        qué hay dibujado sin mirar la imagen.

        Args:
            mundo: El mundo que se dibuja. Por defecto, el del escenario. Si es
                otro, el renderizador recibe antes sus localizaciones.
        """
        if mundo is None:
            mundo = self.mundo
        else:
            self.renderizador._poner_localizaciones(mundo.localizaciones)
        circulos: list[tuple[_Color, tuple[float, float], int, int]] = []
        rectangulos: list[tuple[_Color, pygame.Rect, int]] = []
        colores: list[_Color] = []
        cuentas: list[tuple[int, pygame.Rect]] = []
        dibujar_circulo, dibujar_rectangulo = pygame.draw.circle, pygame.draw.rect
        dibujar_cuenta = Renderizador._dibujar_cuenta

        def apuntar_circulo(*args: Any, **kwargs: Any) -> pygame.Rect:
            # Lo que queda es el grosor de la línea, si se da: sin él, la figura
            # está rellena.
            _, color, centro, radio, *resto = args
            grosor = resto[0] if resto else 0
            circulos.append((color, centro, radio, grosor))
            colores.append(color)
            return dibujar_circulo(*args, **kwargs)

        def apuntar_rectangulo(*args: Any, **kwargs: Any) -> pygame.Rect:
            # Lo que queda es el grosor de la línea, si se da: sin él, la figura
            # está rellena.
            _, color, rectangulo, *resto = args
            grosor = resto[0] if resto else 0
            rectangulos.append((color, rectangulo, grosor))
            colores.append(color)
            return dibujar_rectangulo(*args, **kwargs)

        def apuntar_cuenta(
            renderizador: Renderizador, cuenta: int, rectangulo: pygame.Rect
        ) -> None:
            cuentas.append((cuenta, rectangulo))
            dibujar_cuenta(renderizador, cuenta, rectangulo)

        # Las fuentes se envuelven para apuntar cada texto que dibujan.
        fuentes = {
            nombre: mock.Mock(wraps=getattr(self.renderizador, nombre))
            for nombre in ("_fuente", "_fuente_pequena", "_fuente_error")
        }
        with (
            mock.patch("pygame.draw.circle", apuntar_circulo),
            mock.patch("pygame.draw.rect", apuntar_rectangulo),
            mock.patch.object(Renderizador, "_dibujar_cuenta", apuntar_cuenta),
            mock.patch.multiple(self.renderizador, **fuentes),
        ):
            self.renderizador._dibujar(mundo._simulacion)

        textos = [
            llamada.args[0]
            for fuente in fuentes.values()
            for llamada in fuente.render.call_args_list
        ]
        return Dibujo(circulos, rectangulos, textos, colores, cuentas)


class EscenarioDePanelLateral(unittest.TestCase):
    """Base de las pruebas del panel lateral: el mundo de entrega y los dos paneles.

    No tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea el mundo, el renderizador y los dos paneles."""
        self.mundo = crear_mundo_de_entrega()
        self.simulacion = self.mundo._simulacion
        pygame.init()
        self.addCleanup(pygame.quit)
        self.renderizador = Renderizador(*TAMANO_VENTANA)
        self.renderizador._poner_localizaciones(self.simulacion._localizaciones)
        self.control = PanelControl(*TAMANO_VENTANA)
        self.lateral = PanelLateral(*TAMANO_VENTANA, self.control._alto_panel)

    def clic_en(self, lateral: PanelLateral) -> pygame.event.Event:
        """Devuelve un clic izquierdo en el centro del botón de ``lateral``."""
        return evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)

    def panel_con_lista_larga(self, pestana: str = "Objetivos") -> PanelLateral:
        """Devuelve un panel abierto, en la ventana más pequeña, cuya lista no cabe.

        Las dos listas tienen doce filas: el dron va y viene doce veces, y hay doce
        personas que necesitan comida. El panel se abre, se pulsa ``pestana`` y se
        dibuja, así que conoce la zona de la lista, la de su barra, lo que mide la
        lista y, en la pestaña del plan, dónde está cada acción.
        """
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        dron = Dron("dron1", DEPOSITO, [])
        idas = [(DEPOSITO, LOCALIZACION1), (LOCALIZACION1, DEPOSITO)] * 6
        personas = [Persona(f"persona{i}", DEPOSITO, COMIDA) for i in range(12)]
        self.mundo_largo = Mundo(
            acciones=[
                Mover(dron, origen, destino, i, 1)
                for i, (origen, destino) in enumerate(idas)
            ],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=personas,
            contenidos=[COMIDA],
            objetivos=[PersonaTieneContenido(persona, COMIDA) for persona in personas],
        )
        pygame.init()
        self.addCleanup(pygame.quit)
        renderizador = Renderizador(ancho, alto)
        lateral = PanelLateral(ancho, alto, PanelControl(ancho, alto)._alto_panel)
        lateral._gestionar_evento(self.clic_en(lateral))
        # Las pestañas se colocan al dibujar el panel.
        lateral._dibujar(renderizador._pantalla, self.mundo_largo._simulacion)
        pulsar = lateral._rectangulos_pestanas[pestana].center
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, pulsar))
        lateral._dibujar(renderizador._pantalla, self.mundo_largo._simulacion)
        self.assertTrue(lateral._lista_desborda)
        return lateral
