"""Pruebas de la ventana: ``simulacion_visual()`` con eventos programados.

Manejan la ventana como un usuario, con clics y cambios de tamaño que llegan
en fotogramas concretos, y miran cómo quedan el plan y los paneles al cerrarla.
"""

from __future__ import annotations

import math
import unittest
from typing import TYPE_CHECKING, Any
from unittest import mock

import pygame

from regression.visualizacion.escenario_visual import (
    OTRO_TAMANO,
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

    from simulador_pddl.simulacion import InformeVerificacion


class EscenarioDeVentana(unittest.TestCase):
    """Una ventana que se maneja con eventos programados, sin usuario.

    Attributes:
        mundo: El mundo que muestra la ventana: el completo, salvo que la prueba
            ponga otro.
        control: Un panel de control del tamaño de la ventana. La ventana crea
            el suyo, pero coloca sus botones igual: sirve para saber dónde pulsar.
        lateral: Un panel lateral del tamaño de la ventana, con el mismo fin.
        renderizador_ventana: El renderizador que creó la ventana, para mirar cómo
            ha quedado al cerrarla.
        control_ventana: El panel de control que creó la ventana.
        lateral_ventana: El panel lateral que creó la ventana.
        reloj: El reloj de la ventana, sustituido por un doble.
    """

    # Los segundos que dura cada fotograma, según el reloj de las pruebas.
    SEGUNDOS_POR_FOTOGRAMA = 0.25

    def setUp(self) -> None:
        """Crea el mundo y dos paneles iguales que los de la ventana."""
        pygame.init()
        self.addCleanup(pygame.quit)
        self.mundo = crear_mundo_completo()
        self.control = PanelControl(*TAMANO_VENTANA)
        self.lateral = PanelLateral(*TAMANO_VENTANA, self.control._alto_panel)
        self.renderizador_ventana: Renderizador
        self.control_ventana: PanelControl
        self.lateral_ventana: PanelLateral
        self.reloj = mock.Mock()
        self.reloj.tick.return_value = 1000 * self.SEGUNDOS_POR_FOTOGRAMA

    def ejecutar_ventana(
        self,
        fotogramas: int,
        eventos_en: dict[int, list[pygame.event.Event]] | None = None,
        **argumentos: Any,
    ) -> InformeVerificacion:
        """Ejecuta ``simulacion_visual()`` durante un número de fotogramas, sin usuario.

        Se sustituyen los eventos y el reloj de pygame: cada fotograma recibe los
        eventos que se le dan, un evento ``QUIT`` cierra la ventana tras el último
        fotograma y cada fotograma cuenta como 0.25 segundos, sin importar lo que
        tarde de verdad. Así la ejecución es rápida y da el mismo resultado en
        todas las máquinas. Antes de entregar un cambio de tamaño, se cambia el
        tamaño de la pantalla, como hace el sistema cuando el usuario estira la
        ventana.

        Args:
            fotogramas: Cuántos fotogramas pasan antes de que se cierre la ventana.
            eventos_en: Los eventos que recibe cada fotograma, con su índice
                (desde 0) como clave. Por defecto, ninguno.
            **argumentos: Los argumentos de ``simulacion_visual()``. Si no se dan
                ``ancho`` y ``alto``, la ventana tiene su tamaño por defecto.

        Returns:
            El ``InformeVerificacion`` que devuelve ``simulacion_visual()`` cuando
            se cierra la ventana.
        """
        eventos_en = eventos_en or {}
        eventos = [eventos_en.get(fotograma, []) for fotograma in range(fotogramas)]
        eventos.append([pygame.event.Event(pygame.QUIT)])
        pendientes = iter(eventos)

        def entregar_eventos() -> list[pygame.event.Event]:
            del_fotograma = next(pendientes)
            for evento in del_fotograma:
                if evento.type == pygame.VIDEORESIZE:
                    pygame.display.set_mode((evento.w, evento.h), pygame.RESIZABLE)
            return del_fotograma

        def crear_renderizador(**kwargs: Any) -> Renderizador:
            self.renderizador_ventana = Renderizador(**kwargs)
            return self.renderizador_ventana

        def crear_control(*args: int) -> PanelControl:
            self.control_ventana = PanelControl(*args)
            return self.control_ventana

        def crear_lateral(*args: int) -> PanelLateral:
            self.lateral_ventana = PanelLateral(*args)
            return self.lateral_ventana

        ventana = "simulador_pddl.visualizacion.ventana"
        ancho, alto = TAMANO_VENTANA
        with (
            mock.patch("pygame.event.get", side_effect=entregar_eventos),
            mock.patch("pygame.time.Clock", return_value=self.reloj),
            mock.patch(f"{ventana}.Renderizador", side_effect=crear_renderizador),
            mock.patch(f"{ventana}.PanelControl", side_effect=crear_control),
            mock.patch(f"{ventana}.PanelLateral", side_effect=crear_lateral),
        ):
            return self.mundo.simulacion_visual(
                **{"ancho": ancho, "alto": alto, **argumentos}
            )

    def clic_en_boton(self, nombre_boton: str) -> pygame.event.Event:
        """Devuelve un clic izquierdo en el centro del botón ``nombre_boton``."""
        boton = getattr(self.control, nombre_boton)
        return evento_raton(pygame.MOUSEBUTTONDOWN, boton._rectangulo.center)

    def clic_en_boton_del_panel_lateral(self) -> pygame.event.Event:
        """Devuelve un clic izquierdo en el botón que abre y cierra el panel lateral."""
        return evento_raton(
            pygame.MOUSEBUTTONDOWN, self.lateral._boton._rectangulo.center
        )

    def cambio_de_tamano(self, ancho: int, alto: int) -> pygame.event.Event:
        """Devuelve el evento de que la ventana mide ahora ``ancho`` por ``alto``."""
        return pygame.event.Event(pygame.VIDEORESIZE, w=ancho, h=alto)


class TestReproduccionEnLaVentana(EscenarioDeVentana):
    """Los botones y el deslizador de la ventana hacen avanzar el plan o lo detienen."""

    def test_al_abrir_la_ventana_el_plan_no_avanza(self) -> None:
        """Comprueba que el plan sigue en el instante 0 si no se pulsa reproducir."""
        informe = self.ejecutar_ventana(fotogramas=60)

        self.assertEqual(informe.veredicto, informe.INCOMPLETO)
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 0)

    def test_al_pulsar_reproducir_el_plan_se_ejecuta_hasta_el_final(self) -> None:
        """Comprueba el veredicto de un plan válido reproducido entero."""
        informe = self.ejecutar_ventana(
            fotogramas=60, eventos_en={0: [self.clic_en_boton("_boton_reproducir")]}
        )

        self.assertEqual(informe.veredicto, informe.VALIDO)

    def test_al_pulsar_pausar_el_plan_se_detiene_donde_estaba(self) -> None:
        """Comprueba que los fotogramas posteriores a la pausa no avanzan el plan."""
        informe = self.ejecutar_ventana(
            fotogramas=60,
            eventos_en={
                0: [self.clic_en_boton("_boton_reproducir")],
                8: [self.clic_en_boton("_boton_pausar")],
            },
        )

        self.assertEqual(informe.veredicto, informe.INCOMPLETO)
        # Se ejecutaron los fotogramas 0 a 7, a 0.25 segundos cada uno.
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 2.0)

    def test_al_pulsar_reiniciar_el_plan_vuelve_al_principio_en_pausa(self) -> None:
        """Comprueba que el plan vuelve al instante 0 y se queda en él."""
        self.ejecutar_ventana(
            fotogramas=60,
            eventos_en={
                0: [self.clic_en_boton("_boton_reproducir")],
                8: [self.clic_en_boton("_boton_reiniciar")],
            },
        )

        # Los fotogramas siguientes no avanzan el plan, así que ha quedado en pausa.
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 0)

    def test_el_deslizador_cambia_lo_que_avanza_el_plan_en_cada_fotograma(
        self,
    ) -> None:
        """Comprueba que a velocidad 2x el plan avanza el doble del tiempo real.

        El clic cae en la cuarta de las siete marcas del deslizador, la de 2x.
        """
        deslizador = self.control._deslizador
        marca_2x = (
            round(deslizador._x + 3 * deslizador._ancho_tramo),
            deslizador._y,
        )
        clic_en_2x = evento_raton(pygame.MOUSEBUTTONDOWN, marca_2x)

        self.ejecutar_ventana(
            fotogramas=4,
            eventos_en={0: [clic_en_2x, self.clic_en_boton("_boton_reproducir")]},
        )

        tiempo_real = 4 * self.SEGUNDOS_POR_FOTOGRAMA
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, 2 * tiempo_real)

    def test_al_cerrar_la_ventana_antes_del_final_el_plan_queda_incompleto(
        self,
    ) -> None:
        """Comprueba el veredicto de un plan que se estaba reproduciendo."""
        informe = self.ejecutar_ventana(
            fotogramas=4, eventos_en={0: [self.clic_en_boton("_boton_reproducir")]}
        )

        self.assertEqual(informe.veredicto, informe.INCOMPLETO)

    def test_cuando_el_plan_termina_deja_de_reproducirse(self) -> None:
        """Comprueba que la ventana queda en pausa y con reproducir desactivado."""
        self.ejecutar_ventana(
            fotogramas=60, eventos_en={0: [self.clic_en_boton("_boton_reproducir")]}
        )

        self.assertFalse(self.control_ventana._reproduciendo)
        self.assertFalse(self.control_ventana._boton_reproducir._activado)

    def test_cuando_falla_una_accion_deja_de_reproducirse(self) -> None:
        """Comprueba que la ventana queda en pausa y con reproducir desactivado.

        En el plan de los dos brazos, la entrega falla en t=1.
        """
        self.mundo = crear_mundo_con_dos_brazos()

        informe = self.ejecutar_ventana(
            fotogramas=20, eventos_en={0: [self.clic_en_boton("_boton_reproducir")]}
        )

        self.assertEqual(informe.veredicto, informe.NO_EJECUTABLE)
        self.assertFalse(self.control_ventana._reproduciendo)
        self.assertFalse(self.control_ventana._boton_reproducir._activado)

    def test_con_el_plan_ya_ejecutado_la_ventana_lo_muestra_terminado(self) -> None:
        """Comprueba que la ventana no vuelve a empezar un plan que ya ha terminado.

        El plan se ejecuta antes de abrir la ventana. Reproducir está desactivado,
        así que pulsarlo no hace nada.
        """
        self.mundo.verificar()
        final = self.mundo._simulacion._tiempo_simulacion

        informe = self.ejecutar_ventana(
            fotogramas=4, eventos_en={0: [self.clic_en_boton("_boton_reproducir")]}
        )

        self.assertEqual(informe.veredicto, informe.VALIDO)
        self.assertEqual(self.mundo._simulacion._tiempo_simulacion, final)
        self.assertFalse(self.control_ventana._boton_reproducir._activado)


class TestSaltoAUnaAccion(EscenarioDeVentana):
    """Pulsar una acción de la lista del plan lleva la simulación a su inicio."""

    def test_un_clic_en_una_fila_del_plan_salta_a_su_accion_en_pausa(self) -> None:
        """Comprueba que la ventana vuelve al inicio de la tercera acción y se para.

        El clic llega en el fotograma 20, con el plan en t=5 y reproduciéndose.
        Para saber dónde está entonces la fila, se dibuja el panel de las pruebas
        con otro mundo igual, llevado a ese instante.
        """
        gemelo = crear_mundo_completo()
        gemelo.avanzar_hasta(20 * self.SEGUNDOS_POR_FOTOGRAMA)
        self.lateral._gestionar_evento(self.clic_en_boton_del_panel_lateral())
        self.lateral._dibujar(pygame.Surface(TAMANO_VENTANA), gemelo._simulacion)
        fila, _ = self.lateral._filas_plan[2]
        accion = self.mundo._simulacion._acciones[2]

        self.ejecutar_ventana(
            fotogramas=30,
            eventos_en={
                0: [
                    self.clic_en_boton_del_panel_lateral(),
                    self.clic_en_boton("_boton_reproducir"),
                ],
                20: [evento_raton(pygame.MOUSEBUTTONDOWN, fila.center)],
            },
        )

        # Los fotogramas siguientes no avanzan el plan, así que ha quedado en pausa.
        simulacion = self.mundo._simulacion
        self.assertEqual(simulacion._tiempo_simulacion, accion.inicio_sim)
        self.assertTrue(accion.iniciada)
        self.assertFalse(accion.terminada)

    def test_un_salto_a_una_accion_anterior_la_deja_recien_empezada(self) -> None:
        """Comprueba que lo anterior a la acción está aplicado, y lo posterior, no."""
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

    def test_un_salto_a_una_accion_posterior_avanza_hasta_ella(self) -> None:
        """Comprueba que se salta también hacia delante."""
        mundo = crear_mundo_de_entrega()
        simulacion = mundo._simulacion
        entregar = simulacion._acciones[2]

        _saltar_a_accion(simulacion, entregar)

        self.assertEqual(simulacion._tiempo_simulacion, entregar.inicio_sim)
        self.assertTrue(entregar.iniciada)

    def test_si_falla_una_accion_anterior_el_salto_se_detiene_en_ella(self) -> None:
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


class TestTamanoDeLaVentana(EscenarioDeVentana):
    """El tamaño de la ventana y el sitio que el mundo deja a los dos paneles."""

    def test_la_ventana_se_abre_con_el_tamano_pedido(self) -> None:
        """Comprueba que ``ancho`` y ``alto`` llegan a la ventana y a sus paneles."""
        ancho, alto = OTRO_TAMANO

        self.ejecutar_ventana(1, ancho=ancho, alto=alto)

        renderizador, control = self.renderizador_ventana, self.control_ventana
        self.assertEqual((renderizador._ancho, renderizador._alto), OTRO_TAMANO)
        self.assertEqual((control._ancho, control._alto), OTRO_TAMANO)
        self.assertEqual(self.lateral_ventana._rectangulo.right, ancho)

    def test_la_ventana_se_abre_con_el_titulo_pedido(self) -> None:
        """Comprueba que ``titulo`` es el título que se pone a la ventana."""
        with mock.patch("pygame.display.set_caption") as poner_titulo:
            self.ejecutar_ventana(1, titulo="Plan de prueba")

        poner_titulo.assert_called_once_with("Plan de prueba")

    def test_la_ventana_dibuja_los_fotogramas_por_segundo_pedidos(self) -> None:
        """Comprueba que ``fps`` es el límite que se da al reloj en cada fotograma."""
        self.ejecutar_ventana(3, fps=30)

        self.assertEqual(self.reloj.tick.call_args_list, [mock.call(30)] * 3)

    def test_al_abrir_la_ventana_el_mundo_deja_sitio_al_panel_de_control(self) -> None:
        """Comprueba que el renderizador reserva el alto que tiene el panel.

        La ventana es la más pequeña, donde el panel no mide lo que el
        renderizador supone antes de que se lo digan.
        """
        self.ejecutar_ventana(1, ancho=_ANCHO_MINIMO, alto=_ALTO_MINIMO)

        self.assertEqual(
            self.renderizador_ventana._alto_panel_control,
            self.control_ventana._alto_panel,
        )

    def test_al_abrir_la_ventana_el_mundo_deja_sitio_al_boton_del_panel_lateral(
        self,
    ) -> None:
        """Comprueba que, con el panel cerrado, solo se reserva la esquina del botón."""
        self.ejecutar_ventana(1)

        renderizador = self.renderizador_ventana
        self.assertEqual(renderizador._ancho_panel_lateral, 0)
        self.assertEqual(renderizador._ancho_esquina, self.lateral._ancho_esquina)

    def test_al_abrir_el_panel_lateral_el_mundo_le_deja_su_ancho(self) -> None:
        """Comprueba que el renderizador reserva el ancho del panel, y no la esquina."""
        self.ejecutar_ventana(2, {0: [self.clic_en_boton_del_panel_lateral()]})

        renderizador = self.renderizador_ventana
        self.assertEqual(
            renderizador._ancho_panel_lateral, self.lateral._rectangulo.width
        )
        self.assertEqual(renderizador._ancho_esquina, 0)

    def test_al_cerrar_el_panel_lateral_el_mundo_recupera_su_ancho(self) -> None:
        """Comprueba que el renderizador vuelve a reservar solo la esquina del botón."""
        clic = self.clic_en_boton_del_panel_lateral()

        self.ejecutar_ventana(3, {0: [clic], 1: [clic]})

        renderizador = self.renderizador_ventana
        self.assertEqual(renderizador._ancho_panel_lateral, 0)
        self.assertEqual(renderizador._ancho_esquina, self.lateral._ancho_esquina)

    def test_al_cambiar_de_tamano_los_dos_paneles_se_recolocan(self) -> None:
        """Comprueba que los paneles pasan a medir lo que la ventana nueva."""
        ancho, alto = OTRO_TAMANO

        self.ejecutar_ventana(2, {0: [self.cambio_de_tamano(ancho, alto)]})

        control, lateral = self.control_ventana, self.lateral_ventana
        self.assertEqual((control._ancho, control._alto), (ancho, alto))
        self.assertEqual(lateral._rectangulo.right, ancho)
        self.assertEqual(lateral._rectangulo.bottom, alto - control._alto_panel)

    def test_al_cambiar_de_tamano_el_mundo_deja_a_los_paneles_su_sitio_nuevo(
        self,
    ) -> None:
        """Comprueba que el renderizador reserva lo que miden los paneles recolocados.

        El panel lateral está abierto, así que se reserva su ancho.
        """
        eventos = {
            0: [self.clic_en_boton_del_panel_lateral()],
            1: [self.cambio_de_tamano(*OTRO_TAMANO)],
        }

        self.ejecutar_ventana(3, eventos)

        renderizador = self.renderizador_ventana
        self.assertEqual(
            renderizador._alto_panel_control, self.control_ventana._alto_panel
        )
        self.assertEqual(
            renderizador._ancho_panel_lateral,
            self.lateral_ventana._rectangulo.width,
        )
        self.assertEqual(renderizador._ancho_esquina, 0)

    def test_al_cambiar_de_tamano_el_panel_lateral_sigue_abierto(self) -> None:
        """Comprueba que un cambio de tamaño no cierra el panel lateral."""
        eventos = {
            0: [self.clic_en_boton_del_panel_lateral()],
            1: [self.cambio_de_tamano(*OTRO_TAMANO)],
        }

        self.ejecutar_ventana(3, eventos)

        self.assertTrue(self.lateral_ventana._abierto)

    def test_al_cambiar_de_tamano_el_panel_cerrado_solo_ocupa_su_esquina(self) -> None:
        """Comprueba que el panel cerrado sigue sin quitar ancho al mundo.

        El renderizador reserva la esquina del botón, que cambia con la ventana.
        """
        self.ejecutar_ventana(2, {0: [self.cambio_de_tamano(*OTRO_TAMANO)]})

        renderizador = self.renderizador_ventana
        self.assertEqual(renderizador._ancho_panel_lateral, 0)
        self.assertEqual(
            renderizador._ancho_esquina, self.lateral_ventana._ancho_esquina
        )


class TestDibujoYCierreDeLaVentana(EscenarioDeVentana):
    """Lo que la ventana dibuja en cada fotograma y cómo deja pygame al cerrarse."""

    def test_la_ayuda_se_dibuja_encima_del_boton_del_panel(self) -> None:
        """Comprueba que la ayuda emergente es lo último que se dibuja.

        La ayuda nunca sale de la zona del mundo, así que no puede quedar encima
        del panel de control ni del panel lateral abierto. Con el panel cerrado,
        en cambio, su botón está dentro de esa zona, en la esquina superior
        derecha, y taparía la ayuda si se dibujara después de ella.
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

    def test_cada_fotograma_se_muestra_en_la_pantalla(self) -> None:
        """Comprueba que lo dibujado se pasa a la pantalla una vez por fotograma."""
        with mock.patch("pygame.display.flip") as mostrar:
            self.ejecutar_ventana(3)

        self.assertEqual(mostrar.call_count, 3)

    def test_al_cerrar_la_ventana_pygame_queda_apagado(self) -> None:
        """Comprueba que la ventana apaga pygame, que arrancó ella misma."""
        self.ejecutar_ventana(1)

        self.assertFalse(pygame.get_init())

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
