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

    def comprobar_que_todo_cabe_en(self, zona: pygame.Rect) -> None:
        """Comprueba que todo lo dibujado en cada fotograma cabe en ``zona``.

        Se miran todos los círculos y rectángulos de todos los fotogramas del plan.
        """
        for instante, dibujo in self.fotogramas():
            with self.subTest(instante=instante):
                for _, (x, y), radio, _ in dibujo.circulos:
                    circulo = pygame.Rect(x - radio, y - radio, 2 * radio, 2 * radio)
                    self.assertTrue(zona.contains(circulo), circulo)
                for _, rectangulo, _ in dibujo.rectangulos:
                    self.assertTrue(zona.contains(rectangulo), rectangulo)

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


class TestAyudas(EscenarioDeDibujo):
    """La ayuda emergente de lo que hay bajo el ratón."""

    def test_las_ayudas_se_dibujan_bajo_el_raton(self) -> None:
        """Comprueba que las ayudas se dibujan cuando el ratón está sobre un elemento.

        La ayuda de un elemento solo se dibuja mientras el ratón está sobre él, así
        que el ratón se mueve por una cuadrícula de puntos que cubre la ventana. Al
        menos un punto tiene que caer sobre un elemento: si no, la prueba no llegaría
        al código de las ayudas.
        """
        ayudas = 0
        for x in range(0, TAMANO_VENTANA[0], 25):
            for y in range(0, TAMANO_VENTANA[1], 25):
                with mock.patch("pygame.mouse.get_pos", return_value=(x, y)):
                    self.dibujar_fotograma()
                ayudas += self.renderizador._ayuda is not None

        self.assertGreater(ayudas, 0)

    def test_la_ayuda_de_una_localizacion_da_su_nombre_entero(self) -> None:
        """Comprueba que la ayuda de una localización da el nombre sin acortar.

        Sirve cuando el nombre no cabe en el círculo y cuando un dron lo tapa.
        """
        localizacion = Localizacion(NOMBRE_LARGO)
        mundo = Mundo(
            acciones=[],
            localizaciones=[localizacion],
            drones=[],
            cajas=[],
            personas=[],
            contenidos=[],
        )
        self.renderizador._poner_localizaciones(mundo.localizaciones)
        posicion = self.renderizador._posiciones_localizaciones[localizacion]

        with mock.patch("pygame.mouse.get_pos", return_value=posicion):
            self.renderizador._dibujar(mundo._simulacion)

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(self.renderizador._ayuda, ([NOMBRE_LARGO], mock.ANY))

    def test_la_ayuda_de_un_transportador_lleva_su_nombre(self) -> None:
        """Comprueba que la ayuda de un transportador empieza por su nombre.

        Si el transportador está vacío, la ayuda es solo su nombre. Con cajas, el
        nombre va en la primera línea y cada caja en la columna de al lado, como en
        la ayuda de las personas. El ``PonerCajaEnTransportador`` de caja1 va de
        t=1 a t=2.
        """

        def lineas_del_transportador() -> list[_LineaAyuda]:
            with mock.patch.object(
                Renderizador, "_dejar_ayuda_pendiente", autospec=True
            ) as dejar_ayuda_pendiente:
                self.dibujar_fotograma()
            return next(
                llamada.args[1]
                for llamada in dejar_ayuda_pendiente.call_args_list
                if llamada.args[1] and llamada.args[1][0][0] == "transportador1"
            )

        self.assertEqual(lineas_del_transportador(), [("transportador1", None)])

        self.mundo.avanzar_hasta(2.5)
        self.assertEqual(
            lineas_del_transportador(), [("transportador1", "| caja1 (comida)")]
        )

    def test_la_ayuda_de_una_pila_lista_todos_sus_transportadores(self) -> None:
        """Comprueba que la ayuda de una pila de transportadores los lista todos.

        En el depósito hay dos transportadores sueltos. El dron coge una caja de
        t=0 a t=1 y la mete en el primero de t=1 a t=2. Al final, la ayuda de la
        pila tiene una línea por transportador, con su nombre, su ocupación entre
        paréntesis y, al lado, las cajas que tiene dentro. La ocupación va en la
        ayuda porque la pila dibujada solo dice cuántos transportadores son.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        con_cajas = Transportador("transportador1", DEPOSITO, 2)
        sin_cajas = Transportador("transportador2", DEPOSITO, 2)
        caja = Caja("caja1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, inicio_sim=0, duracion_sim=1),
                PonerCajaEnTransportador(
                    dron, brazo, caja, con_cajas, inicio_sim=1, duracion_sim=1
                ),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[con_cajas, sin_cajas],
        )
        mundo.avanzar_hasta(2)
        self.renderizador._poner_localizaciones(mundo.localizaciones)
        posicion = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)[
            con_cajas
        ]

        with mock.patch("pygame.mouse.get_pos", return_value=posicion):
            self.renderizador._dibujar(mundo._simulacion)

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(
            self.renderizador._ayuda,
            (
                [
                    ("transportador1 (1/2)", "| caja1 (comida)"),
                    ("transportador2 (0/2)", None),
                ],
                mock.ANY,
            ),
        )

    def test_la_ayuda_de_un_transportador_sujeto_es_la_suya(self) -> None:
        """Comprueba que cada transportador que sujeta un dron da su propia ayuda.

        Un dron sujeta dos transportadores vacíos, uno al lado del otro. Con el
        ratón sobre cada uno, la ayuda es su nombre.
        """
        brazos = [Brazo("brazo1"), Brazo("brazo2")]
        dron = Dron("dron1", DEPOSITO, brazos)
        primero = Transportador("transportador1", DEPOSITO, 2)
        segundo = Transportador("transportador2", DEPOSITO, 2)
        mundo = Mundo(
            acciones=[
                CogerTransportador(dron, brazos[0], primero, 0, 1),
                CogerTransportador(dron, brazos[1], segundo, 0, 1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
            transportadores=[primero, segundo],
        )
        mundo.avanzar_hasta(1)
        self.renderizador._poner_localizaciones(mundo.localizaciones)
        posiciones = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)

        for transportador in (primero, segundo):
            with (
                self.subTest(transportador=transportador.nombre),
                mock.patch(
                    "pygame.mouse.get_pos", return_value=posiciones[transportador]
                ),
            ):
                self.renderizador._dibujar(mundo._simulacion)
                # La ayuda es un par (líneas, rectángulo): aquí solo importan las
                # líneas.
                self.assertEqual(
                    self.renderizador._ayuda,
                    ([(transportador.nombre, None)], mock.ANY),
                )

    def test_una_caja_que_sujeta_un_dron_tiene_su_ayuda(self) -> None:
        """Comprueba que la ayuda de una caja sujeta dice su nombre y su contenido."""
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        mundo = Mundo(
            acciones=[CogerCaja(dron, brazo, caja, 0, 1)],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
        )
        mundo.avanzar_hasta(1)
        self.renderizador._poner_localizaciones(mundo.localizaciones)
        posicion = self.renderizador._obtener_posiciones_dibujo(mundo._simulacion)[caja]

        with mock.patch("pygame.mouse.get_pos", return_value=posicion):
            self.renderizador._dibujar(mundo._simulacion)

        self.assertEqual(self.renderizador._ayuda, (["caja1 (comida)"], mock.ANY))

    def test_la_ayuda_es_la_del_elemento_de_encima(self) -> None:
        """Comprueba que, si dos elementos se solapan, se ve la ayuda del de encima.

        Un dron que lleva un transportador pasa por encima de otro suelto en su
        destino. Donde los dos se solapan, la ayuda tiene que ser la del que lleva,
        que se dibuja después y es el que se ve.
        """
        destino = Localizacion("destino")
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        llevado = Transportador("llevado", DEPOSITO, 2)
        suelto = Transportador("suelto", destino, 2)
        mundo = Mundo(
            acciones=[
                CogerTransportador(dron, brazo, llevado, inicio_sim=0, duracion_sim=1),
                Mover(dron, DEPOSITO, destino, inicio_sim=1, duracion_sim=10),
            ],
            localizaciones=[DEPOSITO, destino],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[llevado, suelto],
        )
        self.renderizador._poner_localizaciones(mundo._simulacion._localizaciones)

        # El dron avanza de décima en décima hasta que el transportador que lleva
        # pisa al suelto.
        solape = pygame.Rect(0, 0, 0, 0)
        for decimas in range(10, 111):
            mundo.avanzar_hasta(decimas / 10)
            with mock.patch.object(
                Renderizador, "_dejar_ayuda_pendiente", autospec=True
            ) as dejar_ayuda_pendiente:
                self.renderizador._dibujar(mundo._simulacion)
            # El rectángulo de cada transportador, por su nombre. Cada llamada es
            # _dejar_ayuda_pendiente(self, lineas, rectangulo): args[1] son las líneas
            # de su ayuda, y args[1][0][0], la columna izquierda de la primera, que es
            # el nombre del transportador; args[2] es el rectángulo donde se dibuja.
            rectangulos = {
                llamada.args[1][0][0]: llamada.args[2]
                for llamada in dejar_ayuda_pendiente.call_args_list
            }
            solape = rectangulos["llevado"].clip(rectangulos["suelto"])
            if solape.width and solape.height:
                break
        self.assertTrue(solape.width and solape.height)

        with mock.patch("pygame.mouse.get_pos", return_value=solape.center):
            self.renderizador._dibujar(mundo._simulacion)

        # La ayuda es un par (líneas, rectángulo): aquí solo importan las líneas.
        self.assertEqual(self.renderizador._ayuda, ([("llevado", None)], mock.ANY))

    def ayudas_de_personas(
        self, numero_personas: int
    ) -> tuple[Renderizador, list[pygame.Rect], list[list[tuple[str, str | None]]]]:
        """Recorre con el ratón la ventana más pequeña, con personas abajo.

        Las personas están en una localización de la fila de abajo. El ratón pasa
        por una cuadrícula de puntos, y en cada uno se dibuja el fotograma.

        Returns:
            El renderizador, el fondo de cada ayuda dibujada y las líneas que
            quedan de cada una, después de recortarla.
        """
        localizaciones = [Localizacion(f"loc{i}") for i in range(4)]
        personas = [
            Persona(f"persona{i}", localizaciones[3], COMIDA)
            for i in range(numero_personas)
        ]
        mundo = Mundo(
            acciones=[],
            localizaciones=localizaciones,
            drones=[],
            cajas=[],
            personas=personas,
            contenidos=[COMIDA, MEDICINA],
        )
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        pantalla = Renderizador(ancho, alto)
        pantalla._poner_localizaciones(mundo._simulacion._localizaciones)
        pantalla._reservar_panel_control(PanelControl(ancho, alto)._alto_panel)

        # Las líneas de cada ayuda, tal como las devuelve _recortar_ayuda().
        lineas: list[list[tuple[str, str | None]]] = []
        recortar_ayuda = Renderizador._recortar_ayuda

        def anotar_lineas(
            renderizador_ayuda: Renderizador,
            lineas_ayuda: list[tuple[str, str | None]],
            alto_linea: int,
            relleno: int,
            espaciado: int,
        ) -> list[tuple[str, str | None]]:
            recortadas = recortar_ayuda(
                renderizador_ayuda, lineas_ayuda, alto_linea, relleno, espaciado
            )
            lineas.append(recortadas)
            return recortadas

        fondos: list[pygame.Rect] = []
        for x in range(0, ancho, 20):
            for y in range(0, alto, 20):
                with (
                    mock.patch("pygame.mouse.get_pos", return_value=(x, y)),
                    mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rect,
                    mock.patch.object(Renderizador, "_recortar_ayuda", anotar_lineas),
                ):
                    pantalla._dibujar(mundo._simulacion)
                    pantalla._dibujar_ayuda()
                fondos += [
                    pygame.Rect(llamada.args[2])
                    for llamada in rect.call_args_list
                    if llamada.args[1] == renderizador._COLOR_FONDO_AYUDA
                ]

        return pantalla, fondos, lineas

    def test_una_ayuda_alta_no_queda_debajo_del_panel(self) -> None:
        """Comprueba que una ayuda que no cabe debajo de su elemento sube.

        Veinte personas en una localización de la fila de abajo dan una ayuda de
        veinte líneas, que no cabe entre ellas y el panel de control. La ayuda tiene
        que subir hasta acabar encima del panel, a la distancia del margen.
        """
        pantalla, fondos, _ = self.ayudas_de_personas(20)

        limite = pantalla._alto_mundo - Renderizador._MARGEN_AYUDA
        self.assertTrue(fondos)
        self.assertLessEqual(max(fondo.bottom for fondo in fondos), limite)
        # Al menos una ayuda ha tenido que subir: si no, la prueba no comprobaría
        # nada.
        self.assertIn(limite, [fondo.bottom for fondo in fondos])

    def test_una_ayuda_mas_alta_que_el_mundo_se_recorta(self) -> None:
        """Comprueba que una ayuda que no cabe en el mundo se recorta.

        Sesenta personas dan una ayuda de sesenta líneas, más alta que la zona del
        mundo de la ventana más pequeña. Tiene que caber entera en el mundo, con
        las primeras personas y una última línea que dice cuántas faltan.
        """
        pantalla, fondos, lineas = self.ayudas_de_personas(60)

        self.assertTrue(fondos)
        for fondo in fondos:
            self.assertGreaterEqual(fondo.top, Renderizador._MARGEN_AYUDA)
            self.assertLessEqual(
                fondo.bottom, pantalla._alto_mundo - Renderizador._MARGEN_AYUDA
            )

        # La ayuda de las personas es la única que se recorta.
        recortadas = [lineas_ayuda for lineas_ayuda in lineas if len(lineas_ayuda) > 1]
        self.assertTrue(recortadas)
        for lineas_ayuda in recortadas:
            *lineas_personas, (ultima, _) = lineas_ayuda
            self.assertEqual(ultima, f"… y {60 - len(lineas_personas)} líneas más")

    def test_una_ayuda_recortada_ocupa_todo_el_alto_del_mundo(self) -> None:
        """Comprueba que una ayuda recortada ocupa todo el alto del mundo.

        La ayuda de un transportador con cuarenta cajas solo lleva su nombre en la
        primera línea: en las demás, la columna izquierda está vacía, y un texto
        vacío se dibuja más bajo que un nombre. Si cada línea midiera lo que su
        texto, la ayuda se recortaría contando con líneas más altas que las que
        dibuja, y encima de ella quedaría sitio libre para varias líneas más.
        """
        localizaciones = [DEPOSITO, *(Localizacion(f"loc{i}") for i in range(3))]
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        transportador = Transportador("transportador1", DEPOSITO, 40)
        cajas = [Caja(f"caja{i}", DEPOSITO, COMIDA) for i in range(40)]
        acciones: list[Accion] = []
        for indice, caja in enumerate(cajas):
            acciones += [
                CogerCaja(dron, brazo, caja, 2 * indice, 1),
                PonerCajaEnTransportador(
                    dron, brazo, caja, transportador, 2 * indice + 1, 1
                ),
            ]
        mundo = Mundo(
            acciones=acciones,
            localizaciones=localizaciones,
            drones=[dron],
            cajas=cajas,
            personas=[],
            contenidos=[COMIDA, MEDICINA],
            transportadores=[transportador],
        )
        mundo.avanzar_hasta(math.inf)

        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        pantalla = Renderizador(ancho, alto)
        pantalla._poner_localizaciones(mundo._simulacion._localizaciones)
        pantalla._reservar_panel_control(PanelControl(ancho, alto)._alto_panel)

        # El ratón se pone en el centro del transportador, que es donde se ancla su
        # ayuda.
        with mock.patch.object(
            Renderizador,
            "_dejar_ayuda_pendiente",
            autospec=True,
            side_effect=Renderizador._dejar_ayuda_pendiente,
        ) as dejar_ayuda_pendiente:
            pantalla._dibujar(mundo._simulacion)
        rectangulo = next(
            llamada.args[2]
            for llamada in dejar_ayuda_pendiente.call_args_list
            if llamada.args[1][0][0] == "transportador1"
        )
        with (
            mock.patch("pygame.mouse.get_pos", return_value=rectangulo.center),
            mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rect,
        ):
            pantalla._dibujar(mundo._simulacion)
            pantalla._dibujar_ayuda()
        fondo = next(
            pygame.Rect(llamada.args[2])
            for llamada in rect.call_args_list
            if llamada.args[1] == renderizador._COLOR_FONDO_AYUDA
        )

        # Acaba en el límite de abajo, y arriba no le queda sitio para otra línea.
        self.assertEqual(
            fondo.bottom, pantalla._alto_mundo - Renderizador._MARGEN_AYUDA
        )
        self.assertLess(
            fondo.top - Renderizador._MARGEN_AYUDA,
            pantalla._fuente_pequena.get_linesize(),
        )

    def test_una_ayuda_mas_ancha_que_el_mundo_se_acorta(self) -> None:
        """Comprueba que una ayuda más ancha que el mundo se acorta y cabe en él.

        Con la ventana más pequeña y el panel lateral abierto, la zona del mundo es
        estrecha. Una ayuda con un texto enorme tiene que quedar dentro de ella, a
        la distancia del margen, para no pasar por encima del panel. Se comprueba
        también qué queda de cada ayuda: un nombre corto se ve entero y se acorta la
        columna ancha; si las dos son enormes, cada una se queda con la mitad; una
        línea de una sola columna puede ocupar todo el ancho.
        """
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        pantalla = Renderizador(ancho, alto)
        alto_panel = PanelControl(ancho, alto)._alto_panel
        pantalla._reservar_panel_control(alto_panel)
        ancho_panel_lateral = PanelLateral(ancho, alto, alto_panel)._rectangulo.width
        enorme = "x" * 300
        ayudas: list[list[tuple[str, str | None]]] = [
            [("persona1", f"| {enorme}"), ("", "| caja1 (comida)")],
            [(f"transportador_{enorme}", f"| {enorme}")],
            [(enorme, None)],
            [(f"persona_{enorme}", "| caja1 (comida)")],
        ]

        for ancho_lateral in (0, ancho_panel_lateral):
            pantalla._reservar_panel_lateral(ancho_lateral, 0)
            for indice, lineas in enumerate(ayudas):
                with self.subTest(panel_lateral=ancho_lateral, ayuda=indice):
                    pantalla._ayuda = ([*lineas], pygame.Rect(100, 100, 10, 10))
                    with mock.patch("pygame.draw.rect", wraps=pygame.draw.rect) as rect:
                        pantalla._dibujar_ayuda()
                    fondo = next(
                        pygame.Rect(llamada.args[2])
                        for llamada in rect.call_args_list
                        if llamada.args[1] == renderizador._COLOR_FONDO_AYUDA
                    )
                    self.assertGreaterEqual(fondo.left, Renderizador._MARGEN_AYUDA)
                    self.assertLessEqual(
                        fondo.right, pantalla._ancho_mundo - Renderizador._MARGEN_AYUDA
                    )

        # Lo que queda de cada ayuda, con 300 píxeles libres y 8 de separación.
        fuente = pantalla._fuente_pequena
        mitad = (300 - 8) // 2
        nombre_corto, nombres_largos, una_columna, caja_corta = (
            pantalla._acortar_ayuda(lineas, 300, 8) for lineas in ayudas
        )

        # El nombre corto queda entero. Se acorta la caja larga, pero no la corta
        # de la línea siguiente. str() solo es para mypy: la columna derecha es
        # str | None. Si fuera None, la prueba fallaría igual, porque "None" no
        # termina en "...".
        self.assertEqual(nombre_corto[0][0], "persona1")
        self.assertTrue(str(nombre_corto[0][1]).endswith("..."))
        self.assertEqual(nombre_corto[1], ("", "| caja1 (comida)"))

        # Si las dos columnas son enormes, cada una se queda con la mitad.
        izquierda, derecha = nombres_largos[0]
        for texto in (izquierda, str(derecha)):
            self.assertTrue(texto.endswith("..."))
            self.assertLessEqual(fuente.size(texto)[0], mitad)

        # Una línea de una sola columna se acorta al ancho entero: cabe en él, y con
        # una letra más ya no cabría.
        ((texto, sin_derecha),) = una_columna
        self.assertIsNone(sin_derecha)
        self.assertTrue(texto.endswith("..."))
        self.assertLessEqual(fuente.size(texto)[0], 300)
        una_letra_mas = enorme[: len(texto) - len("...") + 1] + "..."
        self.assertGreater(fuente.size(una_letra_mas)[0], 300)

        # Si la caja es corta, se acorta el nombre largo y la caja queda entera.
        ((izquierda, derecha),) = caja_corta
        self.assertTrue(izquierda.endswith("..."))
        self.assertEqual(derecha, "| caja1 (comida)")


class TestTamanoDeLaVentana(EscenarioDeDibujo):
    """La ventana cambia de tamaño y reparte su espacio con el panel de control."""

    def test_la_ventana_y_el_panel_se_pueden_redimensionar(self) -> None:
        """Comprueba que la ventana y el panel se dibujan tras cada cambio de tamaño."""
        for ancho, alto in ((800, 600), (1600, 900), (300, 200)):
            self.renderizador._redimensionar(ancho, alto)
            self.control._redimensionar(
                self.renderizador._ancho, self.renderizador._alto
            )
            self.dibujar_fotograma()

        # Un tamaño menor que el mínimo se sube al mínimo.
        self.assertEqual(self.renderizador._ancho, _ANCHO_MINIMO)
        self.assertEqual(self.renderizador._alto, _ALTO_MINIMO)

    def test_un_cambio_de_tamano_por_debajo_del_minimo_vuelve_al_minimo(self) -> None:
        """Comprueba que la ventana no se queda más pequeña que el mínimo.

        El gestor de ventanas puede dejar que el usuario encoja la ventana por
        debajo de ``_ANCHO_MINIMO`` y ``_ALTO_MINIMO``. Al recibir ese
        ``VIDEORESIZE``, el renderizador tiene que devolverla al tamaño mínimo.
        """
        pygame.display.set_mode((300, 200), pygame.RESIZABLE)
        evento = pygame.event.Event(pygame.VIDEORESIZE, w=300, h=200)

        self.assertTrue(self.renderizador._gestionar_evento(evento))

        self.assertEqual(
            self.renderizador._pantalla.get_size(), (_ANCHO_MINIMO, _ALTO_MINIMO)
        )
        self.dibujar_fotograma()

    def test_el_mundo_deja_al_panel_el_espacio_que_ocupa(self) -> None:
        """Comprueba que el mundo termina justo donde empieza el panel.

        El panel cambia de tamaño con la ventana, y con él el espacio que ocupa: el
        renderizador tiene que reservar exactamente ese espacio, y todas las
        localizaciones tienen que quedar por encima de él.
        """
        for ancho, alto in ((800, 600), (1400, 850), (1960, 1000), (3000, 1400)):
            with self.subTest(ancho=ancho, alto=alto):
                self.renderizador._redimensionar(ancho, alto)
                self.control._redimensionar(
                    self.renderizador._ancho, self.renderizador._alto
                )
                self.renderizador._reservar_panel_control(self.control._alto_panel)

                arriba_panel = (
                    self.control._boton_reproducir._rectangulo.y
                    - 2 * self.control._alto_linea_info
                )
                self.assertEqual(self.renderizador._alto_mundo, arriba_panel)

                radio = self.renderizador._radio_localizacion
                for _, y in self.renderizador._posiciones_localizaciones.values():
                    self.assertLessEqual(y + radio, arriba_panel)

                self.dibujar_fotograma()
