"""Pruebas de la ventana: ``simulacion_visual()`` con eventos programados.

Manejan la ventana como un usuario, con clics que llegan en fotogramas concretos,
y comprueban cómo salta la simulación al inicio de una acción.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING
from unittest import mock

import pygame

from regression.visualizacion.escenario_visual import (
    TAMANO_VENTANA,
    crear_mundo_completo,
    crear_mundo_con_dos_brazos,
    crear_mundo_de_entrega,
    evento_raton,
)
from simulador_pddl import (
    Mundo,
)
from simulador_pddl.visualizacion.panel_control import (
    PanelControl,
)
from simulador_pddl.visualizacion.panel_lateral import (
    PanelLateral,
)
from simulador_pddl.visualizacion.renderizador import Renderizador
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
)
from simulador_pddl.visualizacion.ventana import _saltar_a_accion

if TYPE_CHECKING:
    from collections.abc import Callable

    from simulador_pddl import Accion
    from simulador_pddl.simulacion import InformeVerificacion


class TestVentana(unittest.TestCase):
    """``simulacion_visual()`` como la usaría un usuario, con eventos programados."""

    def setUp(self) -> None:
        """Crea el mundo."""
        self.mundo = crear_mundo_completo()

    def ejecutar_ventana(
        self,
        fotogramas: int,
        eventos_en: dict[int, list[pygame.event.Event]] | None = None,
    ) -> InformeVerificacion:
        """Ejecuta ``simulacion_visual()`` durante un número de fotogramas, sin usuario.

        Se sustituyen los eventos y el reloj de pygame: cada fotograma recibe los
        eventos que se le dan, un evento ``QUIT`` cierra la ventana tras el último
        fotograma y cada fotograma cuenta como 0.25 segundos simulados, sin importar
        lo que tarde de verdad. Así la ejecución es rápida y da el mismo resultado en
        todas las máquinas.

        Args:
            fotogramas: Cuántos fotogramas pasan antes de que se cierre la ventana.
            eventos_en: Los eventos que recibe cada fotograma, con su índice
                (desde 0) como clave. Por defecto, ninguno.

        Returns:
            El ``InformeVerificacion`` que devuelve ``simulacion_visual()`` cuando
            se cierra la ventana.
        """
        eventos_en = eventos_en or {}
        eventos = [eventos_en.get(fotograma, []) for fotograma in range(fotogramas)]
        eventos.append([pygame.event.Event(pygame.QUIT)])
        reloj = mock.Mock()
        reloj.tick.return_value = 250

        with (
            mock.patch("pygame.event.get", side_effect=eventos),
            mock.patch("pygame.time.Clock", return_value=reloj),
        ):
            return self.mundo.simulacion_visual(*TAMANO_VENTANA)

    def clic(self, nombre_boton: str) -> pygame.event.Event:
        """Devuelve un clic izquierdo en el centro del botón ``nombre_boton``.

        La ventana crea su propio panel de control, al que la prueba no tiene
        acceso. Como los botones se colocan solo según el tamaño de la ventana,
        se construye otro panel del mismo tamaño para saber dónde estará el botón.
        """
        pygame.init()
        boton = getattr(PanelControl(*TAMANO_VENTANA), nombre_boton)
        return evento_raton(pygame.MOUSEBUTTONDOWN, boton._rectangulo.center)

    def test_nada_avanza_hasta_pulsar_reproducir(self) -> None:
        """Comprueba que el plan no avanza antes de pulsar reproducir."""
        informe = self.ejecutar_ventana(fotogramas=60)
        self.assertEqual(informe.veredicto, informe.INCOMPLETO)
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 0)

    def test_boton_reproducir_ejecuta_el_plan(self) -> None:
        """Comprueba que pulsar reproducir ejecuta el plan hasta el final."""
        informe = self.ejecutar_ventana(
            fotogramas=60, eventos_en={0: [self.clic("_boton_reproducir")]}
        )
        self.assertEqual(informe.veredicto, informe.VALIDO)

    def test_boton_pausar_detiene_el_plan(self) -> None:
        """Comprueba que el botón de pausar detiene el plan donde estaba."""
        informe = self.ejecutar_ventana(
            fotogramas=60,
            eventos_en={
                0: [self.clic("_boton_reproducir")],
                8: [self.clic("_boton_pausar")],
            },
        )
        self.assertEqual(informe.veredicto, informe.INCOMPLETO)
        # Se ejecutaron los fotogramas 0 a 7, a 0.25 segundos cada uno.
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 2.0)

    def test_boton_reiniciar_vuelve_al_principio(self) -> None:
        """Comprueba que pulsar reiniciar vuelve al instante 0, en pausa."""
        self.ejecutar_ventana(
            fotogramas=60,
            eventos_en={
                0: [self.clic("_boton_reproducir")],
                8: [self.clic("_boton_reiniciar")],
            },
        )
        # Los fotogramas siguientes no avanzan el plan, así que ha quedado en pausa.
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 0)

    def test_pulsar_una_accion_del_plan_salta_a_su_inicio(self) -> None:
        """Comprueba que la ventana salta al inicio de la acción pulsada, en pausa.

        Saber dónde queda cada fila exigiría dibujar el panel, así que se sustituye
        ``_accion_pulsada()``: devuelve la acción solo para un evento concreto, que
        llega cuando el plan ya ha pasado de ella.
        """
        accion = self.mundo._simulacion._acciones[2]
        pulsar_accion = pygame.event.Event(pygame.USEREVENT)

        def accion_pulsada(
            _panel: PanelLateral, evento: pygame.event.Event
        ) -> Accion | None:
            return accion if evento is pulsar_accion else None

        with mock.patch.object(
            PanelLateral, "_accion_pulsada", autospec=True, side_effect=accion_pulsada
        ):
            self.ejecutar_ventana(
                fotogramas=30,
                eventos_en={
                    0: [self.clic("_boton_reproducir")],
                    20: [pulsar_accion],
                },
            )

        # Los fotogramas siguientes no avanzan el plan, así que ha quedado en pausa.
        simulacion = self.mundo._simulacion
        self.assertEqual(simulacion._tiempo_simulacion, accion.inicio_sim)
        self.assertTrue(accion.iniciada)
        self.assertFalse(accion.terminada)

    def test_ventana_cerrada_antes_de_tiempo_es_incompleto(self) -> None:
        """Comprueba que cerrar la ventana antes de tiempo da ``"INCOMPLETO"``."""
        informe = self.ejecutar_ventana(
            fotogramas=4, eventos_en={0: [self.clic("_boton_reproducir")]}
        )
        self.assertEqual(informe.veredicto, informe.INCOMPLETO)

    def test_la_ventana_reserva_para_el_panel_lo_que_ocupa(self) -> None:
        """Comprueba que se reserva el alto del panel al abrir y al redimensionar.

        ``simulacion_visual()`` tiene que avisar al renderizador al crear el panel
        y cada vez que el panel se vuelve a colocar tras un cambio de tamaño.
        """
        pygame.init()
        alto_panel = PanelControl(*TAMANO_VENTANA)._alto_panel
        cambio_tamano = pygame.event.Event(
            pygame.VIDEORESIZE, w=TAMANO_VENTANA[0], h=TAMANO_VENTANA[1]
        )

        with mock.patch.object(
            Renderizador,
            "_reservar_panel_control",
            autospec=True,
            side_effect=Renderizador._reservar_panel_control,
        ) as reservar_panel:
            self.ejecutar_ventana(3, {1: [cambio_tamano]})

        self.assertEqual(reservar_panel.call_count, 2)
        for llamada in reservar_panel.call_args_list:
            self.assertEqual(llamada.args[1], alto_panel)

    def test_el_boton_del_panel_lateral_le_reserva_su_ancho(self) -> None:
        """Comprueba que abrir y cerrar el panel lateral cambia el ancho del mundo.

        Al crear la ventana, el panel está cerrado y solo se reserva la esquina de
        su botón. Cada clic en el botón vuelve a avisar al renderizador.
        """
        pygame.init()
        alto_panel = PanelControl(*TAMANO_VENTANA)._alto_panel
        lateral = PanelLateral(*TAMANO_VENTANA, alto_panel)
        clic = evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)

        with mock.patch.object(
            Renderizador,
            "_reservar_panel_lateral",
            autospec=True,
            side_effect=Renderizador._reservar_panel_lateral,
        ) as reservar_panel_lateral:
            self.ejecutar_ventana(3, {0: [clic], 1: [clic]})

        llamadas = [
            llamada.args[1:] for llamada in reservar_panel_lateral.call_args_list
        ]
        cerrado = (0, lateral._ancho_esquina)
        abierto = (lateral._rectangulo.width, 0)
        self.assertEqual(llamadas, [cerrado, abierto, cerrado])

    def test_al_redimensionar_el_panel_lateral_sigue_abierto(self) -> None:
        """Comprueba que un cambio de tamaño conserva el panel lateral abierto.

        Después del cambio de tamaño, la ventana tiene que volver a reservar el
        ancho del panel abierto, no solo la esquina de su botón. Con el controlador
        ``"dummy"`` la ventana no cambia de tamaño de verdad, como en
        ``test_la_ventana_reserva_para_el_panel_lo_que_ocupa``, pero se recorre el
        mismo código.
        """
        pygame.init()
        alto_panel = PanelControl(*TAMANO_VENTANA)._alto_panel
        lateral = PanelLateral(*TAMANO_VENTANA, alto_panel)
        clic = evento_raton(pygame.MOUSEBUTTONDOWN, lateral._boton._rectangulo.center)
        cambio_tamano = pygame.event.Event(
            pygame.VIDEORESIZE, w=TAMANO_VENTANA[0], h=TAMANO_VENTANA[1]
        )

        with mock.patch.object(
            Renderizador,
            "_reservar_panel_lateral",
            autospec=True,
            side_effect=Renderizador._reservar_panel_lateral,
        ) as reservar_panel_lateral:
            self.ejecutar_ventana(3, {0: [clic], 1: [cambio_tamano]})

        llamadas = [
            llamada.args[1:] for llamada in reservar_panel_lateral.call_args_list
        ]
        cerrado = (0, lateral._ancho_esquina)
        abierto = (lateral._rectangulo.width, 0)
        self.assertEqual(llamadas, [cerrado, abierto, abierto])

    def test_la_ayuda_se_dibuja_encima_del_boton_del_panel(self) -> None:
        """Comprueba que la ayuda emergente es lo último que se dibuja.

        La ayuda nunca sale de la zona del mundo, así que no puede quedar encima
        del panel de control ni del panel lateral abierto. Con el panel cerrado,
        en cambio, su botón está dentro de esa zona, en la esquina superior
        derecha, y taparía la ayuda si esta se dibujara antes.
        """
        orden: list[str] = []

        def anotar(nombre: str, metodo: Callable[..., None]) -> Callable[..., None]:
            def anotado(*args: object) -> None:
                orden.append(nombre)
                metodo(*args)

            return anotado

        with (
            mock.patch.object(
                Renderizador, "_dibujar", anotar("mundo", Renderizador._dibujar)
            ),
            mock.patch.object(
                PanelControl, "_dibujar", anotar("control", PanelControl._dibujar)
            ),
            mock.patch.object(
                PanelLateral, "_dibujar", anotar("lateral", PanelLateral._dibujar)
            ),
            mock.patch.object(
                Renderizador,
                "_dibujar_ayuda",
                anotar("ayuda", Renderizador._dibujar_ayuda),
            ),
        ):
            self.ejecutar_ventana(2)

        self.assertEqual(orden, ["mundo", "control", "lateral", "ayuda"] * 2)

    def test_pygame_se_apaga_aunque_falle_la_creacion_de_un_panel(self) -> None:
        """Comprueba que la ventana apaga pygame aunque falle antes del bucle.

        Si la construcción del panel de control lanza una excepción, la excepción
        llega a quien llamó a ``simulacion_visual()``, pero pygame queda apagado,
        porque la ventana lo arranca y lo apaga ella misma.
        """
        with (
            mock.patch(
                "simulador_pddl.visualizacion.ventana.PanelControl",
                side_effect=RuntimeError("fallo al crear el panel"),
            ),
            self.assertRaises(RuntimeError),
        ):
            self.mundo.simulacion_visual()

        self.assertFalse(pygame.get_init())


class TestSaltarAUnaAccion(unittest.TestCase):
    """Pulsar una acción de la lista lleva la simulación a su inicio."""

    def test_salta_a_una_accion_anterior(self) -> None:
        """Comprueba que la acción queda recién empezada, con lo anterior aplicado."""
        mundo = crear_mundo_de_entrega()
        simulacion = mundo._simulacion
        coger, mover, entregar = simulacion._acciones
        mundo.avanzar_hasta(math.inf)

        _saltar_a_accion(simulacion, mover)

        self.assertEqual(simulacion._tiempo_simulacion, mover.inicio_sim)
        self.assertTrue(coger.terminada)
        self.assertTrue(mover.iniciada)
        self.assertFalse(mover.terminada)
        self.assertFalse(entregar.iniciada)

    def test_salta_tambien_a_una_accion_posterior(self) -> None:
        """Comprueba que se salta también hacia delante."""
        mundo = crear_mundo_de_entrega()
        simulacion = mundo._simulacion
        entregar = simulacion._acciones[2]

        _saltar_a_accion(simulacion, entregar)

        self.assertEqual(simulacion._tiempo_simulacion, entregar.inicio_sim)
        self.assertTrue(entregar.iniciada)

    def test_si_falla_una_accion_anterior_se_detiene_en_ella(self) -> None:
        """Comprueba que el salto se para en el error y que otro salto lo deshace."""
        mundo = crear_mundo_con_dos_brazos()
        simulacion = mundo._simulacion
        coger, entregar, mover = simulacion._acciones

        _saltar_a_accion(simulacion, mover)
        self.assertEqual(simulacion._tiempo_simulacion, entregar.inicio_sim)
        self.assertIs(simulacion._accion_fallida, entregar)
        self.assertFalse(mover.iniciada)

        _saltar_a_accion(simulacion, coger)
        self.assertEqual(simulacion._tiempo_simulacion, 0)
        self.assertFalse(simulacion._tiene_error)
        self.assertTrue(coger.iniciada)


class TestDocumentacionDeLaVentana(unittest.TestCase):
    """El docstring de ``Mundo.simulacion_visual()`` da los tamaños de la ventana."""

    def test_el_docstring_da_los_tamanos_de_la_ventana(self) -> None:
        """Comprueba que el docstring da los cuatro tamaños de la ventana.

        El docstring escribe los valores, porque las constantes son privadas. Si
        cambia una de ellas, esta prueba falla hasta que se cambie también el
        docstring.
        """
        # Los espacios se unifican, para que la prueba no dependa de dónde se
        # parten las líneas del docstring.
        documentacion = " ".join((Mundo.simulacion_visual.__doc__ or "").split())
        frases = (
            f"usa {_ANCHO_POR_DEFECTO}. Un ancho menor que {_ANCHO_MINIMO} se sube",
            f"usa {_ALTO_POR_DEFECTO}. Un alto menor que {_ALTO_MINIMO} se sube",
        )
        for frase in frases:
            with self.subTest(frase=frase):
                self.assertIn(frase, documentacion)
