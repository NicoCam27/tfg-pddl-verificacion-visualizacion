"""Pruebas del ``PanelLateral``: los textos que muestra y cómo se maneja.

Primero, los textos que muestra, que se calculan sin dibujar nada. Después, el
panel en la ventana: su botón, sus pestañas y su lista.
"""

from __future__ import annotations

import math
import unittest
from unittest import mock

import pygame

from regression.apoyo.contenidos_y_localizaciones import COMIDA, DEPOSITO
from regression.visualizacion.escenario_visual import (
    TAMANO_VENTANA,
    EscenarioDePanelLateral,
    crear_mundo_con_dos_brazos,
    crear_mundo_de_entrega,
    evento_raton,
)
from simulador_pddl import (
    Brazo,
    Caja,
    CogerCaja,
    CogerTransportador,
    Dron,
    Mundo,
    PonerCajaEnTransportador,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion
from simulador_pddl.visualizacion.panel_control import (
    PanelControl,
)
from simulador_pddl.visualizacion.panel_lateral import (
    _AVISO_SIN_ACCIONES,
    _AVISO_SIN_OBJETIVOS,
    _AVISO_SIN_OBJETOS,
    PanelLateral,
    _clase_objetivo,
    _detalles_accion,
    _detalles_caja,
    _detalles_dron,
    _detalles_objetivo,
    _detalles_persona,
    _detalles_transportador,
    _estado_del_plan,
    _partir_en_lineas,
    _texto_objetivos,
)
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
    _clase_accion,
)


class TestEstadoDelPlan(unittest.TestCase):
    """El estado del plan y la línea de objetivos que muestra el panel."""

    def test_mientras_el_plan_no_ha_terminado_esta_en_curso(self) -> None:
        """Comprueba que el estado es ``"EN CURSO"`` y no ``"INCOMPLETO"``.

        Un objetivo cumplido a mitad del plan aún puede deshacerse, así que el
        veredicto de un plan sin terminar sería siempre ``"INCOMPLETO"``.
        """
        mundo = crear_mundo_de_entrega()
        for instante in (0, 1.5, 2.5):
            with self.subTest(instante=instante):
                informe = mundo.avanzar_hasta(instante)
                self.assertEqual(informe.veredicto, InformeVerificacion.INCOMPLETO)
                self.assertEqual(_estado_del_plan(informe), "EN CURSO")

    def test_al_terminar_el_estado_es_el_veredicto(self) -> None:
        """Comprueba que el estado de un plan terminado sin errores es su veredicto."""
        casos = {
            "alcanzables": InformeVerificacion.VALIDO,
            "uno sin lograr": InformeVerificacion.NO_RESUELVE,
            "ninguno": InformeVerificacion.EJECUTABLE,
        }
        for objetivos, veredicto in casos.items():
            with self.subTest(objetivos=objetivos):
                informe = crear_mundo_de_entrega(objetivos=objetivos).avanzar_hasta(
                    math.inf
                )
                self.assertEqual(_estado_del_plan(informe), veredicto)

    def test_si_falla_una_accion_el_estado_es_no_ejecutable(self) -> None:
        """Comprueba que el estado es el veredicto en cuanto falla una acción."""
        informe = crear_mundo_de_entrega(con_error=True).avanzar_hasta(math.inf)

        self.assertEqual(_estado_del_plan(informe), InformeVerificacion.NO_EJECUTABLE)

    def test_linea_de_objetivos(self) -> None:
        """Comprueba que la línea cuenta los objetivos cumplidos, o dice que no hay."""
        mundo = crear_mundo_de_entrega(objetivos="uno sin lograr")
        self.assertEqual(
            _texto_objetivos(mundo._simulacion._crear_informe()),
            "Objetivos cumplidos: 1/2",
        )
        self.assertEqual(
            _texto_objetivos(mundo.avanzar_hasta(math.inf)),
            "Objetivos cumplidos: 1/2",
        )
        self.assertEqual(
            _texto_objetivos(crear_mundo_de_entrega(objetivos="ninguno").verificar()),
            "Sin objetivos",
        )


class TestObjetivosDeLaLista(unittest.TestCase):
    """Cómo va cada objetivo de la lista, sus detalles y cómo se parte el texto."""

    def test_clase_de_cada_objetivo(self) -> None:
        """Comprueba que un objetivo sigue pendiente hasta cumplirse o acabar el plan.

        La persona recibe la comida en t=3. El dron está en el depósito al empezar
        y lo deja en t=2, al terminar el movimiento, y nunca llega a localizacion2. Un
        objetivo que nunca se ha cumplido sigue pendiente hasta que el plan
        termina, y entonces no se ha logrado. Uno que se cumplió y después se
        deshizo está roto: no vuelve a estar pendiente mientras el plan sigue, ni
        pasa a no logrado cuando termina.
        """
        mundo = crear_mundo_de_entrega(objetivos="de cada clase")
        casos = {
            1.5: ["pendiente", "cumplido", "pendiente"],
            2.5: ["pendiente", "roto", "pendiente"],
            math.inf: ["cumplido", "roto", "no logrado"],
        }
        for instante, clases in casos.items():
            with self.subTest(instante=instante):
                informe = mundo.avanzar_hasta(instante)
                self.assertEqual(
                    [
                        _clase_objetivo(estado, informe)
                        for estado in informe.estados_objetivos
                    ],
                    clases,
                )

    def test_si_falla_una_accion_los_pendientes_no_se_logran(self) -> None:
        """Comprueba que un plan que falla deja sin lograr lo que estaba pendiente."""
        informe = crear_mundo_de_entrega(
            objetivos="de cada clase", con_error=True
        ).avanzar_hasta(math.inf)

        self.assertEqual(
            _clase_objetivo(informe.estados_objetivos[2], informe), "no logrado"
        )

    def test_detalles_de_un_objetivo(self) -> None:
        """Comprueba que los detalles de un objetivo explican cómo va.

        Uno pendiente dice que todavía no se ha cumplido; uno roto, cuándo se
        cumplió y cuándo se rompió, y uno cumplido, desde cuándo se cumple.
        Mientras no se cumple, se añade por qué.
        """
        mundo = crear_mundo_de_entrega(objetivos="uno sin lograr")
        informe = mundo.avanzar_hasta(2.5)
        estado_persona, estado_dron = informe.estados_objetivos

        self.assertEqual(
            _detalles_objetivo(estado_persona, "pendiente"),
            [
                "Todavía no se ha cumplido",
                "Ahora: la persona persona1 no posee ninguna caja",
            ],
        )
        self.assertEqual(
            _detalles_objetivo(estado_dron, "roto"),
            [
                "Se cumplió en t=0.00s y se rompió en t=2.00s",
                (
                    "Ahora: el dron dron1 está en la localización localizacion1, no "
                    "en la localización deposito"
                ),
            ],
        )

        informe = mundo.avanzar_hasta(math.inf)
        self.assertEqual(
            _detalles_objetivo(informe.estados_objetivos[0], "cumplido"),
            ["Cumplido desde t=3.00s"],
        )

    def test_partir_en_lineas(self) -> None:
        """Comprueba que el texto se parte por palabras sin pasar del ancho.

        Una palabra que no cabe sola en una línea se acorta con puntos suspensivos.
        """
        pygame.font.init()
        fuente = pygame.font.SysFont(None, 18)
        texto = "la persona persona1 posee una caja con el contenido 'comida'"

        lineas = _partir_en_lineas(fuente, texto, 120)

        self.assertGreater(len(lineas), 1)
        self.assertEqual(" ".join(lineas).split(), texto.split())
        for linea in lineas:
            self.assertLessEqual(fuente.size(linea)[0], 120)

        [acortada] = _partir_en_lineas(fuente, "transportador_muy_largo", 60)
        self.assertTrue(acortada.endswith("..."))
        self.assertLessEqual(fuente.size(acortada)[0], 60)


class TestAccionesDelPlan(unittest.TestCase):
    """Cómo va cada acción de la lista del plan y sus detalles."""

    def test_clase_de_cada_accion(self) -> None:
        """Comprueba que cada acción pasa de sin empezar a en ejecución y terminada."""
        mundo = crear_mundo_de_entrega()
        simulacion = mundo._simulacion
        casos = {
            0: ["en ejecución", "sin empezar", "sin empezar"],
            1.5: ["terminada", "en ejecución", "sin empezar"],
            math.inf: ["terminada", "terminada", "terminada"],
        }
        for instante, clases in casos.items():
            with self.subTest(instante=instante):
                mundo.avanzar_hasta(instante)
                self.assertEqual(
                    [
                        _clase_accion(accion, simulacion)
                        for accion in simulacion._acciones
                    ],
                    clases,
                )

    def test_si_falla_una_accion_las_que_se_ejecutaban_se_interrumpen(self) -> None:
        """Comprueba que, si falla una acción, las que estaban en curso se interrumpen.

        Al reiniciar, ninguna acción queda marcada como fallida.
        """
        mundo = crear_mundo_con_dos_brazos()
        simulacion = mundo._simulacion

        mundo.avanzar_hasta(math.inf)
        self.assertEqual(
            [_clase_accion(accion, simulacion) for accion in simulacion._acciones],
            ["interrumpida", "fallida", "sin empezar"],
        )

        mundo.reiniciar()
        self.assertEqual(
            [_clase_accion(accion, simulacion) for accion in simulacion._acciones],
            ["sin empezar", "sin empezar", "sin empezar"],
        )

    def test_detalles_de_una_accion(self) -> None:
        """Comprueba que los detalles de una acción dan sus objetos, tiempos y error."""
        mundo = crear_mundo_de_entrega(con_error=True)
        simulacion = mundo._simulacion
        mundo.avanzar_hasta(math.inf)
        coger, *_, mover = simulacion._acciones

        self.assertEqual(
            _detalles_accion(coger, None),
            ["dron1, brazo, caja1", "De t=0.00s a t=1.00s"],
        )
        self.assertEqual(
            _detalles_accion(mover, simulacion._error),
            [
                "dron1, deposito, localizacion1",
                "De t=3.00s a t=4.00s",
                (
                    "Falló: el dron dron1 no está en la localización deposito, está "
                    "en la localización localizacion1"
                ),
            ],
        )


class TestObjetosDeLaLista(unittest.TestCase):
    """Lo que dice de cada objeto la lista de objetos."""

    def test_detalles_de_un_dron_y_de_una_caja(self) -> None:
        """Comprueba que los detalles del dron y la caja cambian al coger y al entregar.

        Mientras el dron coge la caja, la caja ya es suya, pero no está en el brazo
        hasta que la acción termina.
        """
        mundo = crear_mundo_de_entrega()
        simulacion = mundo._simulacion
        [dron] = simulacion._drones
        [caja] = simulacion._cajas
        self.assertEqual(_detalles_dron(dron), ["En deposito", "Brazo brazo: vacío"])
        self.assertEqual(_detalles_caja(caja), ["Disponible", "En deposito"])

        casos = {
            0.5: (
                ["En deposito", "Brazo brazo: vacío"],
                ["La lleva el dron dron1", "En deposito"],
            ),
            1.5: (
                ["En deposito", "Brazo brazo: caja1 (comida)"],
                ["La lleva el dron dron1", "En deposito"],
            ),
            math.inf: (
                ["En localizacion1", "Brazo brazo: vacío"],
                ["Entregada a la persona persona1", "En localizacion1"],
            ),
        }
        for instante, (detalles_dron, detalles_caja) in casos.items():
            with self.subTest(instante=instante):
                mundo.avanzar_hasta(instante)
                self.assertEqual(_detalles_dron(dron), detalles_dron)
                self.assertEqual(_detalles_caja(caja), detalles_caja)

    def test_detalles_de_una_persona(self) -> None:
        """Comprueba que los detalles de una persona cambian al recibir la caja."""
        mundo = crear_mundo_de_entrega()
        [persona] = mundo._simulacion._personas

        self.assertEqual(
            _detalles_persona(persona),
            ["En localizacion1", "Necesita: comida", "No tiene ninguna caja"],
        )
        mundo.avanzar_hasta(math.inf)
        self.assertEqual(
            _detalles_persona(persona),
            ["En localizacion1", "No necesita nada", "Tiene: caja1 (comida)"],
        )

    def test_detalles_de_un_transportador(self) -> None:
        """Comprueba que los detalles dicen quién lleva el transportador y qué contiene.

        El brazo del dron que lo lleva lo nombra, y la caja dice que está dentro.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 2)
        mundo = Mundo(
            acciones=[
                CogerCaja(dron, brazo, caja, 0, 1),
                PonerCajaEnTransportador(dron, brazo, caja, transportador, 1, 1),
                CogerTransportador(dron, brazo, transportador, 2, 1),
            ],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )

        self.assertEqual(
            _detalles_transportador(transportador),
            ["En deposito", "No lo lleva ningún dron", "Cajas (0/2): ninguna"],
        )
        mundo.avanzar_hasta(math.inf)
        self.assertEqual(
            _detalles_transportador(transportador),
            [
                "En deposito",
                "Lo lleva el dron dron1 con el brazo brazo",
                "Cajas (1/2): caja1 (comida)",
            ],
        )
        self.assertEqual(
            _detalles_dron(dron), ["En deposito", "Brazo brazo: transportador1"]
        )
        self.assertEqual(
            _detalles_caja(caja),
            ["Dentro del transportador transportador1", "En deposito"],
        )


class TestAbrirYCerrarElPanel(EscenarioDePanelLateral):
    """El botón abre y cierra el panel, y el espacio que ocupa abierto."""

    def test_el_boton_abre_y_cierra_el_panel(self) -> None:
        """Comprueba que el panel empieza cerrado y que cada clic lo abre o cierra."""
        self.assertFalse(self.lateral._abierto)
        self.assertEqual(self.lateral._ancho_ocupado, 0)
        self.assertGreater(self.lateral._ancho_esquina, 0)

        self.assertTrue(self.lateral._gestionar_evento(self.clic_en(self.lateral)))
        self.assertTrue(self.lateral._abierto)
        self.assertEqual(self.lateral._boton._texto, "Ocultar panel")
        self.assertEqual(self.lateral._ancho_ocupado, self.lateral._rectangulo.width)
        self.assertEqual(self.lateral._ancho_esquina, 0)

        self.assertTrue(self.lateral._gestionar_evento(self.clic_en(self.lateral)))
        self.assertFalse(self.lateral._abierto)
        self.assertEqual(self.lateral._boton._texto, "Mostrar panel")

    def test_otros_eventos_no_cambian_el_panel(self) -> None:
        """Comprueba que solo un clic izquierdo en el botón abre el panel."""
        derecho = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=self.lateral._boton._rectangulo.center,
            button=pygame.BUTTON_RIGHT,
        )
        fuera = evento_raton(pygame.MOUSEBUTTONDOWN, (0, 0))
        for evento in (derecho, fuera):
            with self.subTest(evento=evento):
                self.assertFalse(self.lateral._gestionar_evento(evento))
                self.assertFalse(self.lateral._abierto)

    def test_el_panel_queda_encima_del_panel_de_control(self) -> None:
        """Comprueba que el panel ocupa la derecha, desde arriba hasta los controles."""
        ancho, alto = TAMANO_VENTANA
        rectangulo = self.lateral._rectangulo

        self.assertEqual(rectangulo.right, ancho)
        self.assertEqual(rectangulo.top, 0)
        self.assertEqual(rectangulo.bottom, alto - self.control._alto_panel)

    def test_abierto_el_mundo_no_se_dibuja_debajo(self) -> None:
        """Comprueba que las localizaciones quedan a la izquierda del panel abierto."""
        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        self.renderizador._reservar_panel_lateral(
            self.lateral._ancho_ocupado, self.lateral._ancho_esquina
        )

        radio = self.renderizador._radio_localizacion
        for x, _ in self.renderizador._posiciones_localizaciones.values():
            self.assertLessEqual(x + radio, self.lateral._rectangulo.left)

    def test_conserva_si_esta_abierto_al_redimensionar(self) -> None:
        """Comprueba que el panel sigue abierto y se recoloca en la ventana nueva.

        El panel de control también cambia de alto con la ventana, así que el panel
        lateral recibe ese alto nuevo y tiene que acabar justo encima de él.
        """
        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        ancho, alto = 1400, 850
        self.control._redimensionar(ancho, alto)

        self.lateral._redimensionar(ancho, alto, self.control._alto_panel)

        self.assertTrue(self.lateral._abierto)
        self.assertEqual(self.lateral._rectangulo.right, ancho)
        self.assertEqual(
            self.lateral._rectangulo.bottom, alto - self.control._alto_panel
        )

    def test_en_una_ventana_grande_el_panel_crece_con_su_texto(self) -> None:
        """Comprueba que el ancho del panel crece con la escala tanto como su texto.

        Las dos ventanas son mucho más anchas que altas. Así, en las dos, la parte de
        su ancho que puede ocupar el panel (``_PROPORCION_ANCHO``) es mayor que su
        ancho de diseño escalado, y el panel mide este último. Entre ellas solo cambia
        la escala: 1 en la primera y la máxima en la segunda. Como el panel y su texto
        crecen con la escala, en una línea del panel tienen que caber casi tantas
        letras en las dos ventanas.
        """

        # Cuenta cuántas "m" caben en una línea del panel. Valdría cualquier letra,
        # porque se compara lo mismo en las dos ventanas, pero una letra ancha, como
        # la "m", se mide con menos error.
        def letras_por_linea(ancho: int, alto: int) -> float:
            lateral = PanelLateral(ancho, alto, 0)
            return lateral._rectangulo.width / lateral._fuente_texto.size("m")[0]

        normal = letras_por_linea(2 * _ANCHO_POR_DEFECTO, _ALTO_POR_DEFECTO)
        grande = letras_por_linea(4 * _ANCHO_POR_DEFECTO, 2 * _ALTO_POR_DEFECTO)
        # Las dos cuentas no salen idénticas: los tamaños del texto se redondean, así
        # que el texto no crece exactamente lo mismo que el panel. Por eso se admite
        # que en la ventana grande quepan hasta un 10 % menos de letras.
        self.assertGreaterEqual(grande, 0.9 * normal)


class TestDibujoDelPanel(EscenarioDePanelLateral):
    """El panel se dibuja sin errores en los casos más exigentes."""

    def test_se_dibuja_en_la_ventana_mas_pequena(self) -> None:
        """Comprueba que el panel se dibuja abierto y cerrado, con y sin error.

        Abierto, se dibuja con cada pestaña.
        """
        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        renderizador = Renderizador(ancho, alto)
        control = PanelControl(ancho, alto)
        lateral = PanelLateral(ancho, alto, control._alto_panel)

        # El panel cabe en la ventana, y su botón queda dentro de él al abrirlo.
        self.assertTrue(renderizador._pantalla.get_rect().contains(lateral._rectangulo))
        self.assertTrue(lateral._rectangulo.contains(lateral._boton._rectangulo))

        # Dibujar no lanza nada, abierto o cerrado, con un error o sin él.
        for con_error in (False, True):
            mundo = crear_mundo_de_entrega(con_error=con_error)
            mundo.avanzar_hasta(math.inf)
            renderizador._poner_localizaciones(mundo._simulacion._localizaciones)
            for abierto, pestana in (
                (False, "Plan"),
                (True, "Plan"),
                (True, "Objetivos"),
                (True, "Objetos"),
            ):
                with self.subTest(
                    con_error=con_error, abierto=abierto, pestana=pestana
                ):
                    lateral._abierto = abierto
                    lateral._pestana = pestana
                    renderizador._reservar_panel_lateral(
                        lateral._ancho_ocupado, lateral._ancho_esquina
                    )
                    renderizador._dibujar(mundo._simulacion)
                    lateral._dibujar(renderizador._pantalla, mundo._simulacion)
                    renderizador._dibujar_ayuda()

    def test_se_dibuja_a_mitad_de_una_accion_con_un_transportador(self) -> None:
        """Comprueba que el panel se dibuja con una acción en curso y un transportador.

        A mitad de la carga, la fila de la acción lleva su barra de progreso, y la
        pestaña de objetos tiene el grupo de los transportadores. Dibujar no lanza
        nada en ninguna pestaña.
        """
        brazo = Brazo("brazo")
        dron = Dron("dron1", DEPOSITO, [brazo])
        caja = Caja("caja1", DEPOSITO, COMIDA)
        transportador = Transportador("transportador1", DEPOSITO, 2)
        carga = PonerCajaEnTransportador(dron, brazo, caja, transportador, 1, 1)
        mundo = Mundo(
            acciones=[CogerCaja(dron, brazo, caja, 0, 1), carga],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[caja],
            personas=[],
            contenidos=[COMIDA],
            transportadores=[transportador],
        )
        mundo.avanzar_hasta(1.5)
        self.assertTrue(carga.iniciada)
        self.assertFalse(carga.terminada)

        ancho, alto = _ANCHO_MINIMO, _ALTO_MINIMO
        pygame.init()
        self.addCleanup(pygame.quit)
        renderizador = Renderizador(ancho, alto)
        control = PanelControl(ancho, alto)
        lateral = PanelLateral(ancho, alto, control._alto_panel)
        renderizador._poner_localizaciones(mundo._simulacion._localizaciones)
        lateral._abierto = True
        renderizador._reservar_panel_lateral(
            lateral._ancho_ocupado, lateral._ancho_esquina
        )
        for pestana in ("Plan", "Objetivos", "Objetos"):
            with self.subTest(pestana=pestana):
                lateral._pestana = pestana
                renderizador._dibujar(mundo._simulacion)
                lateral._dibujar(renderizador._pantalla, mundo._simulacion)


class TestPestanas(EscenarioDePanelLateral):
    """Las tres pestañas del panel: el plan, los objetivos y los objetos."""

    def test_empieza_en_el_plan_y_las_pestanas_cambian_la_lista(self) -> None:
        """Comprueba que se empieza en la pestaña del plan y que se puede cambiar.

        Con la pestaña de objetivos, no queda ninguna fila del plan que pulsar.
        """
        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        self.lateral._dibujar(self.renderizador._pantalla, self.simulacion)
        self.assertEqual(self.lateral._pestana, "Plan")
        self.assertEqual(
            [accion for _, accion in self.lateral._filas_plan],
            self.simulacion._acciones,
        )

        objetivos = self.lateral._rectangulos_pestanas["Objetivos"].center
        self.assertFalse(
            self.lateral._gestionar_evento(
                evento_raton(pygame.MOUSEBUTTONDOWN, objetivos)
            )
        )
        self.lateral._dibujar(self.renderizador._pantalla, self.simulacion)
        self.assertEqual(self.lateral._pestana, "Objetivos")
        self.assertEqual(self.lateral._filas_plan, [])

        plan = self.lateral._rectangulos_pestanas["Plan"].center
        self.lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, plan))
        self.assertEqual(self.lateral._pestana, "Plan")

    def test_la_pestana_de_objetos_los_agrupa_por_tipo(self) -> None:
        """Comprueba que la pestaña de objetos agrupa los objetos por tipo.

        Un tipo sin objetos no tiene grupo: este problema no tiene transportadores.
        """
        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        self.lateral._dibujar(self.renderizador._pantalla, self.simulacion)
        objetos = self.lateral._rectangulos_pestanas["Objetos"].center
        self.lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, objetos))

        with mock.patch.object(
            PanelLateral,
            "_dibujar_linea",
            autospec=True,
            side_effect=PanelLateral._dibujar_linea,
        ) as dibujar_linea:
            self.lateral._dibujar(self.renderizador._pantalla, self.simulacion)

        # Las dos primeras líneas son las de la cabecera: el tiempo y los objetivos.
        titulos = [llamada.args[2] for llamada in dibujar_linea.call_args_list][2:]
        self.assertEqual(titulos, ["Drones (1)", "Cajas (1)", "Personas (1)"])

    def test_una_pestana_sin_nada_que_listar_lo_dice(self) -> None:
        """Comprueba que una pestaña vacía muestra un aviso en lugar de nada.

        Un problema sin acciones, sin objetivos y sin drones, transportadores, cajas
        ni personas deja vacías las tres pestañas: cada una dice por qué. En un
        problema con todo eso, ninguna pestaña muestra aviso.
        """
        vacio = Mundo(
            acciones=[],
            localizaciones=[DEPOSITO],
            drones=[],
            cajas=[],
            personas=[],
            contenidos=[COMIDA],
        )
        avisos = {
            "Plan": _AVISO_SIN_ACCIONES,
            "Objetivos": _AVISO_SIN_OBJETIVOS,
            "Objetos": _AVISO_SIN_OBJETOS,
        }
        self.lateral._gestionar_evento(self.clic_en(self.lateral))

        for mundo, esperados in ((vacio, avisos), (self.mundo, {})):
            for pestana in avisos:
                with self.subTest(vacio=mundo is vacio, pestana=pestana):
                    self.lateral._elegir_pestana(pestana)
                    with mock.patch.object(
                        PanelLateral,
                        "_dibujar_aviso",
                        autospec=True,
                        side_effect=PanelLateral._dibujar_aviso,
                    ) as dibujar_aviso:
                        self.lateral._dibujar(
                            self.renderizador._pantalla, mundo._simulacion
                        )
                    textos = [
                        llamada.args[2] for llamada in dibujar_aviso.call_args_list
                    ]
                    self.assertEqual(textos, [esperados[pestana]] if esperados else [])

    def test_cambiar_de_pestana_vuelve_al_principio_de_la_lista(self) -> None:
        """Comprueba que la lista de la otra pestaña se ve desde su principio."""
        lateral = self.panel_con_lista_larga()
        lateral._desplazar(lateral._desplazamiento_maximo)
        self.assertGreater(lateral._desplazamiento, 0)

        plan = lateral._rectangulos_pestanas["Plan"].center
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, plan))

        self.assertEqual(lateral._desplazamiento, 0)


class TestListaDelPanel(EscenarioDePanelLateral):
    """La lista de una pestaña: pulsar una acción, la rueda y la barra."""

    def test_un_clic_en_una_accion_la_devuelve(self) -> None:
        """Comprueba que un clic izquierdo en una fila del plan devuelve su acción.

        Solo cuenta un clic izquierdo en una fila, con el panel abierto y la
        pestaña del plan elegida.
        """
        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        self.lateral._dibujar(self.renderizador._pantalla, self.simulacion)
        fila, accion = self.lateral._filas_plan[1]
        derecho = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, pos=fila.center, button=pygame.BUTTON_RIGHT
        )

        self.assertIs(
            self.lateral._accion_pulsada(
                evento_raton(pygame.MOUSEBUTTONDOWN, fila.center)
            ),
            accion,
        )
        self.assertIsNone(self.lateral._accion_pulsada(derecho))
        self.assertIsNone(self.lateral._accion_pulsada(self.clic_en(self.lateral)))

        objetivos = self.lateral._rectangulos_pestanas["Objetivos"].center
        self.lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, objetivos))
        self.assertIsNone(
            self.lateral._accion_pulsada(
                evento_raton(pygame.MOUSEBUTTONDOWN, fila.center)
            )
        )

        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        self.assertIsNone(
            self.lateral._accion_pulsada(
                evento_raton(pygame.MOUSEBUTTONDOWN, fila.center)
            )
        )

    def test_una_accion_fuera_de_la_zona_no_se_puede_pulsar(self) -> None:
        """Comprueba que no se pulsa una fila que el desplazamiento ha subido.

        La fila sigue ahí, encima de la zona de la lista, pero no se ve.
        """
        lateral = self.panel_con_lista_larga("Plan")
        lateral._desplazar(lateral._desplazamiento_maximo)
        lateral._dibujar(self.renderizador._pantalla, self.mundo_largo._simulacion)
        encima = (lateral._zona_lista.centerx, lateral._zona_lista.top - 1)
        self.assertTrue(
            any(fila.collidepoint(encima) for fila, _ in lateral._filas_plan)
        )

        self.assertIsNone(
            lateral._accion_pulsada(evento_raton(pygame.MOUSEBUTTONDOWN, encima))
        )

    def test_la_rueda_desplaza_la_lista(self) -> None:
        """Comprueba que la rueda del ratón desplaza la lista sin salirse de ella.

        La rueda solo desplaza la lista con el panel abierto y el ratón encima de
        ella.
        """
        lateral = self.panel_con_lista_larga()
        maximo = lateral._desplazamiento_maximo

        def rueda(unidades: int, posicion: tuple[int, int]) -> None:
            evento = pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=unidades)
            with mock.patch("pygame.mouse.get_pos", return_value=posicion):
                self.assertFalse(lateral._gestionar_evento(evento))

        dentro = lateral._zona_lista.center
        rueda(-1, dentro)
        self.assertEqual(
            lateral._desplazamiento, lateral._desplazamiento_por_unidad_rueda
        )
        rueda(-100, dentro)
        self.assertEqual(lateral._desplazamiento, maximo)
        rueda(100, dentro)
        self.assertEqual(lateral._desplazamiento, 0)

        # Fuera de la lista, o con el panel cerrado, la rueda no hace nada.
        rueda(-1, (0, 0))
        self.assertEqual(lateral._desplazamiento, 0)
        lateral._gestionar_evento(self.clic_en(lateral))
        rueda(-1, dentro)
        self.assertEqual(lateral._desplazamiento, 0)

    def test_un_clic_en_la_barra_salta_a_ese_punto(self) -> None:
        """Comprueba que un clic en la barra centra su mando en el punto pulsado.

        Un clic arriba del todo devuelve la lista a su principio, uno abajo del todo
        la lleva a su final y uno en medio la deja a la mitad.
        """
        lateral = self.panel_con_lista_larga()
        barra = lateral._barra_lista
        maximo = lateral._desplazamiento_maximo
        # El borde de abajo de un pygame.Rect queda fuera de él: el último píxel
        # de la barra está una fila más arriba.
        abajo = (barra.centerx, barra.bottom - 1)

        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, abajo))
        self.assertEqual(lateral._desplazamiento, maximo)
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONUP, abajo))
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, barra.midtop))
        self.assertEqual(lateral._desplazamiento, 0)
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONUP, barra.midtop))
        # Un clic se da en un píxel entero, así que el del centro de la barra puede
        # quedar medio píxel lejos de su centro real. Cada píxel que baja el mando
        # desplaza la lista maximo / recorrido píxeles, así que se admite un error de
        # ese tamaño.
        recorrido = barra.height - lateral._mando_lista.height
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, barra.center))
        self.assertAlmostEqual(
            lateral._desplazamiento, maximo / 2, delta=maximo / recorrido
        )

    def test_arrastrar_la_barra_desplaza_la_lista(self) -> None:
        """Comprueba que la lista sigue al ratón mientras se arrastra la barra.

        Al arrastrar, el ratón puede salirse de la barra: solo cuenta su altura.
        Al soltar el botón, la lista deja de seguirlo.
        """
        lateral = self.panel_con_lista_larga()
        barra = lateral._barra_lista

        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, barra.midtop))
        lateral._gestionar_evento(evento_raton(pygame.MOUSEMOTION, (0, barra.bottom)))
        self.assertEqual(lateral._desplazamiento, lateral._desplazamiento_maximo)

        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONUP, (0, barra.bottom)))
        lateral._gestionar_evento(evento_raton(pygame.MOUSEMOTION, barra.midtop))
        self.assertEqual(lateral._desplazamiento, lateral._desplazamiento_maximo)

    def test_si_la_lista_cabe_no_hay_barra(self) -> None:
        """Comprueba que, si la lista cabe, un clic donde iría la barra no hace nada."""
        self.lateral._gestionar_evento(self.clic_en(self.lateral))
        self.lateral._dibujar(self.renderizador._pantalla, self.simulacion)
        self.assertFalse(self.lateral._lista_desborda)

        barra = self.lateral._barra_lista
        self.lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONDOWN, barra.center)
        )

        self.assertFalse(self.lateral._arrastrando)
        self.assertEqual(self.lateral._desplazamiento, 0)

    def test_arrastrar_cuando_la_lista_deja_de_desbordar(self) -> None:
        """Comprueba que el arrastre no falla si la lista encoge hasta caber.

        Mientras se arrastra, el plan sigue avanzando, y la lista puede encoger:
        p. ej. un objetivo que se cumple pierde su línea de explicación. Aquí
        se simula poniendo su alto a mano.
        """
        lateral = self.panel_con_lista_larga()
        barra = lateral._barra_lista
        lateral._gestionar_evento(evento_raton(pygame.MOUSEBUTTONDOWN, barra.midtop))

        lateral._alto_lista = lateral._zona_lista.height
        lateral._gestionar_evento(evento_raton(pygame.MOUSEMOTION, (0, barra.bottom)))

        self.assertEqual(lateral._desplazamiento, 0)
