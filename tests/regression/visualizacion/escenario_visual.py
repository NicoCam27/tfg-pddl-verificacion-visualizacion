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
from simulador_pddl.visualizacion.panel_lateral import (
    _COLOR_BARRA_LISTA,
    _COLOR_FILA_BAJO_RATON,
    _COLOR_FONDO_PANEL,
    _COLOR_MANDO_LISTA,
    _COLOR_PESTANA,
    _COLOR_PESTANA_ELEGIDA,
    PanelLateral,
)
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_POR_DEFECTO,
    _ANCHO_POR_DEFECTO,
    _COLOR_BOTON,
)

if TYPE_CHECKING:
    from simulador_pddl import Objetivo
    from simulador_pddl.visualizacion.colores import _Color

# El tamaño de la ventana de casi todas las pruebas: el que tiene por defecto,
# que es el que ve el usuario al abrirla. Su escala es 1.
TAMANO_VENTANA = (_ANCHO_POR_DEFECTO, _ALTO_POR_DEFECTO)

# Un tamaño distinto del anterior, para las pruebas que cambian el de la ventana
# o la abren con otro. No tiene nada de particular: su escala no es 1.
OTRO_TAMANO = (1000, 700)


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


def evento_raton(
    tipo_evento: int, posicion: tuple[int, int], boton: int = pygame.BUTTON_LEFT
) -> pygame.event.Event:
    """Devuelve un evento ``tipo_evento`` del ratón en ``posicion``.

    Es del botón izquierdo, salvo que se dé otro en ``boton``.
    """
    return pygame.event.Event(tipo_evento, pos=posicion, button=boton)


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


class Lienzo(pygame.Surface):
    """Una superficie que apunta cada imagen que se pega en ella, y dónde.

    Un panel prepara cada texto como una imagen y la pega en la pantalla: así se
    sabe en qué sitio queda cada uno.

    Attributes:
        pegadas: De cada imagen pegada, la imagen, el rectángulo que ocupa y la
            zona a la que estaba limitado el dibujo en ese momento (la superficie
            entera, si no se había limitado): lo que queda fuera de ella no se ve.
    """

    def __init__(self, tamano: tuple[int, int]) -> None:
        super().__init__(tamano)
        self.pegadas: list[tuple[pygame.Surface, pygame.Rect, pygame.Rect]] = []

    def blit(self, source: Any, dest: Any, *args: Any, **kwargs: Any) -> pygame.Rect:
        """Pega ``source`` en ``dest`` y lo apunta con el rectángulo que ocupa."""
        # ``dest`` es una esquina superior izquierda o un rectángulo que empieza
        # en ella.
        esquina = dest.topleft if isinstance(dest, pygame.Rect) else dest
        self.pegadas.append((source, source.get_rect(topleft=esquina), self.get_clip()))
        return super().blit(source, dest, *args, **kwargs)


@dataclasses.dataclass(frozen=True)
class Fila:
    """Una fila de la lista de una pestaña del panel lateral, tal como se dibuja.

    Attributes:
        color: El color del cuadrado con que empieza la fila.
        titulo: El texto de la fila. Si no cabe en una línea, el panel lo parte en
            varias: aquí están unidas otra vez, con un espacio.
        detalles: Las líneas de letra más pequeña que hay debajo del título, de
            arriba abajo, como se dibujan: un detalle que no cabe en una línea
            ocupa varias.
        progreso: La parte rellena de la barra de progreso de la fila, de 0 a 1, o
            ``None`` si la fila no tiene barra.
        resaltada: Si la fila se dibuja sobre el fondo más claro de la fila que
            está bajo el ratón.
        rectangulo: Lo que ocupa la primera línea del título, que sirve para
            pulsar la fila y para saber a qué altura está.
    """

    color: _Color
    titulo: str
    detalles: list[str]
    progreso: float | None
    resaltada: bool
    rectangulo: pygame.Rect


@dataclasses.dataclass(frozen=True)
class DibujoDelPanelLateral:
    """Lo que el panel lateral ha dibujado en un fotograma.

    De la lista de la pestaña elegida solo tiene lo que se ve: lo que el
    desplazamiento deja fuera de la zona de la lista no está.

    Attributes:
        rectangulos: De cada rectángulo relleno, su color y el rectángulo, en el
            orden en que se dibujaron.
        lineas: El rectángulo que ocupa cada línea recta: el borde izquierdo del
            panel y la línea de debajo de las pestañas.
        textos: De cada texto, el texto, el rectángulo donde se dibuja y la letra
            con que se escribe: ``"texto"`` (la normal), ``"detalle"`` (la
            pequeña), ``"estado"`` (la del estado del plan) o ``"boton"``.
        partes_visibles: La parte que se ve de cada rectángulo, línea y texto.
        zona_lista: La zona de la lista de la pestaña elegida. No se dibuja: es
            la que el panel calcula al dibujarse.
    """

    rectangulos: list[tuple[_Color, pygame.Rect]]
    lineas: list[pygame.Rect]
    textos: list[tuple[str, pygame.Rect, str]]
    partes_visibles: list[pygame.Rect]
    zona_lista: pygame.Rect

    def rectangulos_de(self, color: _Color) -> list[pygame.Rect]:
        """Devuelve cada rectángulo relleno de ese color."""
        return [
            rectangulo
            for color_rectangulo, rectangulo in self.rectangulos
            if color_rectangulo == color
        ]

    def esta_abierto(self) -> bool:
        """Devuelve si se ha dibujado el panel, y no solo su botón."""
        return bool(self.rectangulos_de(_COLOR_FONDO_PANEL))

    def fondo(self) -> pygame.Rect:
        """Devuelve el fondo del panel, que es todo lo que ocupa, si está abierto."""
        [fondo] = self.rectangulos_de(_COLOR_FONDO_PANEL)
        return fondo

    def boton(self) -> tuple[str, pygame.Rect]:
        """Devuelve la etiqueta del botón que abre y cierra el panel, y el botón."""
        [etiqueta] = [texto for texto, _, letra in self.textos if letra == "boton"]
        [rectangulo] = self.rectangulos_de(_COLOR_BOTON)
        return etiqueta, rectangulo

    def pestanas(self) -> dict[str, tuple[_Color, pygame.Rect]]:
        """Devuelve el color y el rectángulo de cada pestaña, por su nombre.

        Van en el orden en que se dibujan, de izquierda a derecha.
        """
        fondos = [
            (color, rectangulo)
            for color, rectangulo in self.rectangulos
            if color in (_COLOR_PESTANA, _COLOR_PESTANA_ELEGIDA)
        ]
        pestanas = {}
        for color, rectangulo in fondos:
            # El nombre de cada pestaña se dibuja centrado en ella.
            [nombre] = [
                texto
                for texto, rectangulo_texto, _ in self.textos
                if rectangulo_texto.center == rectangulo.center
            ]
            pestanas[nombre] = (color, rectangulo)
        return pestanas

    def cabecera(self) -> list[str]:
        """Devuelve los textos que hay entre el botón y las pestañas, de arriba abajo.

        Son el tiempo simulado, el estado del plan y la línea de los objetivos.
        """
        arriba_pestanas = min(
            rectangulo.top for _, rectangulo in self.pestanas().values()
        )
        lineas = [
            (rectangulo.top, texto)
            for texto, rectangulo, letra in self.textos
            if letra != "boton" and rectangulo.bottom <= arriba_pestanas
        ]
        return [texto for _, texto in sorted(lineas)]

    def estado_del_plan(self) -> tuple[str, _Color]:
        """Devuelve el estado del plan y el color del recuadro en que se escribe."""
        [(estado, rectangulo_texto)] = [
            (texto, rectangulo)
            for texto, rectangulo, letra in self.textos
            if letra == "estado"
        ]
        # El estado se dibuja centrado en su recuadro.
        [color] = [
            color
            for color, rectangulo in self.rectangulos
            if rectangulo.center == rectangulo_texto.center
        ]
        return estado, color

    def filas(self) -> list[Fila]:
        """Devuelve las filas de la lista que se ven, de arriba abajo.

        Una fila empieza en un cuadrado de color pegado a la izquierda de la
        lista. A su derecha van el título y, debajo, los detalles. La fila de
        una acción en ejecución tiene además, debajo de los detalles, una barra
        de progreso. Una fila cuyo cuadrado ha quedado fuera de la zona de la
        lista no cuenta.
        """
        zona = self.zona_lista
        # El fondo de la fila bajo el ratón también empieza en la izquierda de la
        # lista, pero ocupa todo su ancho.
        cuadrados = sorted(
            (
                (rectangulo.top, color, rectangulo)
                for color, rectangulo in self.rectangulos
                if zona.colliderect(rectangulo)
                and rectangulo.left == zona.left
                and rectangulo.width < zona.width // 2
            ),
        )
        resaltes = self.rectangulos_de(_COLOR_FILA_BAJO_RATON)
        filas = []
        for indice, (arriba, color, cuadrado) in enumerate(cuadrados):
            # La fila llega hasta donde empieza la siguiente.
            siguientes = cuadrados[indice + 1 :]
            abajo = siguientes[0][0] if siguientes else zona.bottom
            suyos = [
                (texto, rectangulo, letra)
                for texto, rectangulo, letra in self.textos
                if rectangulo.left > cuadrado.right and arriba <= rectangulo.top < abajo
            ]
            # Los textos van en el orden en que se dibujan: el primero es la
            # primera línea del título.
            _, primera_linea, _ = suyos[0]
            titulo = [texto for texto, _, letra in suyos if letra == "texto"]
            detalles = [texto for texto, _, letra in suyos if letra == "detalle"]
            # Solo la fila de una acción en ejecución tiene barra de progreso:
            # va debajo de los detalles, alineada con ellos. Son dos
            # rectángulos: el fondo, con todo su ancho, y el relleno, dibujado
            # sobre él, que mide la parte de la acción que ya se ha ejecutado.
            # Se reconocen porque son los únicos rectángulos de la fila que
            # quedan a la derecha del cuadrado.
            barras = [
                (color_barra, rectangulo)
                for color_barra, rectangulo in self.rectangulos
                if cuadrado.right < rectangulo.left < zona.right
                and arriba <= rectangulo.top < abajo
            ]
            progreso = None
            if barras:
                (_, fondo), *rellenos = barras
                # En el instante en que la acción empieza, el relleno aún no
                # mide nada y no está entre lo que se ve.
                relleno = rellenos[0][1].width if rellenos else 0
                progreso = relleno / fondo.width
            filas.append(
                Fila(
                    color=color,
                    titulo=" ".join(titulo),
                    detalles=detalles,
                    progreso=progreso,
                    resaltada=any(resalte.contains(cuadrado) for resalte in resaltes),
                    rectangulo=primera_linea,
                )
            )
        return filas

    def lineas_sueltas(self) -> list[str]:
        """Devuelve los textos de la lista que no son de ninguna fila, de arriba abajo.

        Empiezan en la izquierda de la lista, donde las filas tienen su cuadrado:
        son los títulos de los grupos de objetos y el aviso de una lista vacía.
        """
        zona = self.zona_lista
        lineas = [
            (rectangulo.top, texto)
            for texto, rectangulo, _ in self.textos
            if zona.colliderect(rectangulo) and rectangulo.left == zona.left
        ]
        return [texto for _, texto in sorted(lineas)]

    def barras_de_la_lista(self) -> list[pygame.Rect]:
        """Devuelve la barra de la derecha de la lista, o nada si no se dibuja.

        Se distingue del fondo de una barra de progreso, que tiene su mismo
        color, en que queda a la derecha de la zona de la lista.
        """
        return [
            rectangulo
            for rectangulo in self.rectangulos_de(_COLOR_BARRA_LISTA)
            if rectangulo.left >= self.zona_lista.right
        ]

    def barra_de_la_lista(self) -> pygame.Rect:
        """Devuelve la barra de la derecha de la lista. Solo si se dibuja."""
        [barra] = self.barras_de_la_lista()
        return barra

    def mando_de_la_lista(self) -> pygame.Rect:
        """Devuelve el mando de la barra de la lista. Solo si hay barra."""
        [mando] = self.rectangulos_de(_COLOR_MANDO_LISTA)
        return mando


class EscenarioDePanelLateral(unittest.TestCase):
    """Base de las pruebas del panel lateral: un plan corto y el panel solo.

    El plan es el de ``crear_mundo_de_entrega()``: el dron coge una caja de t=0 a
    t=1, la lleva a otra localización de t=1 a t=2 y la entrega de t=2 a t=3. No
    tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea el mundo y el panel, cerrado, en la ventana por defecto."""
        pygame.init()
        self.addCleanup(pygame.quit)
        self.mundo = crear_mundo_de_entrega()
        self.crear_panel(*TAMANO_VENTANA)

    def crear_panel(self, ancho: int, alto: int) -> None:
        """Crea el panel lateral de una ventana de ese tamaño, cerrado.

        El alto del panel de control es el que tiene en una ventana así.
        """
        self.ancho, self.alto = ancho, alto
        self.alto_panel_control = PanelControl(ancho, alto)._alto_panel
        self.lateral = PanelLateral(ancho, alto, self.alto_panel_control)

    def clic_en(
        self, posicion: tuple[int, int], boton: int = pygame.BUTTON_LEFT
    ) -> bool:
        """Pulsa un botón del ratón en ``posicion``: por defecto, el izquierdo.

        Returns:
            Lo que el panel devuelve: si el clic lo ha abierto o cerrado.
        """
        return self.lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, posicion, boton)
        )

    def pulsar_boton_del_panel(self) -> bool:
        """Pulsa con el ratón el botón que abre y cierra el panel.

        Returns:
            Lo que el panel devuelve: si el clic lo ha abierto o cerrado.
        """
        return self.clic_en(self.lateral._boton._rectangulo.center)

    def elegir_pestana(self, nombre: str) -> None:
        """Pulsa con el ratón la pestaña ``"Plan"``, ``"Objetivos"`` u ``"Objetos"``.

        El panel tiene que estar abierto. Se dibuja antes, porque las pestañas se
        colocan al dibujarlo.
        """
        _, pestana = self.dibujar_panel().pestanas()[nombre]
        self.clic_en(pestana.center)

    def girar_rueda(self, unidades: int, raton: tuple[int, int]) -> None:
        """Gira la rueda del ratón con el ratón en ``raton``.

        Args:
            unidades: Cuánto se gira: positivo hacia arriba y negativo hacia abajo.
            raton: Dónde está el ratón.
        """
        evento = pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=unidades)
        with mock.patch("pygame.mouse.get_pos", return_value=raton):
            self.lateral._gestionar_evento(evento)

    def dibujar_panel(
        self, mundo: Mundo | None = None, raton: tuple[int, int] = (0, 0)
    ) -> DibujoDelPanelLateral:
        """Dibuja un fotograma del panel y devuelve lo que se ha dibujado.

        Se apunta cada rectángulo, línea y texto que el panel pide a pygame, que
        los dibuja igualmente en una superficie del tamaño de la ventana. De lo
        que se dibuja en la lista solo se apunta lo que se ve.

        Args:
            mundo: El mundo que se muestra. Por defecto, el del escenario.
            raton: Dónde está el ratón. Por defecto, en una esquina de la
                ventana, lejos del panel.
        """
        mundo = self.mundo if mundo is None else mundo
        lateral = self.lateral
        lienzo = Lienzo((self.ancho, self.alto))
        # Los rectángulos rellenos que se ven, con su color, por el que se reconocen.
        rectangulos: list[tuple[_Color, pygame.Rect]] = []
        # Las líneas del panel: su borde izquierdo y la de debajo de las pestañas.
        lineas: list[pygame.Rect] = []
        # Lo que se ve de cada rectángulo, línea y texto, recortado a la zona de la
        # lista.
        partes_visibles: list[pygame.Rect] = []
        # El texto de cada imagen que prepara una fuente, y con qué letra.
        texto_de: list[tuple[pygame.Surface, str, str]] = []
        dibujar_rectangulo, dibujar_linea = pygame.draw.rect, pygame.draw.line

        def se_ve(rectangulo: pygame.Rect, zona: pygame.Rect) -> bool:
            """Apunta la parte de ``rectangulo`` que se ve y devuelve si hay alguna.

            Si el dibujo no está limitado a una zona, se apunta entero, aunque
            se salga de la ventana: así se nota si el panel dibuja fuera de ella.
            """
            if zona == lienzo.get_rect():
                partes_visibles.append(rectangulo)
                return True
            if not zona.colliderect(rectangulo):
                return False
            partes_visibles.append(rectangulo.clip(zona))
            return True

        def apuntar_rectangulo(*args: Any, **kwargs: Any) -> pygame.Rect:
            # Solo cuenta el relleno: el borde del botón, que se dibuja con un
            # grosor, ocupa el mismo rectángulo.
            superficie, color, forma, *grosor = args
            rectangulo = pygame.Rect(forma)
            if not grosor and se_ve(rectangulo, superficie.get_clip()):
                rectangulos.append((color, rectangulo))
            return dibujar_rectangulo(*args, **kwargs)

        def apuntar_linea(*args: Any, **kwargs: Any) -> pygame.Rect:
            linea = dibujar_linea(*args, **kwargs)
            lineas.append(linea)
            partes_visibles.append(linea)
            return linea

        def envolver(fuente: pygame.font.Font, letra: str) -> mock.Mock:
            """Devuelve la fuente envuelta para apuntar el texto de cada imagen."""

            def preparar(texto: str, *args: Any) -> pygame.Surface:
                imagen = fuente.render(texto, *args)
                texto_de.append((imagen, texto, letra))
                return imagen

            envuelta = mock.Mock(wraps=fuente)
            envuelta.render.side_effect = preparar
            return envuelta

        boton = lateral._boton
        with (
            mock.patch("pygame.draw.rect", apuntar_rectangulo),
            mock.patch("pygame.draw.line", apuntar_linea),
            mock.patch("pygame.mouse.get_pos", return_value=raton),
            mock.patch.object(
                lateral, "_fuente_texto", envolver(lateral._fuente_texto, "texto")
            ),
            mock.patch.object(
                lateral, "_fuente_detalle", envolver(lateral._fuente_detalle, "detalle")
            ),
            mock.patch.object(
                lateral, "_fuente_estado", envolver(lateral._fuente_estado, "estado")
            ),
            mock.patch.object(boton, "_fuente", envolver(boton._fuente, "boton")),
        ):
            lateral._dibujar(lienzo, mundo._simulacion)

        textos = [
            (texto, rectangulo, letra)
            for imagen, rectangulo, zona in lienzo.pegadas
            for imagen_del_texto, texto, letra in texto_de
            if imagen is imagen_del_texto and se_ve(rectangulo, zona)
        ]
        return DibujoDelPanelLateral(
            rectangulos, lineas, textos, partes_visibles, lateral._zona_lista.copy()
        )
