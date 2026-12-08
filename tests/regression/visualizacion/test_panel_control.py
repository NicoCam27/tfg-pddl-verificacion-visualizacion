"""Pruebas del ``PanelControl``: sus botones, su deslizador y los textos que muestra."""

from __future__ import annotations

import dataclasses
import unittest
from typing import TYPE_CHECKING, Any
from unittest import mock

import pygame

from regression.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO
from regression.visualizacion.escenario_visual import (
    TAMANO_VENTANA,
    crear_mundo_con_dos_brazos,
    crear_mundo_de_entrega,
    evento_raton,
)
from simulador_pddl import Brazo, Caja, CogerCaja, Dron, Mundo
from simulador_pddl.visualizacion.panel_control import PanelControl
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
    _COLOR_BOTON,
    _COLOR_BOTON_DESACTIVADO,
)

if TYPE_CHECKING:
    from simulador_pddl import Accion
    from simulador_pddl.visualizacion.colores import _Color

# Los botones del ratón que no son el izquierdo. La rueda también cuenta: al
# girarla, pygame envía un ``MOUSEBUTTONDOWN`` con el botón 4 o el 5.
OTROS_BOTONES_DEL_RATON = (
    pygame.BUTTON_MIDDLE,
    pygame.BUTTON_RIGHT,
    pygame.BUTTON_WHEELUP,
    pygame.BUTTON_WHEELDOWN,
)


class Lienzo(pygame.Surface):
    """Una superficie que apunta cada imagen que se pega en ella, y dónde.

    El panel prepara cada texto como una imagen y la pega en la pantalla: así se
    sabe en qué sitio queda cada uno.
    """

    def __init__(self, tamano: tuple[int, int]) -> None:
        super().__init__(tamano)
        self.pegadas: list[tuple[pygame.Surface, pygame.Rect]] = []

    def blit(self, source: Any, dest: Any, *args: Any, **kwargs: Any) -> pygame.Rect:
        """Pega ``source`` en ``dest`` y lo apunta con el rectángulo que ocupa."""
        # ``dest`` es una esquina superior izquierda o un rectángulo que empieza
        # en ella.
        esquina = dest.topleft if isinstance(dest, pygame.Rect) else dest
        self.pegadas.append((source, source.get_rect(topleft=esquina)))
        return super().blit(source, dest, *args, **kwargs)


@dataclasses.dataclass(frozen=True)
class DibujoDelPanel:
    """Lo que el panel de control ha dibujado en un fotograma.

    Attributes:
        rectangulos: De cada rectángulo relleno, su color y el rectángulo. Son los
            tres botones, de izquierda a derecha.
        circulos: De cada círculo, su color, su centro y su radio. Solo hay uno:
            el mando del deslizador.
        lineas: El rectángulo que ocupa cada línea recta: la barra del deslizador
            y, después, sus marcas, de izquierda a derecha.
        textos: Cada texto, con el rectángulo donde se dibuja.
    """

    rectangulos: list[tuple[_Color, pygame.Rect]]
    circulos: list[tuple[_Color, tuple[int, int], int]]
    lineas: list[pygame.Rect]
    textos: list[tuple[str, pygame.Rect]]

    def marcas(self) -> list[tuple[int, int]]:
        """Devuelve el centro de cada marca del deslizador, de izquierda a derecha."""
        return [marca.center for marca in self.lineas[1:]]

    def mando(self) -> tuple[tuple[int, int], int]:
        """Devuelve el centro y el radio del mando del deslizador."""
        ((_, centro, radio),) = self.circulos
        return centro, radio

    def lineas_de_texto(self) -> list[tuple[str, pygame.Rect]]:
        """Devuelve las dos líneas de texto que hay encima de los botones.

        Van de arriba abajo: el recuento de acciones y la línea de estado, cada
        una con el rectángulo donde se dibuja.
        """
        arriba_botones = self.rectangulos[0][1].top
        return sorted(
            (
                (texto, rectangulo)
                for texto, rectangulo in self.textos
                if rectangulo.bottom <= arriba_botones
            ),
            key=lambda linea: linea[1].top,
        )

    def figuras(self) -> list[pygame.Rect]:
        """Devuelve el rectángulo que ocupa cada cosa dibujada, textos incluidos.

        De un círculo, el cuadrado que lo rodea.
        """
        cuadrados = [
            pygame.Rect(x - radio, y - radio, 2 * radio, 2 * radio)
            for _, (x, y), radio in self.circulos
        ]
        return [
            *(rectangulo for _, rectangulo in self.rectangulos),
            *cuadrados,
            *self.lineas,
            *(rectangulo for _, rectangulo in self.textos),
        ]


class EscenarioDePanelDeControl(unittest.TestCase):
    """Base de las pruebas del panel de control: un plan corto y el panel.

    El plan es el de ``crear_mundo_de_entrega()``: el dron coge una caja de t=0 a
    t=1, la lleva a otra localización de t=1 a t=2 y la entrega de t=2 a t=3. No
    tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea el mundo y el panel, en una ventana de 1000 por 700 píxeles."""
        pygame.init()
        self.addCleanup(pygame.quit)
        self.mundo = crear_mundo_de_entrega()
        self.control = PanelControl(*TAMANO_VENTANA)

    def clic_en(self, posicion: tuple[int, int]) -> bool:
        """Pulsa el botón izquierdo del ratón en ``posicion``.

        Returns:
            Lo que el panel devuelve: si el clic ha pulsado el botón de reiniciar.
        """
        return self.control._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, posicion)
        )

    def clic_en_boton(self, nombre: str) -> bool:
        """Pulsa con el ratón el centro del botón ``"reproducir"``, ``"pausar"``...

        Returns:
            Lo que el panel devuelve: si el clic ha pulsado el botón de reiniciar.
        """
        boton = getattr(self.control, f"_boton_{nombre}")
        return self.clic_en(boton._rectangulo.center)

    def dibujar_panel(self, mundo: Mundo | None = None) -> DibujoDelPanel:
        """Dibuja un fotograma del panel y devuelve lo que se ha dibujado.

        Se apunta cada rectángulo, círculo, línea y texto que el panel pide a
        pygame, que los dibuja igualmente en una superficie del tamaño de la
        ventana.

        Args:
            mundo: El mundo cuyo plan se muestra. Por defecto, el del escenario.
        """
        mundo = self.mundo if mundo is None else mundo
        lienzo = Lienzo((self.control._ancho, self.control._alto))
        rectangulos: list[tuple[_Color, pygame.Rect]] = []
        circulos: list[tuple[_Color, tuple[int, int], int]] = []
        lineas: list[pygame.Rect] = []
        # El texto de cada imagen que prepara una fuente.
        texto_de: list[tuple[pygame.Surface, str]] = []
        dibujar_rectangulo, dibujar_circulo = pygame.draw.rect, pygame.draw.circle
        dibujar_linea = pygame.draw.line

        def apuntar_rectangulo(*args: Any, **kwargs: Any) -> pygame.Rect:
            # Solo cuenta el relleno: el borde, que se dibuja con un grosor,
            # ocupa el mismo rectángulo.
            _, color, rectangulo, *grosor = args
            if not grosor:
                rectangulos.append((color, rectangulo))
            return dibujar_rectangulo(*args, **kwargs)

        def apuntar_circulo(*args: Any, **kwargs: Any) -> pygame.Rect:
            _, color, centro, radio = args
            circulos.append((color, centro, radio))
            return dibujar_circulo(*args, **kwargs)

        def apuntar_linea(*args: Any, **kwargs: Any) -> pygame.Rect:
            lineas.append(dibujar_linea(*args, **kwargs))
            return lineas[-1]

        def envolver(fuente: pygame.font.Font) -> mock.Mock:
            """Devuelve la fuente envuelta para apuntar el texto de cada imagen."""

            def preparar(texto: str, *args: Any) -> pygame.Surface:
                imagen = fuente.render(texto, *args)
                texto_de.append((imagen, texto))
                return imagen

            envuelta = mock.Mock(wraps=fuente)
            envuelta.render.side_effect = preparar
            return envuelta

        control = self.control
        reproducir, pausar = control._boton_reproducir, control._boton_pausar
        reiniciar, deslizador = control._boton_reiniciar, control._deslizador
        with (
            mock.patch("pygame.draw.rect", apuntar_rectangulo),
            mock.patch("pygame.draw.circle", apuntar_circulo),
            mock.patch("pygame.draw.line", apuntar_linea),
            mock.patch.object(control, "_fuente_info", envolver(control._fuente_info)),
            mock.patch.object(reproducir, "_fuente", envolver(reproducir._fuente)),
            mock.patch.object(pausar, "_fuente", envolver(pausar._fuente)),
            mock.patch.object(reiniciar, "_fuente", envolver(reiniciar._fuente)),
            mock.patch.object(deslizador, "_fuente", envolver(deslizador._fuente)),
        ):
            control._dibujar(lienzo, mundo._simulacion)

        textos = [
            (texto, rectangulo)
            for imagen, rectangulo in lienzo.pegadas
            for imagen_del_texto, texto in texto_de
            if imagen is imagen_del_texto
        ]
        return DibujoDelPanel(rectangulos, circulos, lineas, textos)


class TestBotonesDelPanelDeControl(EscenarioDePanelDeControl):
    """Los botones de reproducir, pausar y reiniciar.

    El panel no avanza la simulación ni la reinicia: solo guarda si se está
    reproduciendo, que la ventana lee en cada fotograma, y le dice cuándo se ha
    pulsado reiniciar.
    """

    def test_el_panel_empieza_en_pausa(self) -> None:
        """Comprueba que la simulación no se reproduce hasta que se pulsa un botón."""
        self.assertFalse(self.control._reproduciendo)

    def test_el_boton_de_reproducir_pone_en_marcha_la_reproduccion(self) -> None:
        """Comprueba que un clic en reproducir hace que la simulación avance."""
        self.clic_en_boton("reproducir")

        self.assertTrue(self.control._reproduciendo)

    def test_el_boton_de_pausar_detiene_la_reproduccion(self) -> None:
        """Comprueba que un clic en pausar hace que la simulación deje de avanzar."""
        self.clic_en_boton("reproducir")

        self.clic_en_boton("pausar")

        self.assertFalse(self.control._reproduciendo)

    def test_el_boton_de_reiniciar_detiene_la_reproduccion(self) -> None:
        """Comprueba que un clic en reiniciar deja la simulación en pausa."""
        self.clic_en_boton("reproducir")

        self.clic_en_boton("reiniciar")

        self.assertFalse(self.control._reproduciendo)

    def test_solo_el_boton_de_reiniciar_avisa_a_la_ventana(self) -> None:
        """Comprueba que el panel solo dice que atiende un clic si es en reiniciar.

        La simulación la reinicia la ventana, que necesita saber cuándo. Reproducir
        y pausar solo cambian lo que guarda el panel.
        """
        self.assertFalse(self.clic_en_boton("reproducir"))
        self.assertFalse(self.clic_en_boton("pausar"))
        self.assertTrue(self.clic_en_boton("reiniciar"))

    def test_un_clic_fuera_de_los_botones_no_pulsa_ninguno(self) -> None:
        """Comprueba que un clic encima de los botones, en el texto, no hace nada."""
        encima_del_boton = self.control._boton_reproducir._rectangulo.move(0, -30)

        self.assertFalse(self.clic_en(encima_del_boton.center))

        self.assertFalse(self.control._reproduciendo)

    def test_los_otros_botones_del_raton_no_pulsan_un_boton(self) -> None:
        """Comprueba que solo el botón izquierdo del ratón pulsa un botón del panel.

        Ni el botón central, ni el derecho, ni la rueda ponen en marcha la
        reproducción con el ratón sobre el botón de reproducir.
        """
        centro = self.control._boton_reproducir._rectangulo.center

        for boton_raton in OTROS_BOTONES_DEL_RATON:
            with self.subTest(boton_raton=boton_raton):
                self.control._gestionar_evento(
                    pygame.event.Event(
                        pygame.MOUSEBUTTONDOWN, pos=centro, button=boton_raton
                    )
                )

                self.assertFalse(self.control._reproduciendo)

    def test_si_no_se_puede_reproducir_el_boton_de_reproducir_no_responde(
        self,
    ) -> None:
        """Comprueba que un clic en reproducir no hace nada si no se puede reproducir.

        La ventana se lo dice al panel cuando el plan ha terminado o ha fallado
        una acción: ya no queda nada que reproducir.
        """
        self.control._permitir_reproducir(puede=False)

        self.clic_en_boton("reproducir")

        self.assertFalse(self.control._reproduciendo)

    def test_al_dejar_de_poder_reproducir_la_reproduccion_se_detiene(self) -> None:
        """Comprueba que la simulación deja de avanzar cuando no queda nada más."""
        self.clic_en_boton("reproducir")

        self.control._permitir_reproducir(puede=False)

        self.assertFalse(self.control._reproduciendo)

    def test_al_volver_a_poder_reproducir_el_boton_responde_otra_vez(self) -> None:
        """Comprueba que el botón de reproducir se recupera, p. ej. tras reiniciar."""
        self.control._permitir_reproducir(puede=False)

        self.control._permitir_reproducir(puede=True)
        self.clic_en_boton("reproducir")

        self.assertTrue(self.control._reproduciendo)

    def test_el_boton_de_reproducir_se_atenua_cuando_no_responde(self) -> None:
        """Comprueba que el botón de reproducir cambia de color si no se puede pulsar.

        Los otros dos, que siempre responden, se dibujan con el color normal.
        """
        self.control._permitir_reproducir(puede=False)

        dibujo = self.dibujar_panel()

        self.assertEqual(
            [color for color, _ in dibujo.rectangulos],
            [_COLOR_BOTON_DESACTIVADO, _COLOR_BOTON, _COLOR_BOTON],
        )

    def test_cada_boton_se_dibuja_con_su_etiqueta_dentro(self) -> None:
        """Comprueba que cada botón se dibuja con su nombre, en el orden de siempre.

        Cada etiqueta queda dentro del rectángulo de su botón.
        """
        dibujo = self.dibujar_panel()

        etiquetas = ["Reproducir", "Pausar", "Reiniciar"]
        textos = dict(dibujo.textos)
        for (_, boton), etiqueta in zip(dibujo.rectangulos, etiquetas, strict=True):
            self.assertTrue(boton.contains(textos[etiqueta]), etiqueta)


class TestDeslizadorDeVelocidad(EscenarioDePanelDeControl):
    """El deslizador con el que se elige la velocidad de reproducción.

    Es una barra con siete marcas, una por velocidad, y un mando que se lleva a
    una de ellas con un clic o arrastrándolo. La ventana lee la velocidad elegida
    en cada fotograma.
    """

    VELOCIDADES = (0.25, 0.5, 1, 2, 4, 8, 16)

    def setUp(self) -> None:
        """Mira dónde están las marcas de la barra y cuánto mide el mando."""
        super().setUp()
        dibujo = self.dibujar_panel()
        self.marcas = dibujo.marcas()
        _, self.radio_mando = dibujo.mando()

    def mover_raton_a(self, posicion: tuple[int, int]) -> None:
        """Mueve el ratón a ``posicion``."""
        self.control._gestionar_evento(evento_raton(pygame.MOUSEMOTION, posicion))

    def soltar_en(self, posicion: tuple[int, int]) -> None:
        """Suelta el botón izquierdo del ratón en ``posicion``."""
        self.control._gestionar_evento(evento_raton(pygame.MOUSEBUTTONUP, posicion))

    def test_la_velocidad_inicial_es_la_normal(self) -> None:
        """Comprueba que el panel empieza a velocidad 1."""
        self.assertEqual(self.control._velocidad, 1)

    def test_la_barra_tiene_una_marca_por_velocidad(self) -> None:
        """Comprueba que un clic en cada marca elige su velocidad.

        Las siete marcas van de la velocidad más lenta, a la izquierda, a la más
        rápida, a la derecha.
        """
        self.assertEqual(len(self.marcas), len(self.VELOCIDADES))

        for marca, velocidad in zip(self.marcas, self.VELOCIDADES, strict=True):
            with self.subTest(velocidad=velocidad):
                self.clic_en(marca)

                self.assertEqual(self.control._velocidad, velocidad)

    def test_las_marcas_van_de_un_extremo_a_otro_de_la_barra(self) -> None:
        """Comprueba que la velocidad más lenta y la más rápida están en las puntas.

        La primera marca está donde empieza la barra, y la última, donde acaba.
        """
        barra = self.dibujar_panel().lineas[0]

        (primera, _), (ultima, _) = self.marcas[0], self.marcas[-1]
        self.assertEqual(primera, barra.left)
        # El borde derecho de un rectángulo de pygame es el primer píxel de fuera.
        self.assertEqual(ultima, barra.right - 1)

    def test_un_clic_entre_dos_marcas_elige_la_mas_cercana(self) -> None:
        """Comprueba que no hace falta acertar en una marca.

        El clic cae entre la marca de 4x y la de 8x, más cerca de la de 4x.
        """
        (x_4x, y), (x_8x, _) = self.marcas[4], self.marcas[5]
        un_tercio_del_tramo = (x_8x - x_4x) // 3

        self.clic_en((x_4x + un_tercio_del_tramo, y))

        self.assertEqual(self.control._velocidad, 4)

    def test_un_clic_en_la_punta_del_mando_tambien_cuenta(self) -> None:
        """Comprueba que la barra se puede pulsar un radio del mando más allá.

        El mando sobresale de la barra cuando está en un extremo, y también por
        arriba y por abajo. El clic cae a la izquierda de la primera marca y por
        encima de la barra, a menos de un radio en las dos direcciones.
        """
        x, y = self.marcas[0]
        casi_un_radio = self.radio_mando - 1

        self.clic_en((x - casi_un_radio, y - casi_un_radio))

        self.assertEqual(self.control._velocidad, 0.25)

    def test_un_clic_lejos_de_la_barra_no_cambia_la_velocidad(self) -> None:
        """Comprueba que un clic a más de un radio del mando de la barra no cuenta.

        El clic cae a la altura de la última marca, justo por encima de donde
        llegaría el mando.
        """
        x, y = self.marcas[-1]

        self.clic_en((x, y - self.radio_mando - 1))

        self.assertEqual(self.control._velocidad, 1)

    def test_los_otros_botones_del_raton_no_cambian_la_velocidad(self) -> None:
        """Comprueba que solo el botón izquierdo del ratón mueve el mando.

        Si no se mirara qué botón es, girar la rueda sobre la barra cambiaría la
        velocidad. Después del clic tampoco empieza un arrastre.
        """
        for boton_raton in OTROS_BOTONES_DEL_RATON:
            with self.subTest(boton_raton=boton_raton):
                self.control._gestionar_evento(
                    pygame.event.Event(
                        pygame.MOUSEBUTTONDOWN, pos=self.marcas[-1], button=boton_raton
                    )
                )
                self.mover_raton_a(self.marcas[0])

                self.assertEqual(self.control._velocidad, 1)

    def test_arrastrar_el_mando_cambia_la_velocidad(self) -> None:
        """Comprueba que el mando sigue al ratón mientras el botón está pulsado.

        El clic es en la marca de la velocidad normal, donde está el mando, y el
        ratón va después a la marca de 8x.
        """
        self.clic_en(self.marcas[2])

        self.mover_raton_a(self.marcas[5])

        self.assertEqual(self.control._velocidad, 8)

    def test_al_arrastrar_no_hace_falta_seguir_sobre_la_barra(self) -> None:
        """Comprueba que el arrastre sigue aunque el ratón se aleje de la barra.

        El ratón va a la esquina superior izquierda de la ventana, lejos de la
        barra: cuenta como su extremo izquierdo, la velocidad más lenta.
        """
        self.clic_en(self.marcas[2])

        self.mover_raton_a((0, 0))

        self.assertEqual(self.control._velocidad, 0.25)

    def test_al_arrastrar_mas_alla_de_la_barra_el_mando_se_queda_en_su_extremo(
        self,
    ) -> None:
        """Comprueba que el mando no pasa de la última marca.

        El ratón sale de la ventana por la derecha, hasta el doble de su ancho:
        con el botón pulsado, pygame sigue diciendo dónde está. Cuenta como el
        extremo derecho de la barra, la velocidad más rápida.
        """
        ancho, _ = TAMANO_VENTANA
        _, y = self.marcas[2]
        self.clic_en(self.marcas[2])

        self.mover_raton_a((2 * ancho, y))

        self.assertEqual(self.control._velocidad, 16)

    def test_al_soltar_el_raton_termina_el_arrastre(self) -> None:
        """Comprueba que el mando deja de seguir al ratón cuando se suelta el botón."""
        self.clic_en(self.marcas[2])
        self.mover_raton_a(self.marcas[5])

        self.soltar_en(self.marcas[5])
        self.mover_raton_a(self.marcas[0])

        self.assertEqual(self.control._velocidad, 8)

    def test_soltar_otro_boton_del_raton_no_termina_el_arrastre(self) -> None:
        """Comprueba que el arrastre solo termina al soltar el botón izquierdo.

        Mientras se arrastra con el izquierdo, se suelta el derecho. El mando
        sigue al ratón después.
        """
        self.clic_en(self.marcas[2])

        self.control._gestionar_evento(
            pygame.event.Event(
                pygame.MOUSEBUTTONUP, pos=self.marcas[2], button=pygame.BUTTON_RIGHT
            )
        )
        self.mover_raton_a(self.marcas[5])

        self.assertEqual(self.control._velocidad, 8)

    def test_mover_el_raton_sin_pulsar_no_cambia_la_velocidad(self) -> None:
        """Comprueba que pasar el ratón por encima de la barra no mueve el mando."""
        self.mover_raton_a(self.marcas[5])

        self.assertEqual(self.control._velocidad, 1)

    def test_el_mando_se_dibuja_en_la_marca_de_su_velocidad(self) -> None:
        """Comprueba que el mando está donde la velocidad elegida.

        Al principio está en la tercera marca, la de la velocidad normal. Tras un
        clic en la última, se dibuja en ella.
        """
        al_principio, _ = self.dibujar_panel().mando()

        self.clic_en(self.marcas[-1])
        al_final, _ = self.dibujar_panel().mando()

        self.assertEqual(al_principio, self.marcas[2])
        self.assertEqual(al_final, self.marcas[-1])

    def test_la_etiqueta_dice_la_velocidad_elegida(self) -> None:
        """Comprueba que debajo de la barra se escribe la velocidad del mando."""
        al_principio = [texto for texto, _ in self.dibujar_panel().textos]

        self.clic_en(self.marcas[0])
        al_final = [texto for texto, _ in self.dibujar_panel().textos]

        self.assertIn("Velocidad: 1x", al_principio)
        self.assertIn("Velocidad: 0.25x", al_final)


class TestTextosDelPanelDeControl(EscenarioDePanelDeControl):
    """Las dos líneas de texto del panel: el recuento de acciones y la de estado.

    La línea de estado es la descripción de la última acción que ha empezado, o
    dice que la simulación está preparada si todavía no ha empezado ninguna.
    """

    def setUp(self) -> None:
        """Crea, en el depósito, un dron de dos brazos y dos cajas para otros planes."""
        super().setUp()
        self.coger, self.mover, self.entregar = self.mundo.acciones
        self.izquierdo, self.derecho = Brazo("izquierdo"), Brazo("derecho")
        self.dron = Dron("dron1", DEPOSITO, [self.izquierdo, self.derecho])
        self.caja1 = Caja("caja1", DEPOSITO, COMIDA)
        self.caja2 = Caja("caja2", DEPOSITO, COMIDA)

    def mundo_con(self, acciones: list[Accion]) -> Mundo:
        """Crea un mundo con ese plan, el dron de dos brazos y las dos cajas."""
        return Mundo(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja1, self.caja2],
            personas=[],
            contenidos=[COMIDA],
        )

    def recuento(self, mundo: Mundo | None = None) -> str:
        """Devuelve el recuento de acciones que el panel dibuja para ese mundo."""
        (recuento, _), _ = self.dibujar_panel(mundo).lineas_de_texto()
        return recuento

    def linea_de_estado(self, mundo: Mundo | None = None) -> str:
        """Devuelve la línea de estado que el panel dibuja para ese mundo."""
        _, (estado, _) = self.dibujar_panel(mundo).lineas_de_texto()
        return estado

    def test_antes_de_empezar_dice_que_la_simulacion_esta_preparada(self) -> None:
        """Comprueba la línea de estado cuando todavía no ha empezado ninguna acción."""
        self.assertEqual(self.linea_de_estado(), "Simulación preparada")

    def test_la_linea_de_estado_es_la_accion_que_esta_en_curso(self) -> None:
        """Comprueba que la línea de estado describe lo que el dron está haciendo.

        En t=1.5 el dron ya ha cogido la caja y se está moviendo.
        """
        self.mundo.avanzar_hasta(1.5)

        self.assertEqual(self.linea_de_estado(), self.mover.desc)

    def test_al_terminar_el_plan_se_queda_la_ultima_accion(self) -> None:
        """Comprueba que, acabado el plan, la línea de estado sigue con la entrega."""
        self.mundo.verificar()

        self.assertEqual(self.linea_de_estado(), self.entregar.desc)

    def test_al_reiniciar_vuelve_a_decir_que_la_simulacion_esta_preparada(
        self,
    ) -> None:
        """Comprueba que la línea de estado no recuerda la ejecución anterior."""
        self.mundo.avanzar_hasta(1.5)

        self.mundo.reiniciar()

        self.assertEqual(self.linea_de_estado(), "Simulación preparada")

    def test_si_dos_acciones_empiezan_a_la_vez_es_la_que_va_despues_en_el_plan(
        self,
    ) -> None:
        """Comprueba qué acción se muestra cuando dos empiezan en el mismo instante.

        El dron coge una caja con cada brazo, las dos en t=0. En el mismo instante
        las acciones empiezan en el orden del plan, así que la última que empieza
        es la segunda.
        """
        primera = CogerCaja(self.dron, self.izquierdo, self.caja1, 0, 1)
        segunda = CogerCaja(self.dron, self.derecho, self.caja2, 0, 1)
        mundo = self.mundo_con([primera, segunda])

        mundo.avanzar_hasta(0)

        self.assertEqual(self.linea_de_estado(mundo), segunda.desc)

    def test_la_ultima_accion_es_la_que_empezo_mas_tarde_no_la_ultima_del_plan(
        self,
    ) -> None:
        """Comprueba que cuenta el instante en que empieza cada acción, no su puesto.

        El plan está escrito al revés: primero la acción que empieza en t=1 y
        después la que empieza en t=0, que dura hasta t=3. En t=1.5 las dos están
        en curso, y la línea de estado es la de t=1.
        """
        en_t1 = CogerCaja(self.dron, self.derecho, self.caja2, 1, 1)
        en_t0 = CogerCaja(self.dron, self.izquierdo, self.caja1, 0, 3)
        mundo = self.mundo_con([en_t1, en_t0])

        mundo.avanzar_hasta(1.5)

        self.assertEqual(self.linea_de_estado(mundo), en_t1.desc)

    def test_una_accion_que_falla_al_empezar_no_llega_a_la_linea_de_estado(
        self,
    ) -> None:
        """Comprueba la línea de estado cuando una acción no puede empezar.

        En el plan de ``crear_mundo_con_dos_brazos()``, la entrega de t=1 falla al
        empezar, mientras el dron coge una caja desde t=0. La entrega no ha llegado
        a empezar, así que la línea de estado sigue con la acción de t=0. El
        fallo lo cuenta el mensaje de error, que dibuja el renderizador.
        """
        mundo = crear_mundo_con_dos_brazos()
        coger, _, _ = mundo.acciones

        mundo.verificar()

        self.assertEqual(self.linea_de_estado(mundo), coger.desc)

    def test_la_linea_de_estado_usa_la_descripcion_que_da_el_usuario(self) -> None:
        """Comprueba que una acción creada con ``desc`` se muestra con ese texto."""
        accion = CogerCaja(
            self.dron, self.izquierdo, self.caja1, 0, 1, desc="El dron carga la comida"
        )
        mundo = self.mundo_con([accion])

        mundo.avanzar_hasta(0)

        self.assertEqual(self.linea_de_estado(mundo), "El dron carga la comida")

    def test_una_linea_de_estado_larga_se_acorta_al_ancho_de_la_ventana(self) -> None:
        """Comprueba que una descripción que no cabe en la ventana se corta.

        La descripción tiene trescientas letras. La línea que se dibuja termina
        en ``"..."`` y deja a su derecha, al menos, el mismo margen que a su
        izquierda.
        """
        accion = CogerCaja(self.dron, self.izquierdo, self.caja1, 0, 1, desc="x" * 300)
        mundo = self.mundo_con([accion])
        mundo.avanzar_hasta(0)

        _, (estado, rectangulo) = self.dibujar_panel(mundo).lineas_de_texto()

        ancho, _ = TAMANO_VENTANA
        self.assertTrue(estado.endswith("..."))
        self.assertLessEqual(rectangulo.right, ancho - rectangulo.left)

    def test_las_dos_lineas_van_encima_de_los_botones_con_el_recuento_arriba(
        self,
    ) -> None:
        """Comprueba dónde se dibujan el recuento de acciones y la línea de estado.

        Son los dos únicos textos que hay encima de los botones. El recuento va
        arriba y la línea de estado debajo, sin pisarse, y las dos empiezan donde
        el primer botón.
        """
        dibujo = self.dibujar_panel()

        (_, recuento), (_, estado) = dibujo.lineas_de_texto()
        _, boton_reproducir = dibujo.rectangulos[0]
        self.assertLessEqual(recuento.bottom, estado.top)
        self.assertEqual(recuento.left, boton_reproducir.left)
        self.assertEqual(estado.left, boton_reproducir.left)

    def test_antes_de_empezar_todas_las_acciones_estan_pendientes(self) -> None:
        """Comprueba el recuento de acciones de un plan de tres que no ha empezado."""
        self.assertEqual(
            self.recuento(), "Pendientes: 3 | En curso: 0 | Terminadas: 0/3"
        )

    def test_a_mitad_del_plan_el_recuento_separa_las_acciones_por_su_estado(
        self,
    ) -> None:
        """Comprueba el recuento con una acción de cada clase.

        En t=1.5 el dron ya ha cogido la caja, se está moviendo y le falta
        entregarla.
        """
        self.mundo.avanzar_hasta(1.5)

        self.assertEqual(
            self.recuento(), "Pendientes: 1 | En curso: 1 | Terminadas: 1/3"
        )

    def test_al_terminar_el_plan_todas_las_acciones_estan_terminadas(self) -> None:
        """Comprueba el recuento de acciones de un plan que se ha ejecutado entero."""
        self.mundo.verificar()

        self.assertEqual(
            self.recuento(), "Pendientes: 0 | En curso: 0 | Terminadas: 3/3"
        )

    def test_si_falla_una_accion_el_recuento_da_la_fallida_y_las_interrumpidas(
        self,
    ) -> None:
        """Comprueba el recuento de acciones de un plan que falla.

        En el plan de ``crear_mundo_con_dos_brazos()``, una acción falla mientras
        otra está en curso, y la tercera no llega a empezar. Ya no hay ninguna en
        curso: la que lo estaba queda interrumpida.
        """
        mundo = crear_mundo_con_dos_brazos()

        mundo.verificar()

        self.assertEqual(
            self.recuento(mundo),
            "Pendientes: 1 | Interrumpidas: 1 | Fallida: 1 | Terminadas: 0/3",
        )


class TestTamanoDelPanelDeControl(EscenarioDePanelDeControl):
    """El panel se ve bien en la ventana más pequeña y a cualquier otro tamaño."""

    # Los tamaños de ventana en los que se mira el panel: la más pequeña, una
    # grande, una ancha y baja y una estrecha y alta.
    TAMANOS = (
        (_ANCHO_MINIMO, _ALTO_MINIMO),
        (1920, 1080),
        (1900, 700),
        (_ANCHO_MINIMO, 1600),
    )

    def test_en_la_ventana_mas_pequena_las_etiquetas_de_los_botones_se_ven_enteras(
        self,
    ) -> None:
        """Comprueba que ninguna etiqueta se corta con el ancho mínimo de la ventana.

        Los botones no tienen un ancho mínimo propio, porque la ventana nunca es
        más estrecha que el mínimo. Si ese mínimo bajara, una etiqueta que ya no
        cupiera en su botón se dibujaría acortada, y esta prueba avisaría.
        """
        self.control = PanelControl(_ANCHO_MINIMO, _ALTO_MINIMO)

        textos = [texto for texto, _ in self.dibujar_panel().textos]

        self.assertEqual(textos[:3], ["Reproducir", "Pausar", "Reiniciar"])

    def test_en_la_ventana_mas_pequena_los_controles_no_se_pisan(self) -> None:
        """Comprueba que ningún botón pisa al siguiente ni al deslizador.

        De izquierda a derecha están los tres botones y el deslizador. Cada botón
        termina antes de que empiece el siguiente, y el último, antes de que
        empiece el deslizador.
        """
        self.control = PanelControl(_ANCHO_MINIMO, _ALTO_MINIMO)

        dibujo = self.dibujar_panel()

        botones = [boton for _, boton in dibujo.rectangulos]
        for indice in range(len(botones) - 1):
            self.assertLessEqual(botones[indice].right, botones[indice + 1].left)
        # El deslizador empieza un radio del mando antes de su primera marca.
        _, radio = dibujo.mando()
        primera, _ = dibujo.marcas()[0]
        self.assertLessEqual(botones[-1].right, primera - radio)

    def test_a_cualquier_tamano_todo_se_dibuja_dentro_del_alto_del_panel(self) -> None:
        """Comprueba que el panel no dibuja nada fuera del sitio que dice que ocupa.

        El renderizador reserva para el panel el alto que este declara, desde el
        borde de abajo de la ventana, y coloca el mundo encima. Los botones, el
        deslizador con su etiqueta y las dos líneas de texto tienen que quedar en
        esa franja, sin salirse por los lados.
        """
        for ancho, alto in self.TAMANOS:
            with self.subTest(ancho=ancho, alto=alto):
                self.control = PanelControl(ancho, alto)
                alto_panel = self.control._alto_panel
                franja = pygame.Rect(0, alto - alto_panel, ancho, alto_panel)

                for figura in self.dibujar_panel().figuras():
                    self.assertTrue(franja.contains(figura), figura)

    def test_en_una_ventana_ancha_y_baja_el_panel_ocupa_la_misma_parte_del_alto(
        self,
    ) -> None:
        """Comprueba que el panel de control no crece en una ventana ancha y baja.

        El panel se escala igual que el mundo, con el menor de los cocientes del
        ancho y del alto. En una ventana ancha y baja ocupa la misma parte del alto
        que en la ventana por defecto, y no más, como pasaría si se escalara solo
        con el ancho.
        """
        por_defecto = PanelControl(_ANCHO_POR_DEFECTO, _ALTO_POR_DEFECTO)
        ancha_y_baja = PanelControl(1900, 700)

        self.assertAlmostEqual(
            ancha_y_baja._alto_panel / 700,
            por_defecto._alto_panel / _ALTO_POR_DEFECTO,
            delta=0.01,
        )

    def test_al_cambiar_de_tamano_el_panel_conserva_lo_que_se_habia_elegido(
        self,
    ) -> None:
        """Comprueba que un cambio de tamaño no pausa ni cambia la velocidad.

        La simulación se está reproduciendo a la velocidad más rápida cuando la
        ventana pasa de 1000 por 700 píxeles a 1600 por 900.
        """
        self.clic_en_boton("reproducir")
        ultima_marca = self.dibujar_panel().marcas()[-1]
        self.clic_en(ultima_marca)
        self.control._gestionar_evento(evento_raton(pygame.MOUSEBUTTONUP, ultima_marca))

        self.control._redimensionar(1600, 900)

        self.assertTrue(self.control._reproduciendo)
        self.assertEqual(self.control._velocidad, 16)
