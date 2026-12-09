"""Pruebas del ``Renderizador``: el mundo, las ayudas y el tamaño de la ventana.

Son las únicas pruebas que llegan al código de dibujo, así que un error que solo
aparece al dibujar un fotograma se encuentra aquí.
"""

from __future__ import annotations

import math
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
from regression.visualizacion.escenario_visual import (
    OTRO_TAMANO,
    TAMANO_VENTANA,
    EscenarioDeDibujo,
    evento_raton,
)
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    CogerTransportador,
    Dron,
    EntregarCaja,
    Localizacion,
    Mover,
    MoverTransportador,
    Mundo,
    Persona,
    PonerCajaEnTransportador,
    SacarCajaDeTransportador,
    Soltar,
    SoltarTransportador,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion
from simulador_pddl.visualizacion import renderizador
from simulador_pddl.visualizacion.colores import (
    _COLOR_CAJA,
    _COLOR_CAJA_ENTREGADA,
    _COLOR_DRON,
    _COLOR_PERSONA,
    _COLOR_PERSONA_NECESIDADES_CUBIERTAS,
    _COLOR_TRANSPORTADOR,
)
from simulador_pddl.visualizacion.panel_control import (
    PanelControl,
)
from simulador_pddl.visualizacion.panel_lateral import (
    PanelLateral,
)
from simulador_pddl.visualizacion.renderizador import _COLOR_LOCALIZACION, Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ANCHO_MINIMO,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

    from regression.visualizacion.escenario_visual import Dibujo
    from simulador_pddl import Accion
    from simulador_pddl.visualizacion.renderizador import _LineaAyuda


# Un nombre que no cabe en el círculo de una localización.
NOMBRE_LARGO = "deposito_central_de_la_ciudad_norte_y_alrededores"


class EscenarioDeObjeto(EscenarioDeDibujo):
    """Base de las pruebas de un tipo de objeto: mundos pequeños, hechos a medida.

    No tiene pruebas propias.
    """

    def mundo_con(self, **listas: Any) -> Mundo:
        """Crea un mundo con las listas dadas y las demás vacías.

        Los contenidos son siempre la comida y la medicina.
        """
        argumentos: dict[str, Any] = {
            "acciones": [],
            "localizaciones": [],
            "drones": [],
            "cajas": [],
            "personas": [],
            "contenidos": [COMIDA, MEDICINA],
            **listas,
        }
        return Mundo(**argumentos)

    def dibujar_instantes(self, mundo: Mundo, instantes: list[float]) -> list[Dibujo]:
        """Ejecuta el plan del mundo y devuelve lo que se dibuja en cada instante.

        Los instantes van de menor a mayor: el mundo avanza de uno al siguiente.
        """
        dibujos = []
        for instante in instantes:
            mundo.avanzar_hasta(instante)
            dibujos.append(self.dibujar_mundo(mundo))
        return dibujos


class TestDibujoDeLocalizaciones(EscenarioDeObjeto):
    """Cada localización se dibuja como un círculo con su nombre."""

    def test_sin_localizaciones_no_se_dibuja_ninguna(self) -> None:
        """Comprueba que un problema sin localizaciones no dibuja nada."""
        dibujo = self.dibujar_mundo(self.mundo_con())

        self.assertEqual(dibujo.circulos, [])
        self.assertEqual(dibujo.rectangulos, [])
        self.assertEqual(dibujo.textos, [])

    def test_se_dibuja_un_circulo_por_cada_localizacion(self) -> None:
        """Comprueba que todas las localizaciones del problema se dibujan.

        Cinco localizaciones dan cinco círculos del mismo radio, cada uno con su
        nombre, dentro de la zona del mundo y sin solaparse.
        """
        localizaciones = [Localizacion(f"localizacion{i}") for i in range(5)]

        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=localizaciones))

        circulos = dibujo.circulos_de(_COLOR_LOCALIZACION)
        radio = self.renderizador._radio_localizacion
        self.assertEqual(len(circulos), 5)
        self.assertEqual([radio_circulo for _, radio_circulo in circulos], [radio] * 5)
        self.assertEqual(dibujo.textos, [f"localizacion{i}" for i in range(5)])
        centros = [centro for centro, _ in circulos]
        for x, y in centros:
            self.assertTrue(radio <= x <= self.renderizador._ancho_mundo - radio)
            self.assertTrue(radio <= y <= self.renderizador._alto_mundo - radio)
        # Cada localización con cada una de las que van después de ella.
        for i in range(len(centros)):
            for j in range(i + 1, len(centros)):
                self.assertGreaterEqual(math.dist(centros[i], centros[j]), 2 * radio)

    def test_las_localizaciones_se_colocan_por_filas_en_una_cuadricula(self) -> None:
        """Comprueba que las localizaciones forman una cuadrícula, en su orden.

        Cinco localizaciones ocupan tres columnas y dos filas: las tres primeras
        van en la fila de arriba, de izquierda a derecha, y las otras dos en la de
        abajo, cada una debajo de la de su columna.
        """
        localizaciones = [Localizacion(f"localizacion{i}") for i in range(5)]

        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=localizaciones))

        (x1, y1), (x2, y2), (x3, y3), (x4, y4), (x5, y5) = (
            centro for centro, _ in dibujo.circulos_de(_COLOR_LOCALIZACION)
        )
        self.assertTrue(x1 < x2 < x3)
        self.assertTrue(y1 == y2 == y3)
        self.assertEqual((x4, x5), (x1, x2))
        self.assertTrue(y4 == y5 > y1)

    def test_con_muchas_localizaciones_el_circulo_no_baja_del_minimo(self) -> None:
        """Comprueba que el círculo de una localización tiene un radio mínimo.

        Con cuatrocientas localizaciones, a cada una le toca una celda más pequeña
        que el círculo mínimo. El círculo se queda en ese mínimo, para que no
        encoja hasta ser un punto donde no cabe el nombre ni se puede poner el
        ratón encima y ver su ayuda, aunque se solape con los de al lado.
        """
        localizaciones = [Localizacion(f"localizacion{i}") for i in range(400)]

        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=localizaciones))

        radios = {radio for _, radio in dibujo.circulos_de(_COLOR_LOCALIZACION)}
        self.assertEqual(radios, {Renderizador._RADIO_MINIMO_LOCALIZACION})

    def test_un_nombre_corto_se_dibuja_entero(self) -> None:
        """Comprueba que el nombre de una localización que cabe no se cambia."""
        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=[DEPOSITO]))

        self.assertEqual(dibujo.textos, ["deposito"])

    def test_un_nombre_largo_se_acorta_al_circulo(self) -> None:
        """Comprueba que un nombre más ancho que el círculo se acorta y cabe en él.

        El nombre acortado termina en ``"..."`` y empieza como el nombre entero. Deja
        un margen a cada lado, para no tocar el borde del círculo.
        """
        localizacion = Localizacion(NOMBRE_LARGO)

        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=[localizacion]))

        (nombre,) = dibujo.textos
        self.assertTrue(nombre.endswith("..."))
        self.assertTrue(NOMBRE_LARGO.startswith(nombre.removesuffix("...")))
        # El diámetro menos una décima del radio a cada lado.
        self.assertLessEqual(
            self.renderizador._fuente.size(nombre)[0],
            int(1.8 * self.renderizador._radio_localizacion),
        )


class TestDibujoDeDrones(EscenarioDeObjeto):
    """Cada dron se dibuja como un círculo con su nombre, donde está en ese instante.

    El dron va del depósito a ``localizacion1`` de t=2 a t=6.
    """

    def setUp(self) -> None:
        """Crea un dron con un movimiento y su mundo."""
        super().setUp()
        self.dron = Dron("dron1", DEPOSITO, [Brazo("brazo")])
        self.mundo_del_dron = self.mundo_con(
            acciones=[Mover(self.dron, DEPOSITO, LOCALIZACION1, 2, 4)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
        )

    def dron_dibujado_en(self, instante: float) -> tuple[float, float]:
        """Avanza hasta ``instante``, dibuja el mundo y devuelve el centro del dron.

        Comprueba de paso que se dibuja un solo dron, con su radio.
        """
        self.mundo_del_dron.avanzar_hasta(instante)
        dibujo = self.dibujar_mundo(self.mundo_del_dron)
        ((centro, radio),) = dibujo.circulos_de(_COLOR_DRON)
        self.assertEqual(radio, self.renderizador._radio_dron)
        return centro

    def punto_del_recorrido(self, parte: float) -> tuple[int, int]:
        """Devuelve el punto que está a esa parte del camino del dron.

        ``parte`` va de 0, el centro del depósito, a 1, el de ``localizacion1``.
        """
        x0, y0 = self.renderizador._posiciones_localizaciones[DEPOSITO]
        x1, y1 = self.renderizador._posiciones_localizaciones[LOCALIZACION1]
        return (int(x0 + (x1 - x0) * parte), int(y0 + (y1 - y0) * parte))

    def test_un_dron_parado_se_dibuja_en_su_localizacion(self) -> None:
        """Comprueba que el dron está en el centro de su localización, con su nombre."""
        dibujo = self.dibujar_mundo(self.mundo_del_dron)

        ((centro, _),) = dibujo.circulos_de(_COLOR_DRON)
        self.assertEqual(centro, self.punto_del_recorrido(0))
        self.assertIn("dron1", dibujo.textos)

    def test_al_empezar_a_moverse_sigue_en_el_origen(self) -> None:
        """Comprueba que el dron sigue en el origen cuando empieza ``Mover``."""
        centro = self.dron_dibujado_en(2)

        self.assertEqual(centro, self.punto_del_recorrido(0))

    def test_durante_el_movimiento_avanza_al_ritmo_de_la_accion(
        self,
    ) -> None:
        """Comprueba que el dron avanza por el camino al ritmo de la acción.

        A un cuarto, a la mitad y a tres cuartos de la duración de ``Mover`` está a
        esa misma parte del camino. Su localización sigue siendo el depósito, porque
        ``Mover`` lo cambia de sitio al terminar.
        """
        for instante, parte in ((3, 0.25), (4, 0.5), (5, 0.75)):
            with self.subTest(instante=instante):
                centro = self.dron_dibujado_en(instante)

                self.assertEqual(centro, self.punto_del_recorrido(parte))
                self.assertEqual(self.dron.localizacion, DEPOSITO)

    def test_al_terminar_el_movimiento_se_dibuja_en_el_destino(self) -> None:
        """Comprueba que el dron queda en el centro de su destino."""
        centro = self.dron_dibujado_en(6)

        self.assertEqual(centro, self.punto_del_recorrido(1))
        self.assertEqual(self.dron.localizacion, LOCALIZACION1)

    def test_con_mover_transportador_se_dibuja_igual(self) -> None:
        """Comprueba que ``MoverTransportador`` también mueve el dron por el camino.

        El transportador se dibuja con él, colgando debajo, y no en el depósito.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        transportador = Transportador("transportador1", DEPOSITO, 2)
        mundo = self.mundo_con(
            acciones=[
                MoverTransportador(
                    dron, brazo, transportador, DEPOSITO, LOCALIZACION1, 2, 4
                )
            ],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            transportadores=[transportador],
        )
        mundo.avanzar_hasta(4)

        dibujo = self.dibujar_mundo(mundo)

        ((centro, radio),) = dibujo.circulos_de(_COLOR_DRON)
        (rectangulo,) = dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)
        self.assertEqual(centro, self.punto_del_recorrido(0.5))
        self.assertEqual(rectangulo.centerx, centro[0])
        self.assertGreater(rectangulo.centery, centro[1] + radio)


class TestDibujoDeLoQueSujetaUnDron(EscenarioDeObjeto):
    """Lo que sujeta un dron se dibuja con él, en una fila debajo.

    Una caja sujeta es un cuadrado más pequeño que el de las cajas de una
    localización. Un transportador sujeto es más pequeño que uno suelto y lleva un
    contorno del color del dron.
    """

    def setUp(self) -> None:
        """Crea un dron con tres brazos, una caja, dos transportadores y una persona."""
        super().setUp()
        self.brazos = [Brazo(f"brazo{numero}") for numero in (1, 2, 3)]
        self.dron = Dron("dron1", DEPOSITO, self.brazos)
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.transportador1 = Transportador("transportador1", DEPOSITO, 2)
        self.transportador2 = Transportador("transportador2", DEPOSITO, 2)
        self.persona = Persona("persona1", DEPOSITO, COMIDA)

    def dibujar_en(self, instante: float, acciones: list[Accion]) -> Dibujo:
        """Ejecuta el plan hasta ``instante`` y devuelve lo que se dibuja entonces.

        Cada llamada crea un mundo con los objetos del escenario, así que una prueba
        solo puede llamarla una vez. Para mirar dos instantes del mismo plan se usa
        ``dibujar_plan()``.
        """
        return self.dibujar_plan(acciones, [instante])[0]

    def dibujar_plan(
        self, acciones: list[Accion], instantes: list[float]
    ) -> list[Dibujo]:
        """Ejecuta el plan y devuelve lo que se dibuja en cada uno de los instantes."""
        mundo = self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja],
            personas=[self.persona],
            transportadores=[self.transportador1, self.transportador2],
        )
        return self.dibujar_instantes(mundo, instantes)

    def cajas_sujetas(self, dibujo: Dibujo) -> list[pygame.Rect]:
        """Devuelve el cuadrado de cada caja que se dibuja con un dron."""
        lado = self.renderizador._lado_caja_sujeta
        return [
            cuadrado
            for cuadrado in dibujo.rectangulos_de(_COLOR_CAJA)
            if cuadrado.width == lado
        ]

    def transportadores_sujetos(self, dibujo: Dibujo) -> list[pygame.Rect]:
        """Devuelve el contorno de cada transportador que se dibuja con un dron."""
        return dibujo.contornos_de(_COLOR_DRON)

    def test_un_dron_sin_nada_no_dibuja_ninguna_carga(self) -> None:
        """Comprueba que con el dron no se dibuja nada si sus brazos están vacíos."""
        dibujo = self.dibujar_en(0, [])

        self.assertEqual(self.cajas_sujetas(dibujo), [])
        self.assertEqual(self.transportadores_sujetos(dibujo), [])

    def test_una_caja_va_con_el_dron_cuando_termina_de_cogerla(self) -> None:
        """Comprueba que la caja no se dibuja con el dron hasta que el brazo la sujeta.

        ``CogerCaja`` va de t=0 a t=2. A su mitad la caja ya es del dron, pero el
        brazo no la sujeta hasta el final: mientras tanto sigue en la localización.
        """
        coger = CogerCaja(self.dron, self.brazos[0], self.caja, 0, 2)

        a_mitad, al_final = self.dibujar_plan([coger], [1, 2])

        self.assertEqual(self.cajas_sujetas(a_mitad), [])
        self.assertEqual(len(a_mitad.rectangulos_de(_COLOR_CAJA)), 1)
        self.assertEqual(len(self.cajas_sujetas(al_final)), 1)
        self.assertEqual(len(al_final.rectangulos_de(_COLOR_CAJA)), 1)

    def test_un_transportador_va_con_el_dron_desde_que_empieza_a_cogerlo(self) -> None:
        """Comprueba que el transportador se dibuja con el dron ya a mitad de cogerlo.

        ``CogerTransportador`` va de t=1 a t=3 y lo reserva para el dron
        ``at start``: antes está suelto en la localización, y a mitad de la acción
        ya va con el dron, más pequeño. El otro transportador sigue suelto.
        """
        coger = CogerTransportador(self.dron, self.brazos[0], self.transportador1, 1, 2)

        antes, a_mitad = self.dibujar_plan([coger], [0, 2])

        self.assertEqual(self.transportadores_sujetos(antes), [])
        self.assertEqual(len(self.transportadores_sujetos(a_mitad)), 1)
        tamanos = [
            rectangulo.size
            for rectangulo in a_mitad.rectangulos_de(_COLOR_TRANSPORTADOR)
        ]
        self.assertCountEqual(
            tamanos,
            [
                self.renderizador._tamano_sujeto(self.transportador1),
                self.renderizador._tamano_transportador_suelto,
            ],
        )

    def test_una_caja_va_con_el_dron_hasta_que_termina_de_soltarla(self) -> None:
        """Comprueba que la caja va con el dron hasta que termina ``Soltar``.

        ``Soltar`` va de t=1 a t=3 y deja la caja ``at end``: a su mitad el dron
        todavía la lleva, y al final vuelve a estar en la localización.
        """
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazos[0], self.caja, 0, 1),
            Soltar(self.dron, self.brazos[0], self.caja, 1, 2),
        ]

        a_mitad, al_final = self.dibujar_plan(acciones, [2, 3])

        self.assertEqual(len(self.cajas_sujetas(a_mitad)), 1)
        self.assertEqual(self.cajas_sujetas(al_final), [])
        self.assertEqual(len(al_final.rectangulos_de(_COLOR_CAJA)), 1)

    def test_una_caja_va_con_el_dron_hasta_que_termina_de_entregarla(self) -> None:
        """Comprueba que la caja va con el dron hasta que termina ``EntregarCaja``.

        Al final la caja es de la persona y se dibuja en la localización, con el
        color de las cajas entregadas.
        """
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazos[0], self.caja, 0, 1),
            EntregarCaja(self.dron, self.brazos[0], self.caja, self.persona, 1, 2),
        ]

        a_mitad, al_final = self.dibujar_plan(acciones, [2, 3])

        self.assertEqual(len(self.cajas_sujetas(a_mitad)), 1)
        self.assertEqual(al_final.rectangulos_de(_COLOR_CAJA), [])
        self.assertEqual(len(al_final.rectangulos_de(_COLOR_CAJA_ENTREGADA)), 1)

    def test_un_transportador_va_con_el_dron_hasta_que_termina_de_soltarlo(
        self,
    ) -> None:
        """Comprueba que el transportador va con el dron hasta que termina de soltarlo.

        Al final ``SoltarTransportador`` lo deja suelto en la localización, sin el
        contorno del dron y junto al otro.
        """
        acciones: list[Accion] = [
            CogerTransportador(self.dron, self.brazos[0], self.transportador1, 0, 1),
            SoltarTransportador(self.dron, self.brazos[0], self.transportador1, 1, 2),
        ]

        a_mitad, al_final = self.dibujar_plan(acciones, [2, 3])

        self.assertEqual(len(self.transportadores_sujetos(a_mitad)), 1)
        self.assertEqual(self.transportadores_sujetos(al_final), [])
        self.assertIn("x2", al_final.textos)

    def test_lo_que_sujeta_va_en_fila_en_el_orden_de_los_brazos(self) -> None:
        """Comprueba que lo que sujeta un dron va en una fila debajo de él, sin pisarse.

        El dron coge un transportador con cada uno de sus dos primeros brazos y la
        caja con el tercero. De izquierda a derecha van en ese orden, y ninguno toca
        al siguiente, contando el contorno de los transportadores.
        """
        acciones: list[Accion] = [
            CogerTransportador(self.dron, self.brazos[0], self.transportador1, 0, 1),
            CogerTransportador(self.dron, self.brazos[1], self.transportador2, 0, 1),
            CogerCaja(self.dron, self.brazos[2], self.caja, 0, 1),
        ]

        dibujo = self.dibujar_en(1, acciones)

        ((centro, radio),) = dibujo.circulos_de(_COLOR_DRON)
        primero, segundo = self.transportadores_sujetos(dibujo)
        (caja,) = self.cajas_sujetas(dibujo)
        self.assertLess(primero.right, segundo.left)
        self.assertLess(segundo.right, caja.left)
        for rectangulo in (primero, segundo, caja):
            self.assertGreater(rectangulo.bottom, centro[1] + radio)
        self.assertEqual(dibujo.textos.count("0/2"), 2)

    def test_lo_que_sujeta_se_dibuja_encima_del_dron(self) -> None:
        """Comprueba que lo que sujeta un dron se dibuja después que él.

        El transportador y la caja se dibujan después del círculo del dron y del de
        la persona de su localización, así que nada de lo anterior los tapa.
        """
        acciones: list[Accion] = [
            CogerTransportador(self.dron, self.brazos[0], self.transportador1, 0, 1),
            CogerCaja(self.dron, self.brazos[1], self.caja, 0, 1),
        ]

        dibujo = self.dibujar_en(1, acciones)

        colores = dibujo.colores
        # El puesto, en el orden de dibujo, de lo último que tiene que quedar
        # debajo: el círculo del dron o el de la persona, el que vaya después.
        ultimo_de_debajo = max(
            colores.index(_COLOR_DRON), colores.index(_COLOR_PERSONA)
        )
        # El puesto del contorno del transportador sujeto. Es la última figura del
        # color del dron: la primera es el círculo del dron. No se mira el
        # rectángulo del transportador porque el otro, que está suelto, tiene el
        # mismo color y se dibuja antes que las personas.
        contorno = max(
            puesto for puesto, color in enumerate(colores) if color == _COLOR_DRON
        )
        self.assertGreater(contorno, ultimo_de_debajo)
        # La caja sujeta es la única figura del color de las cajas.
        self.assertGreater(colores.index(_COLOR_CAJA), ultimo_de_debajo)


class TestDibujoDeCajas(EscenarioDeObjeto):
    """Las cajas de una localización se dibujan como un cuadrado con su número.

    El cuadrado solo cuenta las cajas que están en la localización y faltan por
    entregar. Las que sujeta un dron y las que están dentro de un transportador se
    dibujan con lo que las lleva.
    """

    def setUp(self) -> None:
        """Crea un dron con un brazo, tres cajas, un transportador y una persona.

        Todo está en el depósito. Las cajas son de comida, de medicina y de comida,
        y la persona necesita las dos cosas.
        """
        super().setUp()
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.cajas = [
            Caja("caja1", DEPOSITO, COMIDA),
            Caja("caja2", DEPOSITO, MEDICINA),
            Caja("caja3", DEPOSITO, COMIDA),
        ]
        self.transportador = Transportador("transportador1", DEPOSITO, 2)
        self.persona = Persona("persona1", DEPOSITO, [COMIDA, MEDICINA])

    def crear_mundo(self, acciones: list[Accion], cajas: list[Caja]) -> Mundo:
        """Crea un mundo con el dron, el transportador, la persona y las cajas dadas."""
        return self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
            cajas=cajas,
            personas=[self.persona],
            transportadores=[self.transportador],
        )

    def test_una_localizacion_sin_cajas_no_tiene_cuadrado(self) -> None:
        """Comprueba que no se dibuja ningún cuadrado si el problema no tiene cajas."""
        dibujo = self.dibujar_mundo(self.crear_mundo([], []))

        self.assertEqual(dibujo.rectangulos_de(_COLOR_CAJA), [])
        self.assertEqual(dibujo.rectangulos_de(_COLOR_CAJA_ENTREGADA), [])

    def test_cada_localizacion_tiene_un_cuadrado_con_su_numero_de_cajas(self) -> None:
        """Comprueba que las cajas de cada localización son un cuadrado con su número.

        Con tres cajas en el depósito y dos en la otra localización se dibujan dos
        cuadrados, el del depósito con un 3 y el otro con un 2. Cada uno está
        centrado debajo de su localización y pisa el borde inferior de su círculo.
        """
        cajas = [
            *self.cajas,
            Caja("caja4", LOCALIZACION1, COMIDA),
            Caja("caja5", LOCALIZACION1, COMIDA),
        ]

        dibujo = self.dibujar_mundo(self.crear_mundo([], cajas))

        del_deposito, de_la_otra = dibujo.rectangulos_de(_COLOR_CAJA)
        radio = self.renderizador._radio_localizacion
        for cuadrado, localizacion, cajas_aqui in (
            (del_deposito, DEPOSITO, 3),
            (de_la_otra, LOCALIZACION1, 2),
        ):
            x, y = self.renderizador._posiciones_localizaciones[localizacion]
            self.assertEqual(cuadrado.width, cuadrado.height)
            self.assertEqual(cuadrado.centerx, x)
            self.assertLess(cuadrado.top, y + radio)
            self.assertGreater(cuadrado.bottom, y + radio)
            self.assertEqual(dibujo.cuenta_en(cuadrado.center), cajas_aqui)

    def test_el_cuadrado_cuenta_una_caja_hasta_que_termina_de_cogerse(self) -> None:
        """Comprueba que el cuadrado deja de contar una caja cuando un brazo la sujeta.

        ``CogerCaja`` va de t=0 a t=2. A su mitad la caja sigue en la localización,
        que tiene tres. Al final el brazo la sujeta y quedan dos.
        """
        coger = CogerCaja(self.dron, self.brazo, self.cajas[0], 0, 2)
        mundo = self.crear_mundo([coger], self.cajas)

        a_mitad, al_final = self.dibujar_instantes(mundo, [1, 2])

        self.assertEqual(a_mitad.cuentas_de(_COLOR_CAJA), [3])
        self.assertEqual(al_final.cuentas_de(_COLOR_CAJA), [2])

    def test_el_cuadrado_no_cuenta_una_caja_que_esta_en_un_transportador(self) -> None:
        """Comprueba que el cuadrado no cuenta una caja que está en un transportador.

        El dron coge una caja de t=0 a t=1 y la mete en el transportador de t=1 a
        t=2. Al final el transportador marca ``"1/2"`` y a la localización le quedan
        dos cajas.
        """
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, self.cajas[0], 0, 1),
            PonerCajaEnTransportador(
                self.dron, self.brazo, self.cajas[0], self.transportador, 1, 1
            ),
        ]

        dibujo = self.dibujar_instantes(self.crear_mundo(acciones, self.cajas), [2])[0]

        self.assertIn("1/2", dibujo.textos)
        self.assertEqual(dibujo.cuentas_de(_COLOR_CAJA), [2])

    def test_si_todas_estan_entregadas_el_cuadrado_cambia_de_color(self) -> None:
        """Comprueba que el cuadrado de unas cajas ya entregadas no lleva número.

        El dron entrega a la persona las dos cajas del problema: la primera de t=1
        a t=2 y la segunda de t=3 a t=4. Antes, el cuadrado tiene el color normal y
        un 2. Al final tiene el color de las cajas entregadas y ningún número.
        """
        primera, segunda = self.cajas[:2]
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, primera, 0, 1),
            EntregarCaja(self.dron, self.brazo, primera, self.persona, 1, 1),
            CogerCaja(self.dron, self.brazo, segunda, 2, 1),
            EntregarCaja(self.dron, self.brazo, segunda, self.persona, 3, 1),
        ]
        mundo = self.crear_mundo(acciones, [primera, segunda])

        antes, al_final = self.dibujar_instantes(mundo, [0, 4])

        self.assertEqual(len(antes.rectangulos_de(_COLOR_CAJA)), 1)
        self.assertEqual(antes.cuentas_de(_COLOR_CAJA), [2])
        self.assertEqual(len(al_final.rectangulos_de(_COLOR_CAJA_ENTREGADA)), 1)
        self.assertEqual(al_final.cuentas_de(_COLOR_CAJA_ENTREGADA), [])

    def test_con_cajas_entregadas_y_por_entregar_cuenta_las_que_faltan(self) -> None:
        """Comprueba que el cuadrado solo cuenta las cajas que faltan por entregar.

        De las tres cajas, el dron entrega una de t=1 a t=2. Al final el cuadrado
        sigue con el color normal y marca las dos que faltan.
        """
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, self.cajas[0], 0, 1),
            EntregarCaja(self.dron, self.brazo, self.cajas[0], self.persona, 1, 1),
        ]
        mundo = self.crear_mundo(acciones, self.cajas)

        dibujo = self.dibujar_instantes(mundo, [2])[0]

        self.assertEqual(len(dibujo.rectangulos_de(_COLOR_CAJA)), 1)
        self.assertEqual(dibujo.cuentas_de(_COLOR_CAJA), [2])


class TestDibujoDeTransportadores(EscenarioDeObjeto):
    """Los transportadores sueltos de una localización se dibujan en un mismo sitio.

    Uno solo es un rectángulo con las cajas que lleva y su capacidad, p. ej.
    ``"1/2"``. Varios son una pila de rectángulos con su número, p. ej. ``"x3"``.
    Lo que cambia cuando un dron sujeta uno está en
    ``TestDibujoDeLoQueSujetaUnDron``.
    """

    def setUp(self) -> None:
        """Crea un dron con un brazo y una caja, en el depósito."""
        super().setUp()
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)

    def crear_mundo(
        self, acciones: list[Accion], transportadores: list[Transportador]
    ) -> Mundo:
        """Crea un mundo con el dron, la caja y los transportadores dados."""
        return self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
            cajas=[self.caja],
            transportadores=transportadores,
        )

    def crear_transportadores(self, numero: int) -> list[Transportador]:
        """Crea ``numero`` transportadores de capacidad 2 en el depósito."""
        return [
            Transportador(f"transportador{indice}", DEPOSITO, 2)
            for indice in range(1, numero + 1)
        ]

    def test_sin_transportadores_no_se_dibuja_ninguno(self) -> None:
        """Comprueba que un problema sin transportadores no dibuja ninguno."""
        dibujo = self.dibujar_mundo(self.crear_mundo([], []))

        self.assertEqual(dibujo.rectangulos_de(_COLOR_TRANSPORTADOR), [])

    def test_uno_suelto_es_un_rectangulo_con_su_ocupacion(self) -> None:
        """Comprueba que un transportador suelto se dibuja con su ocupación.

        Es un rectángulo del tamaño de los sueltos, con ``"0/2"`` porque está vacío
        y caben dos cajas. Va dentro del círculo de su localización, abajo a la
        izquierda del centro.
        """
        dibujo = self.dibujar_mundo(self.crear_mundo([], self.crear_transportadores(1)))

        (rectangulo,) = dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)
        x, y = self.renderizador._posiciones_localizaciones[DEPOSITO]
        self.assertEqual(
            rectangulo.size, self.renderizador._tamano_transportador_suelto
        )
        self.assertLess(rectangulo.centerx, x)
        self.assertGreater(rectangulo.centery, y)
        self.assertLess(
            math.dist(rectangulo.center, (x, y)), self.renderizador._radio_localizacion
        )
        self.assertIn("0/2", dibujo.textos)

    def test_una_caja_cuenta_en_el_cuando_termina_de_meterse(self) -> None:
        """Comprueba que la ocupación sube cuando termina ``PonerCajaEnTransportador``.

        La acción va de t=1 a t=3 y mete la caja ``at end``: a su mitad el
        transportador marca ``"0/2"``, y al final, ``"1/2"``.
        """
        (transportador,) = self.crear_transportadores(1)
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
            PonerCajaEnTransportador(
                self.dron, self.brazo, self.caja, transportador, 1, 2
            ),
        ]
        mundo = self.crear_mundo(acciones, [transportador])

        a_mitad, al_final = self.dibujar_instantes(mundo, [2, 3])

        self.assertIn("0/2", a_mitad.textos)
        self.assertIn("1/2", al_final.textos)

    def test_una_caja_que_se_esta_sacando_sigue_contando_en_el(self) -> None:
        """Comprueba que una caja cuenta en el transportador hasta que termina de salir.

        ``SacarCajaDeTransportador`` va de t=2 a t=4. Saca la caja ``at start``,
        pero el brazo no la sujeta hasta ``at end``. A su mitad la caja tiene que
        seguir en el transportador, que marca ``"1/2"``: no se dibuja en la
        localización, donde nunca está, ni con el dron. Al final el transportador
        marca ``"0/2"`` y la caja va con el dron.
        """
        (transportador,) = self.crear_transportadores(1)
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
            PonerCajaEnTransportador(
                self.dron, self.brazo, self.caja, transportador, 1, 1
            ),
            SacarCajaDeTransportador(
                self.dron, self.brazo, self.caja, transportador, 2, 2
            ),
        ]
        mundo = self.crear_mundo(acciones, [transportador])

        a_mitad, al_final = self.dibujar_instantes(mundo, [3, 4])

        self.assertIn("1/2", a_mitad.textos)
        self.assertEqual(a_mitad.rectangulos_de(_COLOR_CAJA), [])
        self.assertIn("0/2", al_final.textos)
        self.assertEqual(
            [cuadrado.width for cuadrado in al_final.rectangulos_de(_COLOR_CAJA)],
            [self.renderizador._lado_caja_sujeta],
        )

    def test_varios_sueltos_en_una_localizacion_son_una_pila(self) -> None:
        """Comprueba que varios transportadores de una localización forman una pila.

        Dos se dibujan con dos rectángulos, y tres, con tres. Con cinco la pila
        sigue teniendo tres. El de delante se dibuja el último y lleva cuántos son,
        p. ej. ``"x5"``. Cada uno de los de detrás asoma arriba a la derecha del
        siguiente. Ninguno lleva su ocupación.
        """
        for numero, rectangulos_esperados in ((2, 2), (3, 3), (5, 3)):
            with self.subTest(transportadores=numero):
                dibujo = self.dibujar_mundo(
                    self.crear_mundo([], self.crear_transportadores(numero))
                )

                pila = dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)
                self.assertEqual(len(pila), rectangulos_esperados)
                for indice in range(1, len(pila)):
                    detras, delante = pila[indice - 1], pila[indice]
                    self.assertEqual(detras.size, delante.size)
                    self.assertGreater(detras.left, delante.left)
                    self.assertLess(detras.top, delante.top)
                self.assertIn(f"x{numero}", dibujo.textos)
                self.assertNotIn("0/2", dibujo.textos)

    def test_los_de_localizaciones_distintas_no_forman_una_pila(self) -> None:
        """Comprueba que solo se apilan los transportadores de una misma localización.

        Uno en el depósito y otro en la otra localización se dibujan cada uno con
        su ocupación.
        """
        transportadores = [
            Transportador("transportador1", DEPOSITO, 2),
            Transportador("transportador2", LOCALIZACION1, 3),
        ]

        dibujo = self.dibujar_mundo(self.crear_mundo([], transportadores))

        self.assertEqual(len(dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)), 2)
        self.assertIn("0/2", dibujo.textos)
        self.assertIn("0/3", dibujo.textos)

    def test_el_que_sujeta_un_dron_no_cuenta_en_la_pila(self) -> None:
        """Comprueba que la pila solo cuenta los transportadores sueltos.

        De tres transportadores, el dron coge uno de t=1 a t=2. Antes la pila marca
        ``"x3"``, y al final, ``"x2"``.
        """
        transportadores = self.crear_transportadores(3)
        coger = CogerTransportador(self.dron, self.brazo, transportadores[0], 1, 1)
        mundo = self.crear_mundo([coger], transportadores)

        antes, al_final = self.dibujar_instantes(mundo, [0, 2])

        self.assertIn("x3", antes.textos)
        self.assertIn("x2", al_final.textos)

    def test_al_soltarlo_en_otra_localizacion_se_dibuja_alli(self) -> None:
        """Comprueba que un transportador llevado a otra localización se dibuja en ella.

        ``MoverTransportador`` va de t=0 a t=2 y lo suelta en el destino ``at end``.
        Al final vuelve a tener el tamaño de los sueltos, no lleva el contorno del
        dron y está dentro del círculo de la localización de destino.
        """
        (transportador,) = self.crear_transportadores(1)
        mover = MoverTransportador(
            self.dron, self.brazo, transportador, DEPOSITO, LOCALIZACION1, 0, 2
        )
        mundo = self.crear_mundo([mover], [transportador])

        dibujo = self.dibujar_instantes(mundo, [2])[0]

        (rectangulo,) = dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)
        destino = self.renderizador._posiciones_localizaciones[LOCALIZACION1]
        self.assertEqual(
            rectangulo.size, self.renderizador._tamano_transportador_suelto
        )
        self.assertEqual(dibujo.contornos_de(_COLOR_DRON), [])
        self.assertLess(
            math.dist(rectangulo.center, destino),
            self.renderizador._radio_localizacion,
        )


class TestDibujoDePersonas(EscenarioDeObjeto):
    """Las personas de una localización se dibujan como un círculo con su número.

    El círculo es más oscuro cuando a ninguna de ellas le falta nada por recibir.
    """

    def setUp(self) -> None:
        """Crea un dron con un brazo y una caja de comida, en el depósito."""
        super().setUp()
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)

    def dibujar_entrega(self, receptora: Persona, personas: list[Persona]) -> Dibujo:
        """Entrega la caja a ``receptora`` y devuelve lo que se dibuja al terminar.

        El dron coge la caja de t=0 a t=1 y la entrega de t=1 a t=2. Las
        ``personas`` son todas las del problema, y están en el depósito.
        """
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
            EntregarCaja(self.dron, self.brazo, self.caja, receptora, 1, 1),
        ]
        mundo = self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja],
            personas=personas,
        )
        return self.dibujar_instantes(mundo, [2])[0]

    def test_sin_personas_no_se_dibuja_ningun_circulo(self) -> None:
        """Comprueba que un problema sin personas no dibuja ningún círculo de ellas."""
        dibujo = self.dibujar_mundo(self.mundo_con(localizaciones=[DEPOSITO]))

        self.assertEqual(dibujo.circulos_de(_COLOR_PERSONA), [])
        self.assertEqual(dibujo.circulos_de(_COLOR_PERSONA_NECESIDADES_CUBIERTAS), [])

    def test_cada_localizacion_tiene_un_circulo_con_su_numero_de_personas(self) -> None:
        """Comprueba que las personas de cada localización son un círculo con su número.

        Con tres personas en el depósito y una en la otra localización se dibujan
        dos círculos, el del depósito con un 3 y el otro con un 1. Cada uno está
        centrado encima de su localización y pisa el borde superior de su círculo.
        """
        personas = [
            Persona("persona1", DEPOSITO, COMIDA),
            Persona("persona2", DEPOSITO, COMIDA),
            Persona("persona3", DEPOSITO, MEDICINA),
            Persona("persona4", LOCALIZACION1, COMIDA),
        ]

        dibujo = self.dibujar_mundo(
            self.mundo_con(localizaciones=[DEPOSITO, LOCALIZACION1], personas=personas)
        )

        del_deposito, de_la_otra = dibujo.circulos_de(_COLOR_PERSONA)
        radio = self.renderizador._radio_localizacion
        for (centro, radio_personas), localizacion, personas_aqui in (
            (del_deposito, DEPOSITO, 3),
            (de_la_otra, LOCALIZACION1, 1),
        ):
            x, y = self.renderizador._posiciones_localizaciones[localizacion]
            self.assertEqual(centro[0], x)
            self.assertLess(centro[1], y - radio)
            self.assertGreater(centro[1] + radio_personas, y - radio)
            self.assertEqual(dibujo.cuenta_en(centro), personas_aqui)

    def test_una_persona_sin_necesidades_se_dibuja_mas_oscura(self) -> None:
        """Comprueba que una persona que no necesita nada lleva el color oscuro."""
        persona = Persona("persona1", DEPOSITO, [])

        dibujo = self.dibujar_mundo(
            self.mundo_con(localizaciones=[DEPOSITO], personas=[persona])
        )

        self.assertEqual(
            len(dibujo.circulos_de(_COLOR_PERSONA_NECESIDADES_CUBIERTAS)), 1
        )

    def test_al_recibir_lo_que_necesita_el_circulo_se_oscurece(self) -> None:
        """Comprueba que el círculo cambia de color cuando termina ``EntregarCaja``.

        La persona necesita comida. ``EntregarCaja`` va de t=1 a t=3 y le da la
        caja ``at end``: a su mitad el círculo tiene el color normal, y al final,
        el oscuro.
        """
        persona = Persona("persona1", DEPOSITO, COMIDA)
        acciones: list[Accion] = [
            CogerCaja(self.dron, self.brazo, self.caja, 0, 1),
            EntregarCaja(self.dron, self.brazo, self.caja, persona, 1, 2),
        ]
        mundo = self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja],
            personas=[persona],
        )

        a_mitad, al_final = self.dibujar_instantes(mundo, [2, 3])

        self.assertEqual(len(a_mitad.circulos_de(_COLOR_PERSONA)), 1)
        self.assertEqual(
            len(al_final.circulos_de(_COLOR_PERSONA_NECESIDADES_CUBIERTAS)), 1
        )

    def test_si_a_otra_persona_le_falta_algo_el_circulo_no_se_oscurece(self) -> None:
        """Comprueba que el color es el normal mientras a alguna persona le falte algo.

        De dos personas que necesitan comida, solo una recibe su caja. El círculo
        de las dos sigue con el color normal.
        """
        personas = [
            Persona("persona1", DEPOSITO, COMIDA),
            Persona("persona2", DEPOSITO, COMIDA),
        ]

        dibujo = self.dibujar_entrega(personas[0], personas)

        self.assertEqual(len(dibujo.circulos_de(_COLOR_PERSONA)), 1)

    def test_si_a_la_persona_le_falta_otra_cosa_el_circulo_no_se_oscurece(self) -> None:
        """Comprueba que no basta con recibir una de las cosas que se necesitan.

        La persona necesita comida y medicina y solo recibe la comida: su círculo
        sigue con el color normal.
        """
        persona = Persona("persona1", DEPOSITO, [COMIDA, MEDICINA])

        dibujo = self.dibujar_entrega(persona, [persona])

        self.assertEqual(len(dibujo.circulos_de(_COLOR_PERSONA)), 1)


class TestDibujoDelError(EscenarioDeObjeto):
    """Si una acción falla, su error se dibuja en un recuadro arriba, en el centro."""

    def dibujar_plan(self, *, falla: bool, nombre_dron: str = "dron1") -> Dibujo:
        """Ejecuta un plan de un solo ``Mover`` y devuelve lo que se dibuja al final.

        El dron está en el depósito. Si el plan ``falla``, el movimiento sale de la
        otra localización, donde el dron no está, y el error lleva el nombre del
        dron: un nombre largo da un mensaje largo.
        """
        dron = Dron(nombre_dron, DEPOSITO, [Brazo("brazo")])
        origen, destino = DEPOSITO, LOCALIZACION1
        if falla:
            origen, destino = destino, origen
        mundo = self.mundo_con(
            acciones=[Mover(dron, origen, destino, 0, 1)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
        )
        return self.dibujar_instantes(mundo, [1])[0]

    def recuadro(self, dibujo: Dibujo) -> pygame.Rect:
        """Devuelve el fondo del recuadro del error, que tiene que ser uno solo."""
        (fondo,) = dibujo.rectangulos_de(renderizador._COLOR_FONDO_ERROR)
        return fondo

    def test_sin_error_no_se_dibuja_el_recuadro(self) -> None:
        """Comprueba que un plan que no falla no dibuja ningún recuadro ni mensaje."""
        dibujo = self.dibujar_plan(falla=False)

        self.assertEqual(dibujo.rectangulos_de(renderizador._COLOR_FONDO_ERROR), [])
        self.assertEqual(
            [texto for texto in dibujo.textos if texto.startswith("Error")], []
        )

    def test_el_error_se_dibuja_entero_arriba_en_el_centro(self) -> None:
        """Comprueba que el error de la acción que falla se dibuja en su recuadro.

        El mensaje es ``"Error: "`` y el error de la acción, entero. El recuadro
        tiene un fondo y un borde del color del error, está centrado en el ancho del
        mundo y empieza arriba, dentro de la ventana.
        """
        dibujo = self.dibujar_plan(falla=True)

        self.assertIn(
            "Error: el dron dron1 no está en la localización localizacion1, "
            "está en la localización deposito",
            dibujo.textos,
        )
        fondo = self.recuadro(dibujo)
        # El borde es un solo rectángulo, el mismo que el del fondo.
        self.assertEqual(dibujo.contornos_de(renderizador._COLOR_ERROR), [fondo])
        self.assertEqual(fondo.centerx, self.renderizador._ancho_mundo // 2)
        self.assertGreaterEqual(fondo.top, 0)
        # Arriba: termina en el cuarto superior del mundo. El umbral es holgado a
        # propósito: solo distingue arriba de en medio o abajo.
        self.assertLess(fondo.bottom, self.renderizador._alto_mundo // 4)

    def test_el_error_se_dibuja_encima_del_mundo(self) -> None:
        """Comprueba que el recuadro del error es lo último que se dibuja.

        Así nada del mundo lo tapa: ni las localizaciones ni los drones.
        """
        dibujo = self.dibujar_plan(falla=True)

        self.assertEqual(
            dibujo.colores[-2:],
            [renderizador._COLOR_FONDO_ERROR, renderizador._COLOR_ERROR],
        )

    def test_un_error_largo_se_acorta_y_cabe_en_el_mundo(self) -> None:
        """Comprueba que un error más ancho que el mundo se acorta.

        Con un dron de nombre muy largo el mensaje no cabe en la ventana: se
        dibuja su principio, acabado en ``"..."``, y el recuadro queda dentro del
        ancho del mundo.
        """
        dibujo = self.dibujar_plan(falla=True, nombre_dron="dron_" + "x" * 200)

        (mensaje,) = [texto for texto in dibujo.textos if texto.startswith("Error")]
        fondo = self.recuadro(dibujo)
        self.assertTrue(mensaje.startswith("Error: el dron dron_xxx"))
        self.assertTrue(mensaje.endswith("..."))
        self.assertGreater(fondo.left, 0)
        self.assertLess(fondo.right, self.renderizador._ancho_mundo)

    def test_un_error_largo_no_llega_al_boton_del_panel_lateral(self) -> None:
        """Comprueba que el error deja libre la esquina del botón del panel lateral.

        Con el panel lateral cerrado, su botón ocupa la esquina superior derecha
        del mundo. Un error largo se acorta más, y su recuadro termina antes de esa
        esquina.
        """
        ancho_esquina = 150
        self.renderizador._reservar_panel_lateral(0, ancho_esquina)

        dibujo = self.dibujar_plan(falla=True, nombre_dron="dron_" + "x" * 200)

        fondo = self.recuadro(dibujo)
        self.assertLess(fondo.right, self.renderizador._ancho_mundo - ancho_esquina)


class TestDibujoDelMundoEnConjunto(EscenarioDeDibujo):
    """El mundo completo se dibuja bien en todos los instantes de su plan.

    El plan del escenario dura de t=0 a t=10 y pasa por todo lo que se dibuja: cajas
    en una localización, en un brazo, en un transportador y entregadas, un
    transportador suelto y llevado, y un dron que se mueve. Se mira un fotograma
    cada cuarto de unidad de tiempo.
    """

    def setUp(self) -> None:
        """Reserva en el renderizador el alto del panel de control, como la ventana."""
        super().setUp()
        self.renderizador._reservar_panel_control(self.control._alto_panel)

    def fotogramas(self) -> Iterator[tuple[float, Dibujo]]:
        """Ejecuta el plan y da cada instante con lo que se dibuja en él.

        Va de t=0 a t=10, de cuarto en cuarto de unidad de tiempo. El mundo solo
        avanza cuando se pide el fotograma siguiente, así que quien los recorre
        puede mirar también el estado de los objetos en ese instante.
        """
        for cuartos in range(41):
            instante = cuartos / 4
            self.mundo.avanzar_hasta(instante)
            yield instante, self.dibujar_mundo()

    def comprobar_que_todo_cabe_en(self, zona: pygame.Rect) -> None:
        """Comprueba que todo lo dibujado en cada fotograma cabe en ``zona``.

        Se miran todos los círculos y rectángulos de todos los fotogramas del plan.
        """
        for instante, dibujo in self.fotogramas():
            with self.subTest(instante=instante):
                for figura in dibujo.figuras():
                    self.assertTrue(zona.contains(figura), figura)

    def test_el_plan_entero_se_dibuja_y_termina_valido(self) -> None:
        """Comprueba que se dibujan todos los fotogramas del plan sin que nada falle.

        Cada fotograma lleva el mundo, el panel de control y la ayuda, como en la
        ventana. Al terminar, el veredicto es ``"VÁLIDO"``.
        """
        for cuartos in range(41):
            self.mundo.avanzar_hasta(cuartos / 4)
            self.dibujar_fotograma()

        self.assertEqual(self.mundo.verificar().veredicto, InformeVerificacion.VALIDO)

    def test_las_capas_se_dibujan_de_abajo_arriba(self) -> None:
        """Comprueba el orden en que se dibuja cada tipo de objeto.

        En t=0 hay de todo. Primero van las localizaciones y, encima, las cajas,
        el transportador suelto, las personas y el dron, en ese orden.
        """
        colores = self.dibujar_mundo().colores

        capas = [
            colores.index(color)
            for color in (
                _COLOR_LOCALIZACION,
                _COLOR_CAJA,
                _COLOR_TRANSPORTADOR,
                _COLOR_PERSONA,
                _COLOR_DRON,
            )
        ]
        self.assertEqual(capas, sorted(capas))

    def test_en_cada_fotograma_estan_las_localizaciones_las_personas_y_el_dron(
        self,
    ) -> None:
        """Comprueba que lo que no desaparece nunca, está en todos los fotogramas.

        Son las tres localizaciones, el círculo de las personas de cada una de las
        dos localizaciones que las tienen y el dron, con sus nombres.
        """
        for instante, dibujo in self.fotogramas():
            with self.subTest(instante=instante):
                personas = dibujo.circulos_de(_COLOR_PERSONA) + dibujo.circulos_de(
                    _COLOR_PERSONA_NECESIDADES_CUBIERTAS
                )
                self.assertEqual(len(dibujo.circulos_de(_COLOR_LOCALIZACION)), 3)
                self.assertEqual(len(personas), 2)
                self.assertEqual(len(dibujo.circulos_de(_COLOR_DRON)), 1)
                for nombre in ("deposito", "localizacion1", "localizacion2", "dron1"):
                    self.assertIn(nombre, dibujo.textos)

    def test_en_cada_fotograma_cada_caja_por_entregar_se_dibuja_una_vez(self) -> None:
        """Comprueba que ninguna caja se pierde ni se dibuja dos veces.

        En cada fotograma se suman las cajas que cuentan los cuadrados de las
        localizaciones, las que sujeta el dron y las que marca el transportador.
        Tienen que ser las dos del problema menos las que ya tienen las personas.
        """
        lado_sujeta = self.renderizador._lado_caja_sujeta
        for instante, dibujo in self.fotogramas():
            with self.subTest(instante=instante):
                en_localizaciones = sum(dibujo.cuentas_de(_COLOR_CAJA))
                sujetas = [
                    cuadrado
                    for cuadrado in dibujo.rectangulos_de(_COLOR_CAJA)
                    if cuadrado.width == lado_sujeta
                ]
                # La etiqueta del transportador es "0/2", "1/2" o "2/2".
                en_el_transportador = sum(
                    int(texto[0]) for texto in dibujo.textos if texto.endswith("/2")
                )
                entregadas = sum(
                    len(persona.cajas_poseidas) for persona in self.mundo.personas
                )
                self.assertEqual(
                    en_localizaciones + len(sujetas) + en_el_transportador,
                    2 - entregadas,
                )

    def test_en_cada_fotograma_todo_queda_encima_del_panel_de_control(self) -> None:
        """Comprueba que nada se dibuja debajo del panel de control.

        El panel lateral está cerrado: el mundo tiene todo el ancho de la ventana
        y, de alto, lo que deja libre el panel de control.
        """
        ancho, alto = TAMANO_VENTANA

        self.comprobar_que_todo_cabe_en(
            pygame.Rect(0, 0, ancho, alto - self.control._alto_panel)
        )

    def test_en_cada_fotograma_todo_queda_a_la_izquierda_del_panel_lateral(
        self,
    ) -> None:
        """Comprueba que nada se dibuja debajo del panel lateral cuando está abierto.

        Con el panel lateral abierto, al mundo le queda el ancho que este deja
        libre a su izquierda, y las localizaciones se recolocan en él.
        """
        ancho, alto = TAMANO_VENTANA
        alto_panel = self.control._alto_panel
        lateral = PanelLateral(ancho, alto, alto_panel)
        # Se abre como en la ventana: con un clic en su botón.
        lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)
        )
        self.renderizador._reservar_panel_lateral(
            lateral._ancho_ocupado, lateral._ancho_esquina
        )

        self.comprobar_que_todo_cabe_en(
            pygame.Rect(0, 0, lateral._rectangulo.left, alto - alto_panel)
        )

    def test_al_terminar_el_plan_se_dibuja_el_estado_final(self) -> None:
        """Comprueba el último fotograma del plan, en t=10.

        El dron está en localizacion2, sin nada. Las dos personas tienen su caja:
        sus círculos son oscuros y los dos cuadrados de cajas tienen el color de las
        entregadas. El transportador está suelto y vacío en localizacion1.
        """
        self.mundo.avanzar_hasta(10)

        dibujo = self.dibujar_mundo()

        ((centro_dron, _),) = dibujo.circulos_de(_COLOR_DRON)
        posiciones = self.renderizador._posiciones_localizaciones
        radio = self.renderizador._radio_localizacion
        (transportador,) = dibujo.rectangulos_de(_COLOR_TRANSPORTADOR)
        self.assertEqual(centro_dron, posiciones[LOCALIZACION2])
        self.assertEqual(dibujo.rectangulos_de(_COLOR_CAJA), [])
        self.assertEqual(len(dibujo.rectangulos_de(_COLOR_CAJA_ENTREGADA)), 2)
        self.assertEqual(
            len(dibujo.circulos_de(_COLOR_PERSONA_NECESIDADES_CUBIERTAS)), 2
        )
        self.assertLess(
            math.dist(transportador.center, posiciones[LOCALIZACION1]), radio
        )
        self.assertEqual(dibujo.contornos_de(_COLOR_DRON), [])
        self.assertIn("0/2", dibujo.textos)


class TestContenidoDeLasAyudas(EscenarioDeObjeto):
    """La ayuda emergente dice qué hay en la figura que está bajo el ratón.

    El cuadrado de las cajas, el círculo de las personas y la pila de
    transportadores solo llevan un número: los nombres están en su ayuda.
    """

    def setUp(self) -> None:
        """Crea, en el depósito, un dron, dos cajas, una persona y tres transportadores.

        El dron tiene dos brazos y la persona necesita el contenido de las dos cajas.
        """
        super().setUp()
        self.brazos = [Brazo("brazo1"), Brazo("brazo2")]
        self.dron = Dron("dron1", DEPOSITO, self.brazos)
        self.caja1 = Caja("caja1", DEPOSITO, COMIDA)
        self.caja2 = Caja("caja2", DEPOSITO, MEDICINA)
        self.persona = Persona("persona1", DEPOSITO, [COMIDA, MEDICINA])
        self.transportadores = [
            Transportador(f"transportador{numero}", DEPOSITO, 2) for numero in (1, 2, 3)
        ]

    def ayuda_en(
        self, mundo: Mundo, raton: tuple[float, float]
    ) -> list[_LineaAyuda] | None:
        """Devuelve las líneas de la ayuda que hay con el ratón en el punto ``raton``.

        Dibuja un fotograma del mundo con el ratón en ese punto. Si no está sobre
        ninguna figura que tenga ayuda, devuelve ``None``.
        """
        with mock.patch("pygame.mouse.get_pos", return_value=raton):
            self.dibujar_mundo(mundo)
        ayuda = self.renderizador._ayuda
        return None if ayuda is None else ayuda[0]

    def mundo_con_entregas(self, entregadas: list[Caja]) -> Mundo:
        """Crea un mundo en el que el dron ya ha entregado esas cajas a la persona.

        En el depósito están el dron, las dos cajas y la persona. El dron coge cada
        caja de ``entregadas`` y se la entrega a la persona, una después de otra, y
        el plan se ejecuta entero.
        """
        acciones: list[Accion] = []
        for numero, caja in enumerate(entregadas):
            acciones += [
                CogerCaja(self.dron, self.brazos[0], caja, 2 * numero, 1),
                EntregarCaja(
                    self.dron, self.brazos[0], caja, self.persona, 2 * numero + 1, 1
                ),
            ]
        mundo = self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja1, self.caja2],
            personas=[self.persona],
        )
        mundo.verificar()
        return mundo

    def mundo_con_cargas(
        self, cargadas: list[Caja], transportadores: list[Transportador]
    ) -> Mundo:
        """Crea un mundo en el que el dron ya ha metido esas cajas en un transportador.

        En el depósito están el dron, las cajas de ``cargadas`` y los
        ``transportadores``, todos sueltos. El dron coge cada caja y la mete en el
        primer transportador, una después de otra, y el plan se ejecuta entero.
        """
        acciones: list[Accion] = []
        for numero, caja in enumerate(cargadas):
            acciones += [
                CogerCaja(self.dron, self.brazos[0], caja, 2 * numero, 1),
                PonerCajaEnTransportador(
                    self.dron,
                    self.brazos[0],
                    caja,
                    transportadores[0],
                    2 * numero + 1,
                    1,
                ),
            ]
        mundo = self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=cargadas,
            transportadores=transportadores,
        )
        mundo.verificar()
        return mundo

    def mundo_con_transportadores_sujetos(
        self, transportadores: list[Transportador]
    ) -> Mundo:
        """Crea un mundo en el que el dron sujeta los dos primeros transportadores.

        El dron coge el primero con su primer brazo y el segundo con el otro, los
        dos de t=0 a t=1. El plan se ejecuta entero, y los demás siguen sueltos.
        """
        mundo = self.mundo_con(
            acciones=[
                CogerTransportador(self.dron, self.brazos[0], transportadores[0], 0, 1),
                CogerTransportador(self.dron, self.brazos[1], transportadores[1], 0, 1),
            ],
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            transportadores=transportadores,
        )
        mundo.verificar()
        return mundo

    def test_donde_no_hay_ninguna_figura_no_hay_ayuda(self) -> None:
        """Comprueba que no hay ayuda si el ratón no está sobre ninguna figura.

        El ratón está en la esquina superior izquierda de la ventana, lejos del
        depósito y de lo que hay en él.
        """
        mundo = self.mundo_con_entregas([])

        self.assertIsNone(self.ayuda_en(mundo, (0, 0)))

    def test_al_salir_el_raton_de_una_figura_su_ayuda_desaparece(self) -> None:
        """Comprueba que la ayuda de un fotograma no se queda para el siguiente.

        El ratón está primero sobre la localización, que da su ayuda, y después en
        la esquina superior izquierda de la ventana, donde no hay nada.
        """
        mundo = self.mundo_con(localizaciones=[DEPOSITO])
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_LOCALIZACION)
        self.ayuda_en(mundo, centro)

        self.assertIsNone(self.ayuda_en(mundo, (0, 0)))

    def test_la_ayuda_de_una_localizacion_es_su_nombre_entero(self) -> None:
        """Comprueba que la ayuda de una localización da su nombre sin acortar.

        El nombre no cabe en el círculo, que lo dibuja acortado.
        """
        mundo = self.mundo_con(localizaciones=[Localizacion(NOMBRE_LARGO)])
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_LOCALIZACION)

        self.assertEqual(self.ayuda_en(mundo, centro), [NOMBRE_LARGO])

    def test_un_dron_no_tiene_ayuda(self) -> None:
        """Comprueba que sobre un dron que está entre dos localizaciones no hay ayuda.

        El dron va del depósito a la otra localización de t=0 a t=2. En t=1 está a
        mitad de camino, fuera de los dos círculos: bajo el ratón solo está él, y
        su nombre ya va escrito encima.
        """
        mundo = self.mundo_con(
            acciones=[Mover(self.dron, DEPOSITO, LOCALIZACION1, 0, 2)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[self.dron],
        )
        mundo.avanzar_hasta(1)
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_DRON)

        self.assertIsNone(self.ayuda_en(mundo, centro))

    def test_un_dron_no_tapa_la_ayuda_de_su_localizacion(self) -> None:
        """Comprueba que bajo un dron parado sigue saliendo la ayuda de la localización.

        El dron se dibuja en el centro de la localización y tapa su nombre. Como no
        tiene ayuda, con el ratón sobre él la ayuda es la de la localización, que
        está debajo.
        """
        mundo = self.mundo_con(localizaciones=[DEPOSITO], drones=[self.dron])
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_DRON)

        self.assertEqual(self.ayuda_en(mundo, centro), ["deposito"])

    def test_la_ayuda_de_las_cajas_de_una_localizacion_las_lista_todas(self) -> None:
        """Comprueba que la ayuda del cuadrado de las cajas tiene una línea por caja.

        Cada línea es el nombre de una caja con su contenido entre paréntesis.
        """
        mundo = self.mundo_con_entregas([])
        (cuadrado,) = self.dibujar_mundo(mundo).rectangulos_de(_COLOR_CAJA)

        self.assertEqual(
            self.ayuda_en(mundo, cuadrado.center),
            ["caja1 (comida)", "caja2 (medicina)"],
        )

    def test_la_ayuda_de_las_cajas_de_una_localizacion_no_lista_las_entregadas(
        self,
    ) -> None:
        """Comprueba que la ayuda del cuadrado de las cajas solo da las que faltan.

        De las dos cajas del depósito, la primera ya está entregada: el cuadrado
        cuenta una caja, y su ayuda es la de esa.
        """
        mundo = self.mundo_con_entregas([self.caja1])
        (cuadrado,) = self.dibujar_mundo(mundo).rectangulos_de(_COLOR_CAJA)

        self.assertEqual(self.ayuda_en(mundo, cuadrado.center), ["caja2 (medicina)"])

    def test_el_cuadrado_de_las_cajas_entregadas_no_tiene_ayuda(self) -> None:
        """Comprueba que el cuadrado no tiene ayuda si todas sus cajas están entregadas.

        Las cajas entregadas están en la ayuda de la persona que las tiene.
        """
        mundo = self.mundo_con_entregas([self.caja1, self.caja2])
        (cuadrado,) = self.dibujar_mundo(mundo).rectangulos_de(_COLOR_CAJA_ENTREGADA)

        self.assertIsNone(self.ayuda_en(mundo, cuadrado.center))

    def test_la_ayuda_de_las_personas_de_una_localizacion_las_lista_todas(
        self,
    ) -> None:
        """Comprueba que la ayuda del círculo de las personas las lista una por línea.

        Ninguna de las dos personas ha recibido una caja, así que cada línea es
        solo un nombre.
        """
        mundo = self.mundo_con(
            localizaciones=[DEPOSITO],
            personas=[self.persona, Persona("persona2", DEPOSITO, COMIDA)],
        )
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_PERSONA)

        self.assertEqual(
            self.ayuda_en(mundo, centro), [("persona1", None), ("persona2", None)]
        )

    def test_la_ayuda_de_una_persona_lleva_al_lado_las_cajas_que_ha_recibido(
        self,
    ) -> None:
        """Comprueba que la ayuda de una persona da, al lado, cada caja que tiene.

        La persona ha recibido las dos cajas. Hay una línea por caja, y el nombre
        de la persona solo va en la primera.
        """
        mundo = self.mundo_con_entregas([self.caja1, self.caja2])
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(
            _COLOR_PERSONA_NECESIDADES_CUBIERTAS
        )

        self.assertEqual(
            self.ayuda_en(mundo, centro),
            [("persona1", "| caja1 (comida)"), ("", "| caja2 (medicina)")],
        )

    def test_la_ayuda_de_un_transportador_vacio_es_su_nombre(self) -> None:
        """Comprueba que la ayuda de un transportador suelto y vacío es su nombre.

        El transportador dibujado solo lleva su ocupación, ``"0/2"``.
        """
        mundo = self.mundo_con_cargas([], self.transportadores[:1])
        (rectangulo,) = self.dibujar_mundo(mundo).rectangulos_de(_COLOR_TRANSPORTADOR)

        self.assertEqual(
            self.ayuda_en(mundo, rectangulo.center), [("transportador1", None)]
        )

    def test_la_ayuda_de_un_transportador_lleva_al_lado_las_cajas_que_tiene_dentro(
        self,
    ) -> None:
        """Comprueba que la ayuda de un transportador da, al lado, cada caja que tiene.

        El dron ha metido las dos cajas en el transportador. Hay una línea por
        caja, y el nombre del transportador solo va en la primera.
        """
        mundo = self.mundo_con_cargas(
            [self.caja1, self.caja2], self.transportadores[:1]
        )
        (rectangulo,) = self.dibujar_mundo(mundo).rectangulos_de(_COLOR_TRANSPORTADOR)

        self.assertEqual(
            self.ayuda_en(mundo, rectangulo.center),
            [("transportador1", "| caja1 (comida)"), ("", "| caja2 (medicina)")],
        )

    def test_la_ayuda_de_una_pila_lista_todos_sus_transportadores(self) -> None:
        """Comprueba que la ayuda de una pila de transportadores los lista todos.

        En el depósito hay dos transportadores sueltos, y el dron ha metido una caja
        en el primero. La ayuda tiene una línea por transportador, con su nombre,
        su ocupación entre paréntesis y, al lado, las cajas que tiene dentro. La
        ocupación va en la ayuda porque la pila dibujada solo dice cuántos
        transportadores son. El ratón está sobre el rectángulo de detrás, en la
        esquina que asoma: toda la pila da la misma ayuda.
        """
        mundo = self.mundo_con_cargas([self.caja1], self.transportadores[:2])
        _, detras = sorted(
            self.dibujar_mundo(mundo).rectangulos_de(_COLOR_TRANSPORTADOR),
            key=lambda rectangulo: rectangulo.right,
        )
        # El borde derecho de un rectángulo de pygame es el primer píxel de fuera:
        # el último de dentro es el anterior.
        esquina_que_asoma = (detras.right - 1, detras.top)

        self.assertEqual(
            self.ayuda_en(mundo, esquina_que_asoma),
            [
                ("transportador1 (1/2)", "| caja1 (comida)"),
                ("transportador2 (0/2)", None),
            ],
        )

    def test_cada_transportador_sujeto_tiene_su_propia_ayuda(self) -> None:
        """Comprueba que la ayuda de un transportador que sujeta un dron es la suya.

        El dron sujeta dos transportadores vacíos, que se dibujan uno al lado del
        otro, en el orden de sus brazos. No forman una pila, así que cada uno da
        solo su nombre.
        """
        mundo = self.mundo_con_transportadores_sujetos(self.transportadores[:2])
        izquierdo, derecho = sorted(
            self.dibujar_mundo(mundo).rectangulos_de(_COLOR_TRANSPORTADOR),
            key=lambda rectangulo: rectangulo.left,
        )

        self.assertEqual(
            self.ayuda_en(mundo, izquierdo.center), [("transportador1", None)]
        )
        self.assertEqual(
            self.ayuda_en(mundo, derecho.center), [("transportador2", None)]
        )

    def test_la_ayuda_de_una_caja_sujeta_es_su_nombre_y_su_contenido(self) -> None:
        """Comprueba que la ayuda de una caja que sujeta un dron dice cuál es.

        El dron coge la caja de t=0 a t=1, y el plan se ejecuta entero.
        """
        mundo = self.mundo_con(
            acciones=[CogerCaja(self.dron, self.brazos[0], self.caja1, 0, 1)],
            localizaciones=[DEPOSITO],
            drones=[self.dron],
            cajas=[self.caja1],
        )
        mundo.verificar()
        (cuadrado,) = self.dibujar_mundo(mundo).rectangulos_de(_COLOR_CAJA)

        self.assertEqual(self.ayuda_en(mundo, cuadrado.center), ["caja1 (comida)"])

    def test_si_dos_figuras_se_solapan_la_ayuda_es_la_de_la_de_encima(self) -> None:
        """Comprueba que, donde dos figuras se solapan, la ayuda es la de la que se ve.

        El dron sujeta dos transportadores y en el depósito queda otro suelto. El
        que sujeta con el primer brazo se dibuja después que el suelto y pisa una
        parte de él. Con el ratón en esa parte, la ayuda es la del que sujeta.
        """
        mundo = self.mundo_con_transportadores_sujetos(self.transportadores)
        suelto, sujeto, _ = sorted(
            self.dibujar_mundo(mundo).rectangulos_de(_COLOR_TRANSPORTADOR),
            key=lambda rectangulo: rectangulo.left,
        )
        parte_pisada = suelto.clip(sujeto)

        self.assertEqual(
            self.ayuda_en(mundo, parte_pisada.center), [("transportador1", None)]
        )


# Un nombre mucho más ancho que la ventana.
NOMBRE_ENORME = "x" * 300


class TestColocacionDeLasAyudas(EscenarioDeObjeto):
    """La ayuda emergente se dibuja junto a su figura y dentro de la zona del mundo.

    La ventana tiene el tamaño mínimo, con el alto del panel de control reservado:
    es donde menos sitio hay para una ayuda.
    """

    def setUp(self) -> None:
        """Crea la ventana más pequeña y reserva en ella el alto del panel de control.

        Sustituye a la ventana del escenario, que es más grande.
        """
        super().setUp()
        # La ventana más pequeña que admite la biblioteca.
        self.ancho_ventana = _ANCHO_MINIMO
        self.alto_ventana = _ALTO_MINIMO
        self.renderizador = Renderizador(self.ancho_ventana, self.alto_ventana)
        self.control = PanelControl(self.ancho_ventana, self.alto_ventana)
        self.renderizador._reservar_panel_control(self.control._alto_panel)
        # El ancho y el alto de la zona del mundo: la ventana sin el panel de
        # control. Se calculan aquí, sin preguntar al renderizador.
        self.ancho_mundo = self.ancho_ventana
        self.alto_mundo = self.alto_ventana - self.control._alto_panel

    def dibujar_ayuda(
        self, mundo: Mundo, raton: tuple[float, float]
    ) -> tuple[pygame.Rect, list[str]]:
        """Dibuja la ayuda de la figura que hay en ``raton`` y devuelve lo dibujado.

        Dibuja un fotograma del mundo con el ratón en ese punto, que tiene que
        estar sobre una figura con ayuda, y después la ayuda, como hace la ventana.

        Returns:
            El rectángulo del fondo de la ayuda y sus textos: primero la columna
            izquierda de cada línea, y después la derecha de las líneas que la
            tienen.
        """
        with mock.patch("pygame.mouse.get_pos", return_value=raton):
            self.dibujar_mundo(mundo)
        fuente = mock.Mock(wraps=self.renderizador._fuente_pequena)
        with (
            mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rectangulos,
            mock.patch.object(self.renderizador, "_fuente_pequena", fuente),
        ):
            self.renderizador._dibujar_ayuda()

        # El primer rectángulo es el fondo; el segundo, su borde.
        fondo = rectangulos.call_args_list[0].args[2]
        textos = [llamada.args[0] for llamada in fuente.render.call_args_list]
        return fondo, textos

    def dibujar_ayuda_de_personas(
        self, mundo: Mundo
    ) -> tuple[pygame.Rect, pygame.Rect, list[str]]:
        """Dibuja la ayuda del único círculo de personas del mundo.

        Returns:
            El cuadrado que rodea el círculo y, como ``dibujar_ayuda()``, el fondo de
            la ayuda y sus textos.
        """
        dibujo = self.dibujar_mundo(mundo)
        # El círculo es de un color o de otro según le falte algo a alguna persona.
        ((centro, radio),) = dibujo.circulos_de(_COLOR_PERSONA) + dibujo.circulos_de(
            _COLOR_PERSONA_NECESIDADES_CUBIERTAS
        )
        x, y = centro
        circulo = pygame.Rect(x - radio, y - radio, 2 * radio, 2 * radio)
        return (circulo, *self.dibujar_ayuda(mundo, centro))

    def mundo_con_personas(self, nombres: list[str]) -> Mundo:
        """Crea un mundo con una persona por nombre, todas en la misma localización.

        Hay tres localizaciones, y las personas están en la última, que se dibuja
        en la fila de abajo, cerca del panel de control.
        """
        return self.mundo_con(
            localizaciones=[DEPOSITO, LOCALIZACION1, LOCALIZACION2],
            personas=[Persona(nombre, LOCALIZACION2, COMIDA) for nombre in nombres],
        )

    def mundo_con_entrega(self, nombre_persona: str, nombres_cajas: list[str]) -> Mundo:
        """Crea un mundo en el que una persona ya ha recibido cajas con esos nombres.

        Todo está en el depósito. El dron coge cada caja y se la entrega a la
        persona, una después de otra, y el plan se ejecuta entero. La primera caja
        es de comida y la segunda, si la hay, de medicina.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        persona = Persona(nombre_persona, DEPOSITO, [COMIDA, MEDICINA])
        contenidos = [COMIDA, MEDICINA]
        cajas = [
            Caja(nombre, DEPOSITO, contenidos[numero])
            for numero, nombre in enumerate(nombres_cajas)
        ]
        acciones: list[Accion] = []
        for numero, caja in enumerate(cajas):
            acciones += [
                CogerCaja(dron, brazo, caja, 2 * numero, 1),
                EntregarCaja(dron, brazo, caja, persona, 2 * numero + 1, 1),
            ]
        mundo = self.mundo_con(
            acciones=acciones,
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=cajas,
            personas=[persona],
        )
        mundo.verificar()
        return mundo

    def ancho_de(self, texto: str) -> int:
        """Devuelve el ancho en píxeles de ``texto`` con la fuente de las ayudas."""
        return self.renderizador._fuente_pequena.size(texto)[0]

    def test_la_ayuda_se_dibuja_a_la_derecha_de_su_figura(self) -> None:
        """Comprueba que la ayuda empieza a la derecha de su figura, algo más arriba.

        La persona está en la localización de abajo a la izquierda, y su ayuda, de
        una línea, cabe a su derecha.
        """
        mundo = self.mundo_con_personas(["persona1"])

        circulo, fondo, _ = self.dibujar_ayuda_de_personas(mundo)

        self.assertGreater(fondo.left, circulo.right)
        self.assertLess(fondo.top, circulo.top)

    def test_si_no_cabe_a_la_derecha_se_dibuja_a_la_izquierda(self) -> None:
        """Comprueba que la ayuda se dibuja a la izquierda si no cabe a la derecha.

        La persona está en la localización de la derecha, y su nombre es más ancho
        que el sitio que queda hasta el borde de la ventana. La ayuda se dibuja
        entera al otro lado.
        """
        nombre = "persona_con_un_nombre_que_no_cabe_a_la_derecha"
        mundo = self.mundo_con(
            localizaciones=[DEPOSITO, LOCALIZACION1],
            personas=[Persona(nombre, LOCALIZACION1, COMIDA)],
        )

        circulo, fondo, textos = self.dibujar_ayuda_de_personas(mundo)

        self.assertLess(fondo.right, circulo.left)
        self.assertEqual(textos, [nombre])

    def test_una_ayuda_que_cabe_se_dibuja_con_todas_sus_lineas(self) -> None:
        """Comprueba que la ayuda dibuja las dos columnas de cada una de sus líneas.

        La persona ha recibido dos cajas: su ayuda tiene dos líneas, con el nombre
        en la primera y una caja al lado en cada una.
        """
        mundo = self.mundo_con_entrega("persona1", ["caja1", "caja2"])

        _, _, textos = self.dibujar_ayuda_de_personas(mundo)

        # Primero la columna izquierda de las dos líneas, y después la derecha.
        self.assertEqual(
            textos, ["persona1", "", "| caja1 (comida)", "| caja2 (medicina)"]
        )

    def test_una_ayuda_que_no_cabe_debajo_sube_hasta_el_panel_de_control(self) -> None:
        """Comprueba que una ayuda que no cabe debajo de su figura sube hasta caber.

        Veinte personas en la fila de abajo dan una ayuda de veinte líneas, que no
        cabe entre su círculo y el panel de control. La ayuda sube hasta acabar
        encima del panel, a la distancia del margen, con todas sus líneas.
        """
        nombres = [f"persona{numero}" for numero in range(1, 21)]
        mundo = self.mundo_con_personas(nombres)

        _, fondo, textos = self.dibujar_ayuda_de_personas(mundo)

        self.assertEqual(fondo.bottom, self.alto_mundo - Renderizador._MARGEN_AYUDA)
        self.assertEqual(textos, nombres)

    def test_una_ayuda_mas_alta_que_el_mundo_se_recorta_hasta_caber(self) -> None:
        """Comprueba que una ayuda que no cabe en el alto del mundo se recorta.

        Sesenta personas dan una ayuda de sesenta líneas, más alta que la zona del
        mundo. La que se dibuja queda entre el borde de arriba de la ventana y el
        panel de control, a la distancia del margen.
        """
        nombres = [f"persona{numero}" for numero in range(1, 61)]
        mundo = self.mundo_con_personas(nombres)

        _, fondo, _ = self.dibujar_ayuda_de_personas(mundo)

        self.assertGreaterEqual(fondo.top, Renderizador._MARGEN_AYUDA)
        self.assertLessEqual(fondo.bottom, self.alto_mundo - Renderizador._MARGEN_AYUDA)

    def test_una_ayuda_recortada_dice_cuantas_lineas_faltan(self) -> None:
        """Comprueba que una ayuda recortada acaba diciendo cuántas líneas no se ven.

        De las sesenta personas se dibujan las primeras, en su orden. La última
        línea dice cuántas faltan.
        """
        nombres = [f"persona{numero}" for numero in range(1, 61)]
        mundo = self.mundo_con_personas(nombres)

        _, _, textos = self.dibujar_ayuda_de_personas(mundo)

        *visibles, ultima = textos
        self.assertEqual(visibles, nombres[: len(visibles)])
        self.assertEqual(ultima, f"… y {60 - len(visibles)} líneas más")

    def test_una_ayuda_con_una_sola_linea_de_mas_ya_se_recorta(self) -> None:
        """Comprueba el número exacto de líneas a partir del cual se recorta la ayuda.

        Una ayuda recortada tiene tantas líneas como caben en el mundo. Con ese
        número de personas, la ayuda se dibuja entera. Con una persona más ya no
        cabe: la última línea que se ve pasa a decir que faltan dos.
        """
        nombres = [f"persona{numero}" for numero in range(1, 61)]
        _, _, recortada = self.dibujar_ayuda_de_personas(
            self.mundo_con_personas(nombres)
        )
        caben = len(recortada)

        _, _, justa = self.dibujar_ayuda_de_personas(
            self.mundo_con_personas(nombres[:caben])
        )
        _, _, con_una_mas = self.dibujar_ayuda_de_personas(
            self.mundo_con_personas(nombres[: caben + 1])
        )

        self.assertEqual(justa, nombres[:caben])
        self.assertEqual(con_una_mas, [*nombres[: caben - 1], "… y 2 líneas más"])

    def test_una_ayuda_recortada_ocupa_todo_el_alto_del_mundo(self) -> None:
        """Comprueba que una ayuda recortada no deja sitio libre para otra línea.

        La ayuda de sesenta personas se recorta. La que se dibuja acaba justo
        encima del panel de control, a la distancia del margen, y arriba no le
        queda sitio para una línea más: se ven todas las líneas que caben.
        """
        nombres = [f"persona{numero}" for numero in range(1, 61)]
        mundo = self.mundo_con_personas(nombres)

        _, fondo, _ = self.dibujar_ayuda_de_personas(mundo)

        self.assertEqual(fondo.bottom, self.alto_mundo - Renderizador._MARGEN_AYUDA)
        self.assertLess(
            fondo.top - Renderizador._MARGEN_AYUDA,
            self.renderizador._fuente_pequena.get_linesize(),
        )

    def test_una_linea_mas_ancha_que_el_mundo_se_acorta_lo_justo_para_caber(
        self,
    ) -> None:
        """Comprueba que una ayuda de una columna se acorta al ancho del mundo.

        La ayuda de una localización es una sola línea, con su nombre. Si es
        enorme, queda entre los bordes de la ventana, a la distancia del margen, y
        ocupa todo ese ancho: con una letra más ya no cabría.
        """
        mundo = self.mundo_con(localizaciones=[Localizacion(NOMBRE_ENORME)])
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_LOCALIZACION)

        fondo, (texto,) = self.dibujar_ayuda(mundo, centro)

        ancho_libre = self.ancho_mundo - 2 * Renderizador._MARGEN_AYUDA
        self.assertTrue(texto.endswith("..."))
        self.assertGreaterEqual(fondo.left, Renderizador._MARGEN_AYUDA)
        self.assertLessEqual(fondo.width, ancho_libre)
        self.assertGreater(fondo.width + self.ancho_de("x"), ancho_libre)

    def test_con_el_panel_lateral_abierto_una_ayuda_ancha_no_llega_a_el(self) -> None:
        """Comprueba que una ayuda ancha no pasa por encima del panel lateral.

        Con el panel lateral abierto, la zona del mundo acaba donde empieza el
        panel. La ayuda de una localización de nombre enorme termina antes, a la
        distancia del margen.
        """
        lateral = PanelLateral(
            self.ancho_ventana, self.alto_ventana, self.control._alto_panel
        )
        # Se abre como en la ventana: con un clic en su botón.
        lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)
        )
        self.renderizador._reservar_panel_lateral(
            lateral._ancho_ocupado, lateral._ancho_esquina
        )
        mundo = self.mundo_con(localizaciones=[Localizacion(NOMBRE_ENORME)])
        ((centro, _),) = self.dibujar_mundo(mundo).circulos_de(_COLOR_LOCALIZACION)

        fondo, _ = self.dibujar_ayuda(mundo, centro)

        self.assertLessEqual(
            fondo.right, lateral._rectangulo.left - Renderizador._MARGEN_AYUDA
        )

    def test_si_el_nombre_es_corto_solo_se_acorta_la_caja(self) -> None:
        """Comprueba que un nombre corto se ve entero junto a una caja enorme.

        La persona ha recibido una caja de nombre enorme y otra de nombre corto. Se
        acorta la caja enorme, pero no el nombre de la persona ni la otra caja. La
        caja enorme se queda con todo el sitio que deja el nombre: con una letra
        más, la ayuda ya no cabría entre los márgenes.
        """
        mundo = self.mundo_con_entrega("persona1", [f"caja_{NOMBRE_ENORME}", "caja2"])

        _, fondo, textos = self.dibujar_ayuda_de_personas(mundo)

        nombre, _, caja_enorme, caja_corta = textos
        self.assertEqual(nombre, "persona1")
        self.assertTrue(caja_enorme.endswith("..."))
        self.assertEqual(caja_corta, "| caja2 (medicina)")
        self.assertGreater(
            fondo.width + self.ancho_de("x"),
            self.ancho_mundo - 2 * Renderizador._MARGEN_AYUDA,
        )

    def test_si_la_caja_es_corta_solo_se_acorta_el_nombre(self) -> None:
        """Comprueba que una caja corta se ve entera junto a un nombre enorme.

        El nombre de la persona se acorta y se queda con todo el sitio que deja la
        caja, que es más de la mitad del ancho de la ventana.
        """
        mundo = self.mundo_con_entrega(f"persona_{NOMBRE_ENORME}", ["caja1"])

        _, _, (nombre, caja) = self.dibujar_ayuda_de_personas(mundo)

        self.assertTrue(nombre.endswith("..."))
        self.assertEqual(caja, "| caja1 (comida)")
        self.assertGreater(self.ancho_de(nombre), self.ancho_mundo // 2)

    def test_si_el_nombre_y_la_caja_son_enormes_cada_uno_ocupa_la_mitad(self) -> None:
        """Comprueba que dos columnas enormes se reparten el ancho a partes iguales.

        El nombre de la persona y el de su caja se acortan, ninguno ocupa más de la
        mitad de la ayuda, y la ayuda queda dentro de la ventana, a la distancia
        del margen.
        """
        mundo = self.mundo_con_entrega(
            f"persona_{NOMBRE_ENORME}", [f"caja_{NOMBRE_ENORME}"]
        )

        _, fondo, (nombre, caja) = self.dibujar_ayuda_de_personas(mundo)

        for texto in (nombre, caja):
            self.assertTrue(texto.endswith("..."))
            self.assertLess(self.ancho_de(texto), fondo.width // 2)
        self.assertGreaterEqual(fondo.left, Renderizador._MARGEN_AYUDA)
        self.assertLessEqual(fondo.right, self.ancho_mundo - Renderizador._MARGEN_AYUDA)


class TestTamanoDeLaVentana(EscenarioDeDibujo):
    """La ventana tiene un tamaño mínimo, y el mundo se recoloca en el sitio que hay.

    El mundo es la ventana sin el panel de control, abajo, y sin el panel lateral,
    a la derecha. Sus tres localizaciones forman una cuadrícula de dos columnas y
    dos filas, centrada en esa zona.
    """

    # Lo que se reserva para los paneles en estas pruebas. Son medidas inventadas:
    # solo importa que al mundo le quede el resto. El alto es distinto de los 110
    # píxeles que el renderizador reserva hasta que existe el panel de control.
    ALTO_PANEL_CONTROL = 150
    ANCHO_PANEL_LATERAL = 300

    # Los tamaños de ventana en los que se mira que todo cabe: la más pequeña, una
    # grande, una ancha y baja y una estrecha y alta.
    TAMANOS = (
        (_ANCHO_MINIMO, _ALTO_MINIMO),
        (1920, 1080),
        (1900, 700),
        (_ANCHO_MINIMO, 1600),
    )

    def reservar_los_dos_paneles(self) -> None:
        """Reserva en el renderizador el alto y el ancho de los dos paneles."""
        self.renderizador._reservar_panel_control(self.ALTO_PANEL_CONTROL)
        self.renderizador._reservar_panel_lateral(self.ANCHO_PANEL_LATERAL, 0)

    def comprobar_que_la_cuadricula_esta_centrada_en(
        self, ancho: int, alto: int
    ) -> None:
        """Comprueba que las localizaciones están centradas en una zona de ese tamaño.

        La zona empieza en la esquina superior izquierda de la ventana. La
        cuadrícula está centrada si queda tan lejos de un borde de la zona como del
        borde opuesto. Se admite un píxel de diferencia, porque las posiciones se
        redondean a píxeles enteros.
        """
        dibujo = self.dibujar_mundo()
        centros = [centro for centro, _ in dibujo.circulos_de(_COLOR_LOCALIZACION)]
        columnas = [x for x, _ in centros]
        filas = [y for _, y in centros]
        self.assertAlmostEqual(min(columnas), ancho - max(columnas), delta=1)
        self.assertAlmostEqual(min(filas), alto - max(filas), delta=1)

    def cambiar_tamano(self, ancho: int, alto: int) -> None:
        """Cambia el tamaño de la ventana como cuando el usuario arrastra su borde.

        En una ventana con usuario, el sistema cambia el tamaño de la superficie y
        pygame envía después un evento ``VIDEORESIZE``. Aquí no hay usuario, así
        que la prueba hace las dos cosas. La primera hace falta porque el
        renderizador lee el tamaño de la superficie, no el del evento.
        """
        pygame.display.set_mode((ancho, alto), pygame.RESIZABLE)
        self.renderizador._gestionar_evento(
            pygame.event.Event(pygame.VIDEORESIZE, w=ancho, h=alto)
        )

    def comprobar_que_todo_cabe(
        self, ancho: int, alto: int, *, lateral_abierto: bool
    ) -> None:
        """Comprueba que en una ventana de ese tamaño nada se dibuja fuera del mundo.

        La ventana cambia a ese tamaño y se reserva lo que ocupan en ella el panel
        de control y, si está abierto, el panel lateral. Todas las figuras tienen
        que quedar en el resto.
        """
        self.cambiar_tamano(ancho, alto)
        alto_panel = PanelControl(ancho, alto)._alto_panel
        self.renderizador._reservar_panel_control(alto_panel)
        zona = pygame.Rect(0, 0, ancho, alto - alto_panel)
        if lateral_abierto:
            lateral = PanelLateral(ancho, alto, alto_panel)
            # Se abre como en la ventana: con un clic en su botón.
            lateral._gestionar_evento(
                evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)
            )
            self.renderizador._reservar_panel_lateral(
                lateral._ancho_ocupado, lateral._ancho_esquina
            )
            zona.width = lateral._rectangulo.left

        for figura in self.dibujar_mundo().figuras():
            self.assertTrue(zona.contains(figura), figura)

    def test_una_ventana_menor_que_el_minimo_se_crea_con_el_tamano_minimo(
        self,
    ) -> None:
        """Comprueba que no se puede crear una ventana más pequeña que el mínimo."""
        Renderizador(300, 200)

        self.assertEqual(
            pygame.display.get_surface().get_size(), (_ANCHO_MINIMO, _ALTO_MINIMO)
        )

    def test_si_se_estrecha_por_debajo_del_minimo_vuelve_al_ancho_minimo(self) -> None:
        """Comprueba que la ventana no se queda más estrecha que el mínimo.

        El gestor de ventanas puede dejar que el usuario encoja la ventana por
        debajo del tamaño mínimo. Al recibir ese cambio de tamaño, el renderizador
        le devuelve el ancho mínimo y le deja el alto, que sí vale.
        """
        self.cambiar_tamano(300, 700)

        self.assertEqual(pygame.display.get_surface().get_size(), (_ANCHO_MINIMO, 700))

    def test_si_se_acorta_por_debajo_del_minimo_vuelve_al_alto_minimo(self) -> None:
        """Comprueba que la ventana no se queda más baja que el mínimo.

        El ancho, que sí vale, se queda como está.
        """
        self.cambiar_tamano(1000, 200)

        self.assertEqual(pygame.display.get_surface().get_size(), (1000, _ALTO_MINIMO))

    def test_al_volver_al_tamano_minimo_el_mundo_se_recoloca_en_el(self) -> None:
        """Comprueba que el mundo ocupa la ventana mínima tras encogerla demasiado.

        La ventana se encoge por debajo del mínimo en las dos direcciones. Lo
        reservado antes para los dos paneles se sigue reservando después.
        """
        self.reservar_los_dos_paneles()

        self.cambiar_tamano(300, 200)

        self.comprobar_que_la_cuadricula_esta_centrada_en(
            _ANCHO_MINIMO - self.ANCHO_PANEL_LATERAL,
            _ALTO_MINIMO - self.ALTO_PANEL_CONTROL,
        )

    def test_al_cambiar_de_tamano_el_mundo_se_recoloca_en_la_ventana_nueva(
        self,
    ) -> None:
        """Comprueba que tras un cambio de tamaño el mundo ocupa la ventana nueva.

        La ventana pasa de su tamaño por defecto a 1600 por 900. Lo reservado antes
        para los dos paneles se sigue reservando después.
        """
        self.reservar_los_dos_paneles()

        self.cambiar_tamano(1600, 900)

        self.comprobar_que_la_cuadricula_esta_centrada_en(
            1600 - self.ANCHO_PANEL_LATERAL, 900 - self.ALTO_PANEL_CONTROL
        )

    def test_un_evento_que_no_es_un_cambio_de_tamano_no_se_atiende(self) -> None:
        """Comprueba que el renderizador solo dice que atiende los cambios de tamaño.

        La ventana pregunta al renderizador por cada evento, para saber si tiene
        que recolocar los paneles.
        """
        clic = evento_raton(pygame.MOUSEBUTTONDOWN, (10, 10))
        ancho, alto = OTRO_TAMANO
        cambio = pygame.event.Event(pygame.VIDEORESIZE, w=ancho, h=alto)

        self.assertFalse(self.renderizador._gestionar_evento(clic))
        self.assertTrue(self.renderizador._gestionar_evento(cambio))

    def test_al_reservar_el_panel_de_control_el_mundo_se_recoloca_encima(
        self,
    ) -> None:
        """Comprueba que el mundo se coloca en el alto que deja el panel de control.

        Al mundo le queda el resto del alto de la ventana, y todo su ancho. La
        reserva es lo último que se hace: si no recolocara el mundo, nada lo haría
        después.
        """
        ancho, alto = TAMANO_VENTANA

        self.renderizador._reservar_panel_control(self.ALTO_PANEL_CONTROL)

        self.comprobar_que_la_cuadricula_esta_centrada_en(
            ancho, alto - self.ALTO_PANEL_CONTROL
        )

    def test_al_reservar_el_panel_lateral_el_mundo_se_recoloca_a_su_izquierda(
        self,
    ) -> None:
        """Comprueba que el mundo se coloca en el ancho que deja el panel lateral.

        Con el alto del panel de control ya reservado, se reserva el ancho del
        panel lateral: al mundo le queda el resto de la ventana. La reserva es lo
        último que se hace: si no recolocara el mundo, nada lo haría después.
        """
        ancho, alto = TAMANO_VENTANA
        self.renderizador._reservar_panel_control(self.ALTO_PANEL_CONTROL)

        self.renderizador._reservar_panel_lateral(self.ANCHO_PANEL_LATERAL, 0)

        self.comprobar_que_la_cuadricula_esta_centrada_en(
            ancho - self.ANCHO_PANEL_LATERAL, alto - self.ALTO_PANEL_CONTROL
        )

    def test_a_cualquier_tamano_todo_lo_dibujado_cabe_en_la_zona_del_mundo(
        self,
    ) -> None:
        """Comprueba que nada se dibuja fuera del mundo en ventanas de varios tamaños.

        El panel lateral está cerrado, como al abrir la ventana. En t=4 el dron va
        de una localización a otra con un transportador y una caja, y hay otra caja
        dentro del transportador: se dibujan todos los tipos de figura.
        """
        self.mundo.avanzar_hasta(4)

        for ancho, alto in self.TAMANOS:
            with self.subTest(ancho=ancho, alto=alto):
                self.comprobar_que_todo_cabe(ancho, alto, lateral_abierto=False)

    def test_a_cualquier_tamano_todo_cabe_con_el_panel_lateral_abierto(self) -> None:
        """Comprueba que nada se dibuja debajo del panel lateral en varios tamaños.

        Con el panel lateral abierto, el mundo es más estrecho y se dibuja con otra
        disposición. El instante es t=4, como en
        ``test_a_cualquier_tamano_todo_lo_dibujado_cabe_en_la_zona_del_mundo``.
        """
        self.mundo.avanzar_hasta(4)

        for ancho, alto in self.TAMANOS:
            with self.subTest(ancho=ancho, alto=alto):
                self.comprobar_que_todo_cabe(ancho, alto, lateral_abierto=True)
