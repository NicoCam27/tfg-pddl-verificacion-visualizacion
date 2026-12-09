"""Pruebas del ``PanelLateral``: lo que muestra y cómo se maneja con el ratón."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from bateria.apoyo.contenidos_y_localizaciones import (
    COMIDA,
    DEPOSITO,
    LOCALIZACION1,
)
from bateria.visualizacion.escenario_visual import (
    OTRO_TAMANO,
    TAMANO_VENTANA,
    EscenarioDePanelLateral,
    crear_mundo_completo,
    crear_mundo_con_dos_brazos,
    crear_mundo_de_entrega,
    evento_raton,
)
from simulador_pddl import Contenido, Dron, Mover, Mundo, Persona, PersonaTieneContenido
from simulador_pddl.visualizacion.colores import (
    _COLOR_AVISO,
    _COLOR_CAJA,
    _COLOR_CAJA_ENTREGADA,
    _COLOR_DRON,
    _COLOR_EXITO,
    _COLOR_FALLO,
    _COLOR_NEUTRO,
    _COLOR_PENDIENTE,
    _COLOR_PERSONA,
    _COLOR_PERSONA_NECESIDADES_CUBIERTAS,
    _COLOR_TRANSPORTADOR,
)
from simulador_pddl.visualizacion.panel_lateral import (
    _COLOR_FILA_BAJO_RATON,
    _COLOR_PESTANA,
    _COLOR_PESTANA_ELEGIDA,
    PanelLateral,
)
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
)

if TYPE_CHECKING:
    from bateria.visualizacion.escenario_visual import DibujoDelPanelLateral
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


def crear_mundo_largo(filas: int = 20) -> Mundo:
    """Crea un mundo cuyas tres listas tienen al menos ``filas`` filas.

    Un dron va y viene entre dos localizaciones ``filas`` veces, de segundo en
    segundo, y hay ``filas`` personas que necesitan comida, cada una con su
    objetivo. Con 20 filas, ninguna de las tres listas cabe en el panel.
    """
    dron = Dron("dron1", DEPOSITO, [])
    personas = [
        Persona(f"persona{numero}", DEPOSITO, COMIDA) for numero in range(1, filas + 1)
    ]
    acciones: list[Accion] = []
    for inicio in range(filas):
        origen, destino = DEPOSITO, LOCALIZACION1
        if inicio % 2 == 1:
            origen, destino = LOCALIZACION1, DEPOSITO
        acciones.append(Mover(dron, origen, destino, inicio, 1))
    return Mundo(
        acciones=acciones,
        localizaciones=[DEPOSITO, LOCALIZACION1],
        drones=[dron],
        cajas=[],
        personas=personas,
        contenidos=[COMIDA],
        objetivos=[PersonaTieneContenido(persona, COMIDA) for persona in personas],
    )


class TestAbrirYCerrarElPanelLateral(EscenarioDePanelLateral):
    """El botón que abre y cierra el panel, y el sitio que el panel ocupa.

    La ventana pregunta al panel cuánto ancho ocupa (``_ancho_ocupado``) y
    cuánto ocupa su botón sobre el mundo (``_ancho_esquina``), y se lo reserva.
    """

    def test_el_panel_empieza_cerrado_y_solo_se_dibuja_su_boton(self) -> None:
        """Comprueba que al principio solo hay un botón que dice "Mostrar panel"."""
        dibujo = self.dibujar_panel()

        etiqueta, boton = dibujo.boton()
        self.assertEqual(etiqueta, "Mostrar panel")
        self.assertFalse(dibujo.esta_abierto())
        self.assertEqual([rectangulo for _, rectangulo in dibujo.rectangulos], [boton])
        self.assertEqual(len(dibujo.textos), 1)

    def test_el_boton_esta_en_la_esquina_superior_derecha_de_la_ventana(self) -> None:
        """Comprueba dónde se dibuja el botón, que no se mueve al abrir el panel."""
        _, cerrado = self.dibujar_panel().boton()
        self.pulsar_boton_del_panel()
        _, abierto = self.dibujar_panel().boton()

        # Entre el botón y los bordes de la ventana queda el mismo margen.
        margen = cerrado.top
        self.assertGreater(margen, 0)
        self.assertEqual(cerrado.right, self.ancho - margen)
        self.assertEqual(abierto, cerrado)

    def test_un_clic_en_el_boton_abre_el_panel(self) -> None:
        """Comprueba que tras el clic se dibuja el panel y el botón dice "Ocultar"."""
        self.pulsar_boton_del_panel()

        dibujo = self.dibujar_panel()
        etiqueta, _ = dibujo.boton()
        self.assertTrue(dibujo.esta_abierto())
        self.assertEqual(etiqueta, "Ocultar panel")

    def test_otro_clic_en_el_boton_cierra_el_panel(self) -> None:
        """Comprueba que el panel abierto se cierra y el botón vuelve a "Mostrar"."""
        self.pulsar_boton_del_panel()

        self.pulsar_boton_del_panel()

        dibujo = self.dibujar_panel()
        etiqueta, _ = dibujo.boton()
        self.assertFalse(dibujo.esta_abierto())
        self.assertEqual(etiqueta, "Mostrar panel")

    def test_el_panel_avisa_a_la_ventana_cuando_se_abre_o_se_cierra(self) -> None:
        """Comprueba que el clic en el botón devuelve ``True`` las dos veces.

        Es cuando cambia el ancho que el panel ocupa, y la ventana tiene que
        recolocar el mundo.
        """
        self.assertTrue(self.pulsar_boton_del_panel())
        self.assertTrue(self.pulsar_boton_del_panel())

    def test_un_clic_en_una_pestana_no_avisa_a_la_ventana(self) -> None:
        """Comprueba que elegir una pestaña devuelve ``False``: el ancho no cambia."""
        self.pulsar_boton_del_panel()
        _, pestana = self.dibujar_panel().pestanas()["Objetivos"]

        self.assertFalse(self.clic_en(pestana.center))

    def test_un_clic_fuera_del_boton_no_abre_el_panel(self) -> None:
        """Comprueba que un clic en otro punto de la ventana no hace nada."""
        self.assertFalse(self.clic_en((0, 0)))

        self.assertFalse(self.dibujar_panel().esta_abierto())

    def test_los_otros_botones_del_raton_no_abren_el_panel(self) -> None:
        """Comprueba que solo el botón izquierdo del ratón pulsa el botón."""
        _, boton = self.dibujar_panel().boton()

        for boton_raton in OTROS_BOTONES_DEL_RATON:
            with self.subTest(boton_raton=boton_raton):
                self.assertFalse(self.clic_en(boton.center, boton_raton))
                self.assertFalse(self.dibujar_panel().esta_abierto())

    def test_abierto_va_de_arriba_al_panel_de_control_por_la_derecha(self) -> None:
        """Comprueba que el panel va pegado a la derecha y acaba en los controles."""
        self.pulsar_boton_del_panel()

        fondo = self.dibujar_panel().fondo()
        self.assertEqual(fondo.right, self.ancho)
        self.assertEqual(fondo.top, 0)
        self.assertEqual(fondo.bottom, self.alto - self.alto_panel_control)

    def test_cerrado_no_ocupa_ancho_pero_su_boton_ocupa_una_esquina(self) -> None:
        """Comprueba lo que el panel cerrado le dice a la ventana que ocupa.

        El botón queda encima del mundo: su esquina va desde un margen a la
        izquierda del botón, igual al que tiene a su derecha, hasta el borde de
        la ventana.
        """
        _, boton = self.dibujar_panel().boton()
        margen = self.ancho - boton.right

        self.assertEqual(self.lateral._ancho_ocupado, 0)
        self.assertEqual(self.lateral._ancho_esquina, boton.width + 2 * margen)

    def test_abierto_ocupa_su_ancho_y_el_boton_queda_dentro(self) -> None:
        """Comprueba lo que el panel abierto le dice a la ventana que ocupa.

        Ocupa el ancho de su fondo. El botón está dentro del panel, así que ya
        no ocupa nada del mundo.
        """
        self.pulsar_boton_del_panel()

        dibujo = self.dibujar_panel()
        fondo = dibujo.fondo()
        _, boton = dibujo.boton()
        self.assertEqual(self.lateral._ancho_ocupado, fondo.width)
        self.assertEqual(self.lateral._ancho_esquina, 0)
        self.assertTrue(fondo.contains(boton))


class TestCabeceraDelPanelLateral(EscenarioDePanelLateral):
    """Lo que hay encima de las pestañas: el tiempo, el estado del plan y los objetivos.

    Mientras el plan no ha terminado ni ha fallado ninguna acción, su estado es
    "SIN EMPEZAR" en el instante 0, antes de que empiece ninguna acción, y "EN
    CURSO" a partir de ahí: los dos quieren decir que todavía no se puede juzgar.
    Cuando termina o falla, es el veredicto del informe. El panel nunca dice
    "INCOMPLETO", que es el veredicto de todo plan sin terminar: un objetivo
    cumplido a mitad del plan aún puede deshacerse, y uno pendiente aún puede
    cumplirse.
    """

    def setUp(self) -> None:
        """Abre el panel."""
        super().setUp()
        self.pulsar_boton_del_panel()

    def test_la_cabecera_tiene_el_tiempo_el_estado_y_los_objetivos(self) -> None:
        """Comprueba, de arriba abajo, las líneas de la cabecera al abrir la ventana."""
        self.assertEqual(
            self.dibujar_panel().cabecera(),
            ["Tiempo: 0.00 s", "SIN EMPEZAR", "Objetivos cumplidos: 0/1"],
        )

    def test_el_tiempo_es_el_de_la_simulacion(self) -> None:
        """Comprueba que el tiempo cambia cuando la simulación avanza."""
        self.mundo.avanzar_hasta(1.5)

        self.assertEqual(self.dibujar_panel().cabecera()[0], "Tiempo: 1.50 s")

    def test_antes_de_empezar_el_plan_esta_sin_empezar(self) -> None:
        """Comprueba el estado al abrir la ventana, con el color de lo pendiente."""
        self.assertEqual(
            self.dibujar_panel().estado_del_plan(), ("SIN EMPEZAR", _COLOR_PENDIENTE)
        )

    def test_antes_de_la_primera_accion_el_plan_ya_esta_en_curso(self) -> None:
        """Comprueba que basta con que el tiempo avance para que el plan esté en curso.

        La única acción del plan empieza en t=5. En t=2 todavía no ha empezado
        ninguna, pero el plan ya no está en el instante 0.
        """
        dron = Dron("dron1", DEPOSITO, [])
        mundo = Mundo(
            acciones=[Mover(dron, DEPOSITO, LOCALIZACION1, 5, 1)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
        )

        mundo.avanzar_hasta(2)

        self.assertEqual(self.dibujar_panel(mundo).estado_del_plan()[0], "EN CURSO")

    def test_desde_que_empieza_la_primera_accion_el_plan_esta_en_curso(
        self,
    ) -> None:
        """Comprueba que el estado es "EN CURSO" desde que empieza la primera acción.

        En el instante 0 la primera acción ya ha empezado, porque se avanza hasta
        él. Se dibuja con un color que no es el de ningún veredicto.
        """
        for instante in (0, 1.5, 2.5):
            with self.subTest(instante=instante):
                self.mundo.avanzar_hasta(instante)

                estado, color = self.dibujar_panel().estado_del_plan()
                self.assertEqual(estado, "EN CURSO")
                self.assertNotIn(
                    color, (_COLOR_EXITO, _COLOR_AVISO, _COLOR_NEUTRO, _COLOR_FALLO)
                )

    def test_un_plan_que_termina_y_cumple_sus_objetivos_es_valido(self) -> None:
        """Comprueba el estado de un plan terminado que resuelve el problema."""
        self.mundo.verificar()

        self.assertEqual(
            self.dibujar_panel().estado_del_plan(), ("VÁLIDO", _COLOR_EXITO)
        )

    def test_un_plan_que_termina_sin_cumplir_un_objetivo_no_resuelve(self) -> None:
        """Comprueba el estado de un plan terminado que deja un objetivo sin cumplir."""
        mundo = crear_mundo_de_entrega(objetivos="uno sin lograr")
        mundo.verificar()

        self.assertEqual(
            self.dibujar_panel(mundo).estado_del_plan(), ("NO RESUELVE", _COLOR_AVISO)
        )

    def test_un_plan_que_termina_sin_objetivos_es_ejecutable(self) -> None:
        """Comprueba el estado de un plan terminado en un problema sin objetivos."""
        mundo = crear_mundo_de_entrega(objetivos="ninguno")
        mundo.verificar()

        self.assertEqual(
            self.dibujar_panel(mundo).estado_del_plan(), ("EJECUTABLE", _COLOR_NEUTRO)
        )

    def test_si_falla_una_accion_el_plan_es_no_ejecutable(self) -> None:
        """Comprueba el estado en cuanto falla una acción, sin esperar al final.

        La entrega falla en t=1, y el movimiento de t=3 ya no llega a empezar.
        """
        mundo = crear_mundo_con_dos_brazos()
        mundo.verificar()

        dibujo = self.dibujar_panel(mundo)
        self.assertEqual(dibujo.cabecera()[0], "Tiempo: 1.00 s")
        self.assertEqual(dibujo.estado_del_plan(), ("NO EJECUTABLE", _COLOR_FALLO))

    def test_al_reiniciar_el_plan_vuelve_a_estar_sin_empezar(self) -> None:
        """Comprueba que el estado no recuerda el veredicto de la ejecución anterior."""
        self.mundo.verificar()

        self.mundo.reiniciar()

        dibujo = self.dibujar_panel()
        self.assertEqual(dibujo.cabecera()[0], "Tiempo: 0.00 s")
        self.assertEqual(dibujo.estado_del_plan()[0], "SIN EMPEZAR")

    def test_la_linea_de_objetivos_cuenta_los_que_se_cumplen_en_cada_instante(
        self,
    ) -> None:
        """Comprueba que la cuenta sube y baja con la ejecución.

        Hay dos objetivos. El dron está en el depósito hasta t=2, y la persona
        recibe su caja en t=3.
        """
        mundo = crear_mundo_de_entrega(objetivos="uno sin lograr")
        casos = {
            0: "Objetivos cumplidos: 1/2",
            2.5: "Objetivos cumplidos: 0/2",
            3: "Objetivos cumplidos: 1/2",
        }
        for instante, linea in casos.items():
            with self.subTest(instante=instante):
                mundo.avanzar_hasta(instante)

                self.assertEqual(self.dibujar_panel(mundo).cabecera()[2], linea)

    def test_en_un_problema_sin_objetivos_la_linea_lo_dice(self) -> None:
        """Comprueba la línea de los objetivos cuando no hay ninguno."""
        mundo = crear_mundo_de_entrega(objetivos="ninguno")

        self.assertEqual(self.dibujar_panel(mundo).cabecera()[2], "Sin objetivos")


class TestPestanasDelPanelLateral(EscenarioDePanelLateral):
    """Las tres pestañas del panel: el plan, los objetivos y los objetos."""

    def setUp(self) -> None:
        """Abre el panel."""
        super().setUp()
        self.pulsar_boton_del_panel()

    def titulos(self) -> list[str]:
        """Devuelve el título de cada fila de la lista que se dibuja."""
        return [fila.titulo for fila in self.dibujar_panel().filas()]

    def mundo_vacio(self) -> Mundo:
        """Devuelve un mundo que solo tiene una localización y un contenido."""
        return Mundo(
            acciones=[],
            localizaciones=[DEPOSITO],
            drones=[],
            cajas=[],
            personas=[],
            contenidos=[COMIDA],
        )

    def test_las_tres_pestanas_se_reparten_el_ancho_del_panel(self) -> None:
        """Comprueba que van seguidas, de izquierda a derecha, y miden lo mismo.

        Son "Plan", "Objetivos" y "Objetos", en ese orden.
        """
        pestanas = self.dibujar_panel().pestanas()

        self.assertEqual(list(pestanas), ["Plan", "Objetivos", "Objetos"])
        (_, plan), (_, objetivos), (_, objetos) = pestanas.values()
        self.assertEqual(plan.right, objetivos.left)
        self.assertEqual(objetivos.right, objetos.left)
        self.assertEqual(plan.size, objetivos.size)
        self.assertEqual(objetivos.size, objetos.size)

    def test_el_panel_empieza_en_la_pestana_del_plan(self) -> None:
        """Comprueba que la primera lista que se ve es la de las acciones."""
        self.assertEqual(
            self.titulos(), ["1. CogerCaja", "2. Mover", "3. EntregarCaja"]
        )

    def test_un_clic_en_la_pestana_de_objetivos_muestra_los_objetivos(self) -> None:
        """Comprueba que la lista pasa a ser la de los objetivos del problema."""
        self.elegir_pestana("Objetivos")

        self.assertEqual(
            self.titulos(),
            ["La persona persona1 posee una caja con el contenido 'comida'"],
        )

    def test_un_clic_en_la_pestana_de_objetos_muestra_los_objetos(self) -> None:
        """Comprueba que la lista pasa a ser la de los objetos del problema."""
        self.elegir_pestana("Objetos")

        self.assertEqual(self.titulos(), ["dron1", "caja1 (comida)", "persona1"])

    def test_un_clic_en_la_pestana_del_plan_vuelve_a_las_acciones(self) -> None:
        """Comprueba que se puede volver a la primera pestaña desde otra."""
        self.elegir_pestana("Objetos")

        self.elegir_pestana("Plan")

        self.assertEqual(
            self.titulos(), ["1. CogerCaja", "2. Mover", "3. EntregarCaja"]
        )

    def test_la_pestana_elegida_se_dibuja_mas_clara_que_las_otras(self) -> None:
        """Comprueba que el color de las pestañas dice cuál está elegida."""
        self.elegir_pestana("Objetivos")

        colores = {
            nombre: color
            for nombre, (color, _) in self.dibujar_panel().pestanas().items()
        }
        self.assertEqual(
            colores,
            {
                "Plan": _COLOR_PESTANA,
                "Objetivos": _COLOR_PESTANA_ELEGIDA,
                "Objetos": _COLOR_PESTANA,
            },
        )

    def test_los_otros_botones_del_raton_no_cambian_de_pestana(self) -> None:
        """Comprueba que solo el botón izquierdo del ratón elige una pestaña."""
        _, pestana = self.dibujar_panel().pestanas()["Objetos"]

        for boton_raton in OTROS_BOTONES_DEL_RATON:
            with self.subTest(boton_raton=boton_raton):
                self.clic_en(pestana.center, boton_raton)

                self.assertEqual(self.titulos()[0], "1. CogerCaja")

    def test_soltar_el_raton_sobre_una_pestana_no_la_elige(self) -> None:
        """Comprueba que una pestaña se elige al bajar el botón, no al soltarlo."""
        _, pestana = self.dibujar_panel().pestanas()["Objetos"]

        self.lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONUP, pestana.center)
        )

        self.assertEqual(self.titulos()[0], "1. CogerCaja")

    def test_con_el_panel_cerrado_no_se_cambia_de_pestana(self) -> None:
        """Comprueba que un clic donde estaba una pestaña no hace nada sin panel.

        Con el panel cerrado, ahí está el mundo. Al abrirlo otra vez, sigue en la
        pestaña del plan.
        """
        _, pestana = self.dibujar_panel().pestanas()["Objetos"]
        self.pulsar_boton_del_panel()

        self.clic_en(pestana.center)

        self.pulsar_boton_del_panel()
        self.assertEqual(self.titulos()[0], "1. CogerCaja")

    def test_al_cerrar_y_abrir_el_panel_sigue_en_la_misma_pestana(self) -> None:
        """Comprueba que el panel recuerda la pestaña elegida mientras está cerrado."""
        self.elegir_pestana("Objetos")

        self.pulsar_boton_del_panel()
        self.pulsar_boton_del_panel()

        self.assertEqual(self.titulos(), ["dron1", "caja1 (comida)", "persona1"])

    def test_en_un_plan_sin_acciones_la_pestana_del_plan_lo_dice(self) -> None:
        """Comprueba que la lista del plan no queda en blanco si no hay acciones."""
        mundo = self.mundo_vacio()

        dibujo = self.dibujar_panel(mundo)

        self.assertEqual(dibujo.lineas_sueltas(), ["El plan no tiene acciones."])
        self.assertEqual(dibujo.filas(), [])

    def test_en_un_problema_sin_objetivos_la_pestana_de_objetivos_lo_dice(self) -> None:
        """Comprueba que la lista de objetivos explica qué se comprueba sin ellos.

        El aviso no cabe en una línea del panel, así que se parte en dos.
        """
        mundo = self.mundo_vacio()
        self.elegir_pestana("Objetivos")

        dibujo = self.dibujar_panel(mundo)

        self.assertEqual(
            " ".join(dibujo.lineas_sueltas()),
            "El problema no tiene objetivos, así que solo se comprueba que el plan "
            "se ejecuta.",
        )
        self.assertEqual(dibujo.filas(), [])

    def test_en_un_problema_sin_objetos_la_pestana_de_objetos_lo_dice(self) -> None:
        """Comprueba que la lista de objetos no queda en blanco si no hay ninguno.

        La pestaña no lista las localizaciones, así que el aviso nombra los
        tipos que sí lista.
        """
        mundo = self.mundo_vacio()
        self.elegir_pestana("Objetos")

        dibujo = self.dibujar_panel(mundo)

        self.assertEqual(
            dibujo.lineas_sueltas(),
            ["No hay drones, transportadores, cajas ni personas."],
        )
        self.assertEqual(dibujo.filas(), [])


class TestListaDelPlan(EscenarioDePanelLateral):
    """La pestaña del plan: una fila por acción, con cómo va, y lo que se pulsa.

    El panel no mueve la simulación: ``_accion_pulsada()`` le dice a la ventana
    qué acción se ha pulsado, y es la ventana la que salta a su inicio.
    """

    def setUp(self) -> None:
        """Abre el panel, que empieza en la pestaña del plan."""
        super().setUp()
        self.pulsar_boton_del_panel()
        self.coger, self.mover, self.entregar = self.mundo.acciones

    def colores(self, mundo: Mundo | None = None) -> list[_Color]:
        """Devuelve el color del cuadrado de cada fila de la lista."""
        return [fila.color for fila in self.dibujar_panel(mundo).filas()]

    def accion_pulsada_en(
        self, posicion: tuple[int, int], boton: int = pygame.BUTTON_LEFT
    ) -> Accion | None:
        """Devuelve la acción que el panel da por pulsada con un clic ahí, si la hay."""
        return self.lateral._accion_pulsada(
            evento_raton(pygame.MOUSEBUTTONDOWN, posicion, boton)
        )

    def test_cada_accion_tiene_una_fila_con_su_numero_y_su_clase(self) -> None:
        """Comprueba que las filas van en el orden del plan, numeradas desde 1."""
        titulos = [fila.titulo for fila in self.dibujar_panel().filas()]

        self.assertEqual(titulos, ["1. CogerCaja", "2. Mover", "3. EntregarCaja"])

    def test_cada_fila_dice_los_objetos_de_la_accion_y_cuando_ocurre(self) -> None:
        """Comprueba las dos líneas de detalle de cada acción."""
        detalles = [fila.detalles for fila in self.dibujar_panel().filas()]

        self.assertEqual(
            detalles,
            [
                ["dron1, brazo, caja1", "De t=0.00s a t=1.00s"],
                ["dron1, deposito, localizacion1", "De t=1.00s a t=2.00s"],
                ["dron1, brazo, caja1, persona1", "De t=2.00s a t=3.00s"],
            ],
        )

    def test_antes_de_empezar_todas_las_acciones_estan_sin_empezar(self) -> None:
        """Comprueba el color de las tres filas antes de reproducir."""
        self.assertEqual(self.colores(), [_COLOR_PENDIENTE] * 3)

    def test_a_mitad_del_plan_cada_fila_tiene_el_color_de_como_va(self) -> None:
        """Comprueba el color de una acción terminada, una en curso y una sin empezar.

        En t=1.5 el dron ya ha cogido la caja, se está moviendo y no ha
        empezado a entregarla.
        """
        self.mundo.avanzar_hasta(1.5)

        self.assertEqual(
            self.colores(), [_COLOR_EXITO, _COLOR_NEUTRO, _COLOR_PENDIENTE]
        )

    def test_al_terminar_el_plan_todas_las_acciones_estan_terminadas(self) -> None:
        """Comprueba el color de las tres filas de un plan que se ejecuta entero."""
        self.mundo.verificar()

        self.assertEqual(self.colores(), [_COLOR_EXITO] * 3)

    def test_si_falla_una_accion_cada_fila_tiene_el_color_de_como_ha_quedado(
        self,
    ) -> None:
        """Comprueba el color de la fila interrumpida, la fallida y la que no empieza.

        El dron está cogiendo una caja cuando la entrega falla al empezar: la
        carga ya no va a terminar, y el movimiento no llega a empezar.
        """
        mundo = crear_mundo_con_dos_brazos()
        mundo.verificar()

        self.assertEqual(
            self.colores(mundo), [_COLOR_AVISO, _COLOR_FALLO, _COLOR_PENDIENTE]
        )

    def test_la_fila_de_la_accion_que_falla_dice_por_que(self) -> None:
        """Comprueba que solo la acción fallida tiene una tercera línea: el error."""
        mundo = crear_mundo_con_dos_brazos()
        mundo.verificar()

        coger, entregar, mover = self.dibujar_panel(mundo).filas()

        self.assertEqual(
            entregar.detalles,
            [
                "dron1, derecho, caja2, persona1",
                "De t=1.00s a t=2.00s",
                "Falló: el brazo derecho no sujeta la caja caja2, está vacío",
            ],
        )
        self.assertEqual(len(coger.detalles), 2)
        self.assertEqual(len(mover.detalles), 2)

    def test_al_reiniciar_ninguna_fila_recuerda_el_fallo(self) -> None:
        """Comprueba que tras reiniciar todas las acciones están sin empezar."""
        mundo = crear_mundo_con_dos_brazos()
        mundo.verificar()

        mundo.reiniciar()

        filas = self.dibujar_panel(mundo).filas()
        self.assertEqual([fila.color for fila in filas], [_COLOR_PENDIENTE] * 3)
        self.assertEqual([len(fila.detalles) for fila in filas], [2, 2, 2])

    def test_solo_la_accion_en_curso_tiene_barra_de_progreso(self) -> None:
        """Comprueba que la barra aparece al empezar la acción y se va al terminar.

        En t=1.5 el movimiento, que dura de t=1 a t=2, va por la mitad.
        """
        self.mundo.avanzar_hasta(1.5)

        progresos = [fila.progreso for fila in self.dibujar_panel().filas()]

        self.assertEqual(progresos, [None, 0.5, None])

    def test_la_barra_de_progreso_se_llena_segun_avanza_la_accion(self) -> None:
        """Comprueba la parte rellena de la barra en tres instantes del movimiento.

        Recién empezada la acción, la barra está vacía. La parte rellena mide
        un número entero de píxeles, así que se compara con dos decimales.
        """
        for instante, progreso_esperado in ((1, 0), (1.25, 0.25), (1.75, 0.75)):
            with self.subTest(instante=instante):
                self.mundo.avanzar_hasta(instante)

                progresos = [fila.progreso for fila in self.dibujar_panel().filas()]
                redondeados = [
                    progreso if progreso is None else round(progreso, 2)
                    for progreso in progresos
                ]
                self.assertEqual(redondeados, [None, progreso_esperado, None])

    def test_dos_acciones_a_la_vez_tienen_cada_una_su_barra(self) -> None:
        """Comprueba que cada acción en curso lleva su propio progreso.

        En t=0.5, antes del fallo, la carga de t=0 a t=2 lleva un cuarto. La
        entrega empieza en t=1.
        """
        mundo = crear_mundo_con_dos_brazos()
        mundo.avanzar_hasta(0.5)

        progresos = [fila.progreso for fila in self.dibujar_panel(mundo).filas()]

        self.assertEqual(progresos, [0.25, None, None])

    def test_un_clic_en_una_fila_da_su_accion(self) -> None:
        """Comprueba que el panel le dice a la ventana qué acción se ha pulsado."""
        filas = self.dibujar_panel().filas()

        pulsadas = [self.accion_pulsada_en(fila.rectangulo.center) for fila in filas]

        self.assertEqual(pulsadas, [self.coger, self.mover, self.entregar])

    def test_los_otros_botones_del_raton_no_pulsan_una_accion(self) -> None:
        """Comprueba que solo el botón izquierdo del ratón pulsa una fila."""
        fila = self.dibujar_panel().filas()[0]

        for boton_raton in OTROS_BOTONES_DEL_RATON:
            with self.subTest(boton_raton=boton_raton):
                self.assertIsNone(
                    self.accion_pulsada_en(fila.rectangulo.center, boton_raton)
                )

    def test_soltar_el_raton_sobre_una_fila_no_la_pulsa(self) -> None:
        """Comprueba que la acción se pulsa al bajar el botón del ratón, no al subir."""
        fila = self.dibujar_panel().filas()[0]

        soltar = evento_raton(pygame.MOUSEBUTTONUP, fila.rectangulo.center)

        self.assertIsNone(self.lateral._accion_pulsada(soltar))

    def test_un_clic_debajo_de_la_ultima_fila_no_pulsa_ninguna_accion(self) -> None:
        """Comprueba que el hueco que queda en la lista no es de ninguna acción."""
        zona = self.dibujar_panel().zona_lista

        self.assertIsNone(self.accion_pulsada_en((zona.centerx, zona.bottom - 1)))

    def test_un_clic_en_la_cabecera_no_pulsa_ninguna_accion(self) -> None:
        """Comprueba que solo se pulsa una acción dentro de la lista."""
        _, pestana = self.dibujar_panel().pestanas()["Plan"]

        self.assertIsNone(self.accion_pulsada_en(pestana.center))

    def test_con_el_panel_cerrado_no_se_pulsa_ninguna_accion(self) -> None:
        """Comprueba que un clic donde estaba una fila no cuenta sin panel.

        Con el panel cerrado, ahí está el mundo.
        """
        fila = self.dibujar_panel().filas()[0]

        self.pulsar_boton_del_panel()

        self.assertIsNone(self.accion_pulsada_en(fila.rectangulo.center))

    def test_en_otra_pestana_no_se_pulsa_ninguna_accion(self) -> None:
        """Comprueba que un clic no elige una acción que ya no se ve.

        Vale desde el mismo clic en la pestaña, antes de que la lista nueva se
        dibuje.
        """
        dibujo = self.dibujar_panel()
        fila = dibujo.filas()[0]
        _, pestana = dibujo.pestanas()["Objetivos"]

        self.clic_en(pestana.center)

        self.assertIsNone(self.accion_pulsada_en(fila.rectangulo.center))

    def test_la_fila_que_esta_bajo_el_raton_se_resalta(self) -> None:
        """Comprueba que solo la fila sobre la que está el ratón cambia de fondo.

        Así se ve que una acción se puede pulsar.
        """
        _, mover, _ = self.dibujar_panel().filas()

        filas = self.dibujar_panel(raton=mover.rectangulo.center).filas()

        self.assertEqual([fila.resaltada for fila in filas], [False, True, False])

    def test_las_filas_de_las_otras_pestanas_no_se_resaltan(self) -> None:
        """Comprueba que un objetivo o un objeto no se resalta: no se puede pulsar."""
        for pestana in ("Objetivos", "Objetos"):
            with self.subTest(pestana=pestana):
                self.elegir_pestana(pestana)
                fila = self.dibujar_panel().filas()[0]

                filas = self.dibujar_panel(raton=fila.rectangulo.center).filas()

                self.assertFalse(any(fila.resaltada for fila in filas))


class TestListaDeObjetivos(EscenarioDePanelLateral):
    """La pestaña de objetivos: una fila por objetivo, con cómo va en cada instante.

    El problema tiene tres objetivos: que la persona tenga comida, que se
    cumple al final, en t=3; que el dron esté en el depósito, que se cumple al
    principio y se rompe en t=2, cuando el dron llega a localizacion1; y que el
    dron esté en localizacion2, adonde nunca va. Un objetivo que se rompe y se
    vuelve a cumplir se muestra como uno cumplido, desde la última vez: lo que
    se recuerda de cada objetivo se prueba en ``simulacion/test_informe.py``.
    """

    def setUp(self) -> None:
        """Abre el panel en la pestaña de objetivos, con los tres objetivos."""
        super().setUp()
        self.mundo = crear_mundo_de_entrega(objetivos="de cada clase")
        self.pulsar_boton_del_panel()
        self.elegir_pestana("Objetivos")

    def test_cada_objetivo_tiene_una_fila_con_su_descripcion(self) -> None:
        """Comprueba que las filas van en el orden de los objetivos del problema."""
        titulos = [fila.titulo for fila in self.dibujar_panel().filas()]

        self.assertEqual(
            titulos,
            [
                "La persona persona1 posee una caja con el contenido 'comida'",
                "El dron dron1 está en la localización deposito",
                "El dron dron1 está en la localización localizacion2",
            ],
        )

    def test_un_objetivo_que_aun_no_se_ha_cumplido_esta_pendiente(self) -> None:
        """Comprueba la fila de un objetivo sin cumplir mientras el plan sigue.

        No cuenta como no logrado, porque el plan todavía puede cumplirlo. La
        segunda línea dice por qué no se cumple ahora.
        """
        self.mundo.avanzar_hasta(1.5)

        persona, _, _ = self.dibujar_panel().filas()

        self.assertEqual(persona.color, _COLOR_PENDIENTE)
        self.assertEqual(
            persona.detalles,
            [
                "Todavía no se ha cumplido",
                "Ahora: la persona persona1 no posee ninguna caja",
            ],
        )

    def test_un_objetivo_que_se_cumple_dice_desde_cuando(self) -> None:
        """Comprueba la fila de un objetivo cumplido, que ya no explica ningún fallo."""
        self.mundo.avanzar_hasta(1.5)

        _, deposito, _ = self.dibujar_panel().filas()

        self.assertEqual(deposito.color, _COLOR_EXITO)
        self.assertEqual(deposito.detalles, ["Cumplido desde t=0.00s"])

    def test_un_objetivo_que_se_rompe_dice_cuando_se_cumplio_y_cuando_se_rompio(
        self,
    ) -> None:
        """Comprueba la fila de un objetivo que se cumplía y ha dejado de cumplirse.

        La explicación de por qué no se cumple ahora no cabe en una línea del
        panel, así que ocupa las dos últimas.
        """
        self.mundo.avanzar_hasta(2.5)

        _, deposito, _ = self.dibujar_panel().filas()

        self.assertEqual(deposito.color, _COLOR_AVISO)
        self.assertEqual(
            deposito.detalles[0], "Se cumplió en t=0.00s y se rompió en t=2.00s"
        )
        self.assertEqual(
            " ".join(deposito.detalles[1:]),
            "Ahora: el dron dron1 está en la localización localizacion1, no en la "
            "localización deposito",
        )

    def test_un_objetivo_que_se_cumple_al_final_pasa_de_pendiente_a_cumplido(
        self,
    ) -> None:
        """Comprueba que la fila cambia en el instante en que el objetivo se cumple."""
        self.mundo.verificar()

        persona, _, _ = self.dibujar_panel().filas()

        self.assertEqual(persona.color, _COLOR_EXITO)
        self.assertEqual(persona.detalles, ["Cumplido desde t=3.00s"])

    def test_un_objetivo_roto_sigue_roto_al_terminar_el_plan(self) -> None:
        """Comprueba que un objetivo roto no pasa a no logrado cuando el plan acaba.

        Roto y no logrado no son lo mismo: el roto llegó a cumplirse.
        """
        self.mundo.verificar()

        _, deposito, _ = self.dibujar_panel().filas()

        self.assertEqual(deposito.color, _COLOR_AVISO)
        self.assertEqual(
            deposito.detalles[0], "Se cumplió en t=0.00s y se rompió en t=2.00s"
        )

    def test_al_terminar_el_plan_un_objetivo_que_nunca_se_cumplio_no_se_ha_logrado(
        self,
    ) -> None:
        """Comprueba que un objetivo pendiente deja de estarlo cuando el plan acaba."""
        self.mundo.verificar()

        _, _, localizacion2 = self.dibujar_panel().filas()

        self.assertEqual(localizacion2.color, _COLOR_FALLO)
        self.assertEqual(localizacion2.detalles[0], "Nunca se cumplió")
        self.assertEqual(
            " ".join(localizacion2.detalles[1:]),
            "Ahora: el dron dron1 está en la localización localizacion1, no en la "
            "localización localizacion2",
        )

    def test_si_falla_una_accion_los_objetivos_pendientes_no_se_han_logrado(
        self,
    ) -> None:
        """Comprueba que un plan que falla tampoco deja objetivos pendientes.

        El plan falla en t=3, después de la entrega: ya no va a cumplir nada
        más.
        """
        mundo = crear_mundo_de_entrega(objetivos="de cada clase", con_error=True)
        mundo.verificar()

        colores = [fila.color for fila in self.dibujar_panel(mundo).filas()]

        self.assertEqual(colores, [_COLOR_EXITO, _COLOR_AVISO, _COLOR_FALLO])

    def test_al_reiniciar_los_objetivos_vuelven_a_como_estaban_al_principio(
        self,
    ) -> None:
        """Comprueba que la lista no recuerda la ejecución anterior."""
        self.mundo.verificar()

        self.mundo.reiniciar()

        colores = [fila.color for fila in self.dibujar_panel().filas()]
        self.assertEqual(colores, [_COLOR_PENDIENTE, _COLOR_EXITO, _COLOR_PENDIENTE])


class TestListaDeObjetos(EscenarioDePanelLateral):
    """La pestaña de objetos: lo que dice de cada objeto en cada instante.

    Cómo cambia cada objeto con cada acción se prueba en las capas de los
    objetos y las acciones: aquí, que la lista lo refleja. El plan es el de
    ``crear_mundo_completo()``. Con el brazo izquierdo, el dron coge caja1 de
    t=0 a t=1 y la pone en el transportador de t=1 a t=2, y coge caja2 de t=2 a
    t=3. Con el derecho, lleva el transportador a localizacion1 de t=3 a t=5,
    saca caja1 de t=5 a t=6 y se la entrega a persona1 de t=6 a t=7. Después va
    a localizacion2 de t=7 a t=9 y entrega caja2 a persona2 de t=9 a t=10.
    """

    def setUp(self) -> None:
        """Abre el panel en la pestaña de objetos, con el mundo completo."""
        super().setUp()
        self.mundo = crear_mundo_completo()
        self.pulsar_boton_del_panel()
        self.elegir_pestana("Objetos")

    def detalles_de(self, titulo: str) -> list[str]:
        """Devuelve las líneas de detalle de la fila que tiene ese título."""
        [fila] = [
            fila for fila in self.dibujar_panel().filas() if fila.titulo == titulo
        ]
        return fila.detalles

    def colores(self) -> dict[str, _Color]:
        """Devuelve el color del cuadrado de cada fila, por su título."""
        return {fila.titulo: fila.color for fila in self.dibujar_panel().filas()}

    def test_los_objetos_se_agrupan_por_tipo_con_el_numero_de_cada_uno(self) -> None:
        """Comprueba los títulos de los grupos y el orden de las filas.

        Los grupos van siempre en el mismo orden: drones, transportadores,
        cajas y personas. Las localizaciones y los contenidos no se listan.
        """
        dibujo = self.dibujar_panel()

        self.assertEqual(
            dibujo.lineas_sueltas(),
            ["Drones (1)", "Transportadores (1)", "Cajas (2)", "Personas (2)"],
        )
        self.assertEqual(
            [fila.titulo for fila in dibujo.filas()],
            [
                "dron1",
                "transportador1",
                "caja1 (comida)",
                "caja2 (medicina)",
                "persona1",
                "persona2",
            ],
        )

    def test_un_tipo_sin_objetos_no_tiene_grupo(self) -> None:
        """Comprueba que un problema sin transportadores no muestra su grupo."""
        mundo = crear_mundo_de_entrega()

        self.assertEqual(
            self.dibujar_panel(mundo).lineas_sueltas(),
            ["Drones (1)", "Cajas (1)", "Personas (1)"],
        )

    def test_cada_objeto_tiene_el_color_con_que_se_dibuja_en_el_mundo(self) -> None:
        """Comprueba el color de cada fila antes de que el plan empiece."""
        self.assertEqual(
            self.colores(),
            {
                "dron1": _COLOR_DRON,
                "transportador1": _COLOR_TRANSPORTADOR,
                "caja1 (comida)": _COLOR_CAJA,
                "caja2 (medicina)": _COLOR_CAJA,
                "persona1": _COLOR_PERSONA,
                "persona2": _COLOR_PERSONA,
            },
        )

    def test_una_caja_entregada_y_una_persona_servida_se_oscurecen(self) -> None:
        """Comprueba que el color cambia como en el mundo, y solo el de ellas.

        En t=7 persona1 ya tiene caja1, y caja2 y persona2 siguen esperando.
        """
        self.mundo.avanzar_hasta(7)

        colores = self.colores()

        self.assertEqual(colores["caja1 (comida)"], _COLOR_CAJA_ENTREGADA)
        self.assertEqual(colores["persona1"], _COLOR_PERSONA_NECESIDADES_CUBIERTAS)
        self.assertEqual(colores["caja2 (medicina)"], _COLOR_CAJA)
        self.assertEqual(colores["persona2"], _COLOR_PERSONA)

    def test_la_fila_de_un_dron_dice_donde_esta_y_que_sujeta_cada_brazo(self) -> None:
        """Comprueba las líneas del dron antes de empezar, con los brazos vacíos."""
        self.assertEqual(
            self.detalles_de("dron1"),
            ["En deposito", "Brazo izquierda: vacío", "Brazo derecha: vacío"],
        )

    def test_los_brazos_del_dron_nombran_la_caja_y_el_transportador_que_sujetan(
        self,
    ) -> None:
        """Comprueba las líneas del dron con los dos brazos ocupados.

        En t=4 sujeta caja2 con el izquierdo y lleva el transportador con el
        derecho. Sigue en el depósito: el movimiento se aplica al terminar.
        """
        self.mundo.avanzar_hasta(4)

        self.assertEqual(
            self.detalles_de("dron1"),
            [
                "En deposito",
                "Brazo izquierda: caja2 (medicina)",
                "Brazo derecha: transportador1",
            ],
        )

    def test_al_terminar_un_movimiento_el_dron_esta_en_el_destino(self) -> None:
        """Comprueba que la localización del dron cambia cuando llega."""
        self.mundo.avanzar_hasta(5)

        self.assertEqual(self.detalles_de("dron1")[0], "En localizacion1")

    def test_un_transportador_sin_usar_no_tiene_cajas_ni_dron(self) -> None:
        """Comprueba las líneas del transportador antes de empezar."""
        self.assertEqual(
            self.detalles_de("transportador1"),
            ["En deposito", "No lo lleva ningún dron", "Cajas (0/2): ninguna"],
        )

    def test_un_transportador_cargado_nombra_sus_cajas_y_quien_lo_lleva(self) -> None:
        """Comprueba las líneas del transportador mientras el dron lo lleva.

        En t=4 tiene dentro caja1, una de las dos que caben.
        """
        self.mundo.avanzar_hasta(4)

        self.assertEqual(
            self.detalles_de("transportador1"),
            [
                "En deposito",
                "Lo lleva el dron dron1 con el brazo derecha",
                "Cajas (1/2): caja1 (comida)",
            ],
        )

    def test_un_transportador_nombra_la_caja_que_se_esta_metiendo(self) -> None:
        """Comprueba la línea de la caja que tiene un hueco reservado.

        En t=1.5 el dron está metiendo caja1: todavía no está dentro, pero ya
        ocupa uno de los dos huecos.
        """
        self.mundo.avanzar_hasta(1.5)

        self.assertEqual(
            self.detalles_de("transportador1"),
            [
                "En deposito",
                "No lo lleva ningún dron",
                "Cajas (0/2): ninguna",
                "Entrando: caja1 (comida)",
            ],
        )

    def test_un_transportador_nombra_la_caja_que_se_esta_sacando(self) -> None:
        """Comprueba la línea de la caja que sigue ocupando su hueco.

        En t=5.5 el dron está sacando caja1: ya no está dentro, pero ocupa su
        hueco hasta que termina la descarga.
        """
        self.mundo.avanzar_hasta(5.5)

        self.assertEqual(
            self.detalles_de("transportador1"),
            [
                "En localizacion1",
                "No lo lleva ningún dron",
                "Cajas (0/2): ninguna",
                "Saliendo: caja1 (comida)",
            ],
        )

    def test_la_fila_de_una_caja_sin_coger_dice_que_esta_disponible(self) -> None:
        """Comprueba las líneas de una caja antes de empezar."""
        self.assertEqual(
            self.detalles_de("caja1 (comida)"), ["Disponible", "En deposito"]
        )

    def test_una_caja_que_un_dron_esta_cogiendo_ya_es_suya(self) -> None:
        """Comprueba las líneas de la caja y del dron a mitad de la carga.

        El dron se queda la caja al empezar a cogerla, para que nadie más la
        toque, pero no la tiene en el brazo hasta que termina.
        """
        self.mundo.avanzar_hasta(0.5)

        self.assertEqual(
            self.detalles_de("caja1 (comida)"),
            ["La lleva el dron dron1", "En deposito"],
        )
        self.assertEqual(self.detalles_de("dron1")[1], "Brazo izquierda: vacío")

    def test_una_caja_dentro_de_un_transportador_lo_nombra(self) -> None:
        """Comprueba las líneas de una caja que el dron mete en el transportador."""
        self.mundo.avanzar_hasta(2)

        self.assertEqual(
            self.detalles_de("caja1 (comida)"),
            ["Dentro del transportador transportador1", "En deposito"],
        )

    def test_una_caja_entregada_dice_a_quien_y_donde(self) -> None:
        """Comprueba las líneas de una caja después de su entrega."""
        self.mundo.avanzar_hasta(7)

        self.assertEqual(
            self.detalles_de("caja1 (comida)"),
            ["Entregada a la persona persona1", "En localizacion1"],
        )

    def test_la_fila_de_una_persona_dice_donde_esta_y_que_necesita(self) -> None:
        """Comprueba las líneas de una persona antes de recibir su caja."""
        self.assertEqual(
            self.detalles_de("persona1"),
            ["En localizacion1", "Necesita: comida", "No tiene ninguna caja"],
        )

    def test_una_persona_servida_no_necesita_nada_y_tiene_su_caja(self) -> None:
        """Comprueba las líneas de una persona después de la entrega."""
        self.mundo.avanzar_hasta(7)

        self.assertEqual(
            self.detalles_de("persona1"),
            ["En localizacion1", "No necesita nada", "Tiene: caja1 (comida)"],
        )

    def test_al_reiniciar_los_objetos_vuelven_a_como_estaban_al_principio(self) -> None:
        """Comprueba que la lista no recuerda la ejecución anterior."""
        antes = [fila.detalles for fila in self.dibujar_panel().filas()]
        self.mundo.verificar()

        self.mundo.reiniciar()

        despues = [fila.detalles for fila in self.dibujar_panel().filas()]
        self.assertEqual(despues, antes)


class TestDesplazamientoDeLaLista(EscenarioDePanelLateral):
    """Una lista que no cabe en el panel: la rueda del ratón y la barra de su derecha.

    El plan tiene 20 movimientos, y el problema, 20 personas, cada una con su
    objetivo: ninguna de las tres listas cabe. Casi todas las pruebas usan la
    del plan, porque las tres se desplazan igual.
    """

    # Las filas de cada lista de ``crear_mundo_largo()``.
    FILAS = 20

    def setUp(self) -> None:
        """Abre el panel, en la pestaña del plan, y apunta dónde está su lista."""
        super().setUp()
        self.mundo = crear_mundo_largo(self.FILAS)
        self.pulsar_boton_del_panel()
        self.zona = self.dibujar_panel().zona_lista

    def titulos(self) -> list[str]:
        """Devuelve el título de cada fila que se ve."""
        return [fila.titulo for fila in self.dibujar_panel().filas()]

    def altura_de(self, titulo: str) -> int:
        """Devuelve a qué altura de la ventana está la fila que tiene ese título."""
        [fila] = [
            fila for fila in self.dibujar_panel().filas() if fila.titulo == titulo
        ]
        return fila.rectangulo.top

    def barra(self) -> pygame.Rect:
        """Devuelve la barra de la lista, que tiene que estar dibujada."""
        return self.dibujar_panel().barra_de_la_lista()

    def mando(self) -> pygame.Rect:
        """Devuelve el mando de la barra de la lista."""
        return self.dibujar_panel().mando_de_la_lista()

    def bajar_al_final(self) -> None:
        """Gira la rueda hacia abajo mucho más de lo que mide la lista."""
        self.girar_rueda(-1000, self.zona.center)

    def pulsar_barra_en(self, y: int) -> None:
        """Pulsa el botón izquierdo del ratón en la barra, a la altura ``y``."""
        self.clic_en((self.barra().centerx, y))

    def mover_raton_a(self, posicion: tuple[int, int]) -> None:
        """Mueve el ratón a ``posicion``."""
        self.lateral._gestionar_evento(evento_raton(pygame.MOUSEMOTION, posicion))

    def soltar_en(
        self, posicion: tuple[int, int], boton: int = pygame.BUTTON_LEFT
    ) -> None:
        """Suelta un botón del ratón en ``posicion``: por defecto, el izquierdo."""
        self.lateral._gestionar_evento(
            evento_raton(pygame.MOUSEBUTTONUP, posicion, boton)
        )

    def test_una_lista_que_cabe_no_tiene_barra(self) -> None:
        """Comprueba que la barra no se dibuja con las tres acciones del plan corto."""
        dibujo = self.dibujar_panel(crear_mundo_de_entrega())

        self.assertEqual(dibujo.barras_de_la_lista(), [])

    def test_una_lista_que_no_cabe_tiene_una_barra_a_su_derecha(self) -> None:
        """Comprueba que la barra ocupa el alto de la lista, en las tres pestañas."""
        for pestana in ("Plan", "Objetivos", "Objetos"):
            with self.subTest(pestana=pestana):
                self.elegir_pestana(pestana)

                barra = self.barra()

                self.assertGreaterEqual(barra.left, self.zona.right)
                self.assertEqual(
                    (barra.top, barra.height), (self.zona.top, self.zona.height)
                )

    def test_una_lista_que_no_cabe_empieza_por_su_primera_fila(self) -> None:
        """Comprueba que al abrir el panel se ve el principio y no el final.

        El mando está arriba del todo de la barra.
        """
        titulos = self.titulos()

        self.assertEqual(titulos[0], "1. Mover")
        self.assertNotIn("20. Mover", titulos)
        self.assertEqual(self.mando().top, self.barra().top)

    def test_la_rueda_hacia_abajo_sube_las_filas(self) -> None:
        """Comprueba que todas las filas suben lo mismo con un paso de la rueda."""
        antes = self.altura_de("3. Mover"), self.altura_de("4. Mover")

        self.girar_rueda(-1, self.zona.center)

        despues = self.altura_de("3. Mover"), self.altura_de("4. Mover")
        self.assertLess(despues[0], antes[0])
        self.assertEqual(antes[0] - despues[0], antes[1] - despues[1])

    def test_la_rueda_hacia_arriba_deshace_lo_que_ha_bajado(self) -> None:
        """Comprueba que un paso hacia abajo y otro hacia arriba la dejan igual."""
        antes = self.altura_de("3. Mover")
        self.girar_rueda(-1, self.zona.center)

        self.girar_rueda(1, self.zona.center)

        self.assertEqual(self.altura_de("3. Mover"), antes)

    def test_la_rueda_no_pasa_del_final_de_la_lista(self) -> None:
        """Comprueba que la lista se para cuando se ve entera su última fila.

        El mando está abajo del todo de la barra, y otro paso de la rueda no
        mueve nada.
        """
        self.bajar_al_final()

        ultima = self.dibujar_panel().filas()[-1]
        self.assertEqual(ultima.titulo, "20. Mover")
        self.assertEqual(len(ultima.detalles), 2)
        self.assertEqual(self.mando().bottom, self.barra().bottom)
        altura = self.altura_de("20. Mover")
        self.girar_rueda(-1, self.zona.center)
        self.assertEqual(self.altura_de("20. Mover"), altura)

    def test_la_rueda_no_pasa_del_principio_de_la_lista(self) -> None:
        """Comprueba que la rueda hacia arriba no mueve una lista que está arriba."""
        self.girar_rueda(5, self.zona.center)

        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_la_rueda_llega_al_final_de_las_tres_listas(self) -> None:
        """Comprueba que en cada pestaña se puede ver la última fila."""
        ultimas = {
            "Plan": "20. Mover",
            "Objetivos": (
                "La persona persona20 posee una caja con el contenido 'comida'"
            ),
            "Objetos": "persona20",
        }
        for pestana, ultima in ultimas.items():
            with self.subTest(pestana=pestana):
                self.elegir_pestana(pestana)
                self.assertNotIn(ultima, self.titulos())

                self.bajar_al_final()

                self.assertEqual(self.titulos()[-1], ultima)

    def test_la_rueda_solo_cuenta_con_el_raton_sobre_la_lista(self) -> None:
        """Comprueba que la rueda no desplaza la lista con el ratón en otro sitio.

        Ni sobre el mundo ni sobre la cabecera del panel.
        """
        _, pestana = self.dibujar_panel().pestanas()["Plan"]

        for raton in ((0, 0), pestana.center):
            with self.subTest(raton=raton):
                self.girar_rueda(-1, raton)

                self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_con_el_panel_cerrado_la_rueda_no_desplaza_la_lista(self) -> None:
        """Comprueba que la lista sigue en su principio al abrir el panel otra vez."""
        self.pulsar_boton_del_panel()

        self.girar_rueda(-1, self.zona.center)

        self.pulsar_boton_del_panel()
        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_cambiar_de_pestana_vuelve_al_principio_de_la_lista(self) -> None:
        """Comprueba que la lista de la otra pestaña no hereda el desplazamiento."""
        self.bajar_al_final()

        self.elegir_pestana("Objetos")

        self.assertEqual(self.titulos()[0], "dron1")

    def test_una_fila_que_el_desplazamiento_esconde_no_se_puede_pulsar(self) -> None:
        """Comprueba que un clic encima de la lista no pulsa la fila que hay debajo.

        Tras un paso de la rueda, el título de la primera acción queda por
        encima de la zona de la lista: sigue ahí, pero no se ve. La segunda, que
        sí se ve, se pulsa en su sitio nuevo.
        """
        primera, segunda, *_ = self.dibujar_panel().filas()
        altura = self.altura_de("2. Mover")
        self.girar_rueda(-1, self.zona.center)
        subida = altura - self.altura_de("2. Mover")
        escondida = (primera.rectangulo.centerx, primera.rectangulo.centery - subida)
        visible = (segunda.rectangulo.centerx, segunda.rectangulo.centery - subida)
        self.assertLess(escondida[1], self.zona.top)

        pulsar_escondida = evento_raton(pygame.MOUSEBUTTONDOWN, escondida)
        pulsar_visible = evento_raton(pygame.MOUSEBUTTONDOWN, visible)

        self.assertIsNone(self.lateral._accion_pulsada(pulsar_escondida))
        self.assertIs(
            self.lateral._accion_pulsada(pulsar_visible), self.mundo.acciones[1]
        )

    def test_una_fila_que_el_desplazamiento_esconde_no_se_resalta(self) -> None:
        """Comprueba que el ratón encima de la lista no resalta la fila de debajo.

        Tras un paso de la rueda, de la primera fila solo asoma el borde de
        abajo. Con el ratón donde ha quedado su título, por encima de la zona de
        la lista, ese borde no cambia de fondo.
        """
        primera = self.dibujar_panel().filas()[0]
        altura = self.altura_de("2. Mover")
        self.girar_rueda(-1, self.zona.center)
        subida = altura - self.altura_de("2. Mover")
        raton = (primera.rectangulo.centerx, primera.rectangulo.centery - subida)

        filas = self.dibujar_panel(raton=raton).filas()

        self.assertFalse(any(fila.resaltada for fila in filas))
        self.assertEqual(
            self.dibujar_panel(raton=raton).rectangulos_de(_COLOR_FILA_BAJO_RATON), []
        )

    def test_el_mando_mide_la_parte_de_la_lista_que_se_ve(self) -> None:
        """Comprueba el alto del mando: si se ve media lista, mide media barra.

        Todas las filas del plan miden lo mismo, así que la lista entera mide
        20 veces lo que hay del principio de una fila al de la siguiente.
        """
        paso = self.altura_de("2. Mover") - self.altura_de("1. Mover")
        alto_lista = self.FILAS * paso
        barra = self.barra()

        self.assertEqual(
            self.mando().height, barra.height * self.zona.height // alto_lista
        )

    def test_con_una_lista_muy_larga_el_mando_no_baja_de_su_alto_minimo(self) -> None:
        """Comprueba que el mando de una lista de 400 filas aún se puede pulsar.

        Mide el doble del ancho de la barra, y no la parte de su alto que le
        tocaría, que es menor: en la ventana por defecto, a partir de unas 300 filas.
        """
        self.mundo = crear_mundo_largo(400)

        barra, mando = self.barra(), self.mando()

        self.assertEqual(mando.height, 2 * barra.width)

    def test_un_clic_abajo_del_todo_de_la_barra_lleva_al_final(self) -> None:
        """Comprueba que la lista salta a su última fila."""
        # El borde de abajo de un pygame.Rect queda fuera de él: el último píxel
        # de la barra está una fila más arriba.
        self.pulsar_barra_en(self.barra().bottom - 1)

        self.assertEqual(self.titulos()[-1], "20. Mover")
        self.assertEqual(self.mando().bottom, self.barra().bottom)

    def test_un_clic_arriba_del_todo_de_la_barra_lleva_al_principio(self) -> None:
        """Comprueba que la lista vuelve a su primera fila desde el final."""
        self.bajar_al_final()

        self.pulsar_barra_en(self.barra().top)

        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_un_clic_en_la_barra_centra_el_mando_en_ese_punto(self) -> None:
        """Comprueba que el mando salta adonde se pulsa, a dos tercios de la barra.

        El mando mide algo más de media barra, así que su centro no llega a los
        extremos, pero sí a ese punto. La lista se desplaza un número entero de
        píxeles y el mando se coloca con otro redondeo, así que se admite un
        error de dos píxeles.
        """
        barra = self.barra()
        y = barra.top + 2 * barra.height // 3

        self.pulsar_barra_en(y)

        self.assertAlmostEqual(self.mando().centery, y, delta=2)

    def test_un_clic_en_la_lista_no_la_desplaza(self) -> None:
        """Comprueba que solo la barra lleva la lista al punto pulsado.

        Un clic abajo de la lista, fuera de la barra, no la mueve ni empieza un
        arrastre: mover después el ratón tampoco la mueve.
        """
        abajo = (self.zona.centerx, self.zona.bottom - 1)

        self.clic_en(abajo)
        self.mover_raton_a((self.zona.centerx, self.zona.centery))

        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_con_el_panel_cerrado_no_se_puede_pulsar_la_barra(self) -> None:
        """Comprueba que un clic donde estaba la barra no mueve la lista sin panel."""
        barra = self.barra()
        self.pulsar_boton_del_panel()

        self.clic_en((barra.centerx, barra.bottom - 1))

        self.pulsar_boton_del_panel()
        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_los_otros_botones_del_raton_no_mueven_la_barra(self) -> None:
        """Comprueba que solo el botón izquierdo del ratón pulsa la barra."""
        barra = self.barra()

        for boton_raton in OTROS_BOTONES_DEL_RATON:
            with self.subTest(boton_raton=boton_raton):
                self.clic_en((barra.centerx, barra.bottom - 1), boton_raton)

                self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_arrastrar_el_mando_desplaza_la_lista(self) -> None:
        """Comprueba que la lista sigue al ratón mientras el botón está pulsado."""
        barra = self.barra()
        self.pulsar_barra_en(barra.top)

        self.mover_raton_a((barra.centerx, barra.bottom))

        self.assertEqual(self.titulos()[-1], "20. Mover")

    def test_al_arrastrar_no_hace_falta_seguir_sobre_la_barra(self) -> None:
        """Comprueba que el arrastre sigue aunque el ratón se salga hacia un lado.

        Solo cuenta la altura del ratón.
        """
        barra = self.barra()
        self.pulsar_barra_en(barra.top)

        self.mover_raton_a((0, barra.bottom))

        self.assertEqual(self.titulos()[-1], "20. Mover")

    def test_al_arrastrar_mas_alla_de_la_barra_la_lista_se_queda_en_su_final(
        self,
    ) -> None:
        """Comprueba que un arrastre muy por debajo de la barra no pasa del final.

        Con el ratón en el borde de abajo de la ventana, la última fila queda a
        la misma altura que al bajar del todo con la rueda, sin un hueco debajo.
        """
        self.bajar_al_final()
        altura_al_final = self.altura_de("20. Mover")
        barra = self.barra()
        self.pulsar_barra_en(barra.top)

        self.mover_raton_a((barra.centerx, self.alto))

        self.assertEqual(self.altura_de("20. Mover"), altura_al_final)

    def test_al_soltar_el_raton_termina_el_arrastre(self) -> None:
        """Comprueba que la lista deja de seguir al ratón cuando se suelta el botón."""
        barra = self.barra()
        self.pulsar_barra_en(barra.top)

        self.soltar_en(barra.midtop)
        self.mover_raton_a((barra.centerx, barra.bottom))

        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)

    def test_soltar_otro_boton_del_raton_no_termina_el_arrastre(self) -> None:
        """Comprueba que el arrastre solo termina al soltar el botón izquierdo."""
        barra = self.barra()
        self.pulsar_barra_en(barra.top)

        self.soltar_en(barra.midtop, pygame.BUTTON_RIGHT)
        self.mover_raton_a((barra.centerx, barra.bottom))

        self.assertEqual(self.titulos()[-1], "20. Mover")

    def test_si_la_lista_cabe_un_clic_donde_iria_la_barra_no_hace_nada(self) -> None:
        """Comprueba que no empieza un arrastre en una barra que no se dibuja.

        Después se muestra una lista que no cabe: si el clic hubiera empezado un
        arrastre, mover el ratón la desplazaría.
        """
        barra = self.barra()
        corto = crear_mundo_de_entrega()
        self.dibujar_panel(corto)

        self.clic_en(barra.center)

        self.dibujar_panel()
        self.mover_raton_a((barra.centerx, barra.bottom))
        self.assertEqual(self.altura_de("1. Mover"), self.zona.top)


class TestListaQueEncoge(EscenarioDePanelLateral):
    """Una lista que deja de necesitar la barra mientras el plan avanza.

    Diez drones se mueven a la vez de t=0 a t=1. Mientras se mueven, la fila
    de cada acción lleva su barra de progreso, y las diez no caben en el
    panel. Cuando terminan, las barras desaparecen y la lista cabe.
    """

    def setUp(self) -> None:
        """Abre el panel con el plan a medias, cuando la lista no cabe."""
        super().setUp()
        drones = [Dron(f"dron{numero}", DEPOSITO, []) for numero in range(1, 11)]
        self.mundo = Mundo(
            acciones=[Mover(dron, DEPOSITO, LOCALIZACION1, 0, 1) for dron in drones],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=drones,
            cajas=[],
            personas=[],
            contenidos=[COMIDA],
        )
        self.pulsar_boton_del_panel()
        self.mundo.avanzar_hasta(0.5)
        self.a_medias = self.dibujar_panel()

    def test_la_barra_desaparece_cuando_la_lista_vuelve_a_caber(self) -> None:
        """Comprueba que la barra solo se dibuja mientras las acciones se ejecutan."""
        self.assertEqual(len(self.a_medias.barras_de_la_lista()), 1)

        self.mundo.verificar()

        self.assertEqual(self.dibujar_panel().barras_de_la_lista(), [])

    def test_una_lista_desplazada_que_encoge_no_deja_un_hueco_abajo(self) -> None:
        """Comprueba que la lista vuelve a su principio cuando deja de desbordar.

        Estaba desplazada hasta el final. Si conservara ese desplazamiento
        cuando cabe, su primera fila quedaría escondida sin nada que ver debajo.
        """
        zona = self.a_medias.zona_lista
        self.girar_rueda(-1000, zona.center)

        self.mundo.verificar()

        # El panel sabe cuánto mide la lista cuando la dibuja, así que la
        # recoloca en el fotograma siguiente.
        self.dibujar_panel()
        primera = self.dibujar_panel().filas()[0]
        self.assertEqual(primera.titulo, "1. Mover")
        self.assertEqual(primera.rectangulo.top, zona.top)

    def test_un_arrastre_sigue_sin_fallar_cuando_la_lista_deja_de_desbordar(
        self,
    ) -> None:
        """Comprueba que mover el ratón no falla si la barra desaparece al arrastrar.

        El plan sigue avanzando mientras se arrastra. Sin barra, el mando no
        tiene recorrido, y colocarlo dividiría entre cero.
        """
        barra = self.a_medias.barra_de_la_lista()
        self.clic_en(barra.midtop)
        self.mundo.verificar()
        self.dibujar_panel()

        self.lateral._gestionar_evento(
            evento_raton(pygame.MOUSEMOTION, (barra.centerx, barra.bottom))
        )

        primera = self.dibujar_panel().filas()[0]
        self.assertEqual(primera.rectangulo.top, self.a_medias.zona_lista.top)


class TestTamanoDelPanelLateral(EscenarioDePanelLateral):
    """El panel a distintos tamaños de ventana, y los textos que no caben."""

    # Los tamaños de ventana en los que se mira el panel: la que tiene por
    # defecto, la más pequeña, una grande, una ancha y baja y una estrecha y alta.
    TAMANOS = (
        TAMANO_VENTANA,
        (_ANCHO_MINIMO, _ALTO_MINIMO),
        (1920, 1080),
        (1900, 700),
        (_ANCHO_MINIMO, 1600),
    )

    def abrir_panel_de(
        self, ancho: int, alto: int, pestana: str
    ) -> DibujoDelPanelLateral:
        """Crea el panel de una ventana de ese tamaño, lo abre y dibuja ``pestana``."""
        self.crear_panel(ancho, alto)
        self.pulsar_boton_del_panel()
        self.elegir_pestana(pestana)
        return self.dibujar_panel()

    def test_a_cualquier_tamano_todo_se_dibuja_dentro_del_panel(self) -> None:
        """Comprueba que nada de las tres pestañas se sale del fondo del panel.

        El mundo es el completo, a mitad de una acción, para que haya filas de
        todas las clases y una barra de progreso. El borde izquierdo del panel
        no cuenta: es una línea de arriba abajo que pygame dibuja hasta el
        punto final incluido, un píxel por debajo del fondo.
        """
        self.mundo = crear_mundo_completo()
        self.mundo.avanzar_hasta(4)
        for ancho, alto in self.TAMANOS:
            for pestana in ("Plan", "Objetivos", "Objetos"):
                with self.subTest(ancho=ancho, alto=alto, pestana=pestana):
                    dibujo = self.abrir_panel_de(ancho, alto, pestana)

                    fondo = dibujo.fondo()
                    borde, *_ = dibujo.lineas
                    for parte in dibujo.partes_visibles:
                        if parte != borde:
                            self.assertTrue(fondo.contains(parte), parte)

    def test_a_cualquier_tamano_el_panel_queda_encima_del_panel_de_control(
        self,
    ) -> None:
        """Comprueba que el panel llega justo hasta donde empiezan los controles."""
        for ancho, alto in self.TAMANOS:
            with self.subTest(ancho=ancho, alto=alto):
                fondo = self.abrir_panel_de(ancho, alto, "Plan").fondo()

                self.assertEqual(fondo.right, ancho)
                self.assertEqual(fondo.bottom, alto - self.alto_panel_control)

    def test_en_la_ventana_mas_pequena_las_etiquetas_se_ven_enteras(self) -> None:
        """Comprueba que el botón y las pestañas no se acortan con la ventana mínima.

        El botón no tiene un ancho mínimo propio, pero su letra sí tiene un
        tamaño mínimo: con la ventana al mínimo es cuando menos sitio le queda.
        """
        self.crear_panel(_ANCHO_MINIMO, _ALTO_MINIMO)

        cerrado, _ = self.dibujar_panel().boton()
        self.pulsar_boton_del_panel()
        dibujo = self.dibujar_panel()
        abierto, _ = dibujo.boton()

        self.assertEqual(cerrado, "Mostrar panel")
        self.assertEqual(abierto, "Ocultar panel")
        self.assertEqual(list(dibujo.pestanas()), ["Plan", "Objetivos", "Objetos"])

    def test_en_la_ventana_por_defecto_el_panel_mide_su_ancho_de_diseno(self) -> None:
        """Comprueba que el panel mide 420 píxeles con la escala 1.

        Son tres décimas del ancho de la ventana por defecto.
        """
        fondo = self.abrir_panel_de(*TAMANO_VENTANA, "Plan").fondo()

        self.assertEqual(fondo.width, 420)

    def test_en_una_ventana_mas_ancha_con_la_misma_escala_el_panel_mide_lo_mismo(
        self,
    ) -> None:
        """Comprueba que el ancho del panel depende de la escala, no del de la ventana.

        La segunda ventana tiene el alto de la ventana por defecto y más del doble
        de su ancho. Su escala es la misma, la que da el alto, así que el panel
        mide lo mismo en las dos.
        """
        normal = self.abrir_panel_de(*TAMANO_VENTANA, "Plan").fondo()

        ancha = self.abrir_panel_de(3000, _ALTO_POR_DEFECTO, "Plan").fondo()

        self.assertEqual(ancha.width, normal.width)

    def test_en_una_ventana_grande_el_panel_crece_con_su_texto(self) -> None:
        """Comprueba que el ancho del panel crece con la escala tanto como su texto.

        La primera ventana es la de por defecto, con escala 1, y la segunda mide
        el doble de ancho y de alto, con escala 2. Como el panel y su texto
        crecen con la escala, en una línea del panel tienen que caber casi tantas
        letras en las dos ventanas.
        """

        # Cuenta cuántas "m" caben en una línea del panel. Valdría cualquier letra,
        # porque se compara lo mismo en las dos ventanas, pero una letra ancha, como
        # la "m", se mide con menos error.
        def letras_por_linea(ancho: int, alto: int) -> float:
            lateral = PanelLateral(ancho, alto, 0)
            return lateral._rectangulo.width / lateral._fuente_texto.size("m")[0]

        normal = letras_por_linea(_ANCHO_POR_DEFECTO, _ALTO_POR_DEFECTO)
        grande = letras_por_linea(2 * _ANCHO_POR_DEFECTO, 2 * _ALTO_POR_DEFECTO)
        # Las dos cuentas no salen idénticas: los tamaños del texto se redondean, así
        # que el texto no crece exactamente lo mismo que el panel. Por eso se admite
        # que en la ventana grande quepan hasta un 10 % menos de letras.
        self.assertGreaterEqual(grande, 0.9 * normal)

    def test_al_cambiar_de_tamano_el_panel_sigue_abierto_y_en_su_pestana(self) -> None:
        """Comprueba que un cambio de tamaño recoloca el panel sin cerrarlo.

        La ventana le da su tamaño nuevo y el alto nuevo del panel de control.
        """
        self.pulsar_boton_del_panel()
        self.elegir_pestana("Objetos")
        ancho, alto = OTRO_TAMANO
        alto_panel_control = 120

        self.lateral._redimensionar(ancho, alto, alto_panel_control)

        self.ancho, self.alto = ancho, alto
        dibujo = self.dibujar_panel()
        fondo = dibujo.fondo()
        self.assertEqual(fondo.right, ancho)
        self.assertEqual(fondo.bottom, alto - alto_panel_control)
        self.assertEqual(dibujo.filas()[0].titulo, "dron1")

    def test_al_cambiar_de_tamano_el_panel_cerrado_sigue_cerrado(self) -> None:
        """Comprueba que un cambio de tamaño no abre el panel."""
        ancho, alto = OTRO_TAMANO

        self.lateral._redimensionar(ancho, alto, 120)

        self.ancho, self.alto = ancho, alto
        self.assertFalse(self.dibujar_panel().esta_abierto())

    def test_una_linea_de_la_cabecera_que_no_cabe_se_acorta(self) -> None:
        """Comprueba que un tiempo con muchas cifras no se sale del panel.

        El plan tiene una acción que empieza en t=1e60: el tiempo simulado no
        cabe en una línea, así que termina en puntos suspensivos.
        """
        dron = Dron("dron1", DEPOSITO, [])
        self.mundo = Mundo(
            acciones=[Mover(dron, DEPOSITO, LOCALIZACION1, 1e60, 1)],
            localizaciones=[DEPOSITO, LOCALIZACION1],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
        )
        self.mundo.verificar()

        dibujo = self.abrir_panel_de(_ANCHO_MINIMO, _ALTO_MINIMO, "Plan")

        tiempo = dibujo.cabecera()[0]
        self.assertTrue(tiempo.startswith("Tiempo: "))
        self.assertTrue(tiempo.endswith("..."))
        for _, rectangulo, _ in dibujo.textos:
            self.assertLessEqual(rectangulo.right, dibujo.fondo().right)

    def test_un_titulo_que_no_cabe_en_una_linea_se_parte_por_palabras(self) -> None:
        """Comprueba que un objetivo largo ocupa varias líneas sin perder palabras.

        En la ventana más pequeña la descripción del objetivo no cabe en una
        línea de la lista. Ninguna de las líneas en que se parte pasa de la
        lista por la derecha.
        """
        dibujo = self.abrir_panel_de(_ANCHO_MINIMO, _ALTO_MINIMO, "Objetivos")

        [fila] = dibujo.filas()
        lineas = [
            rectangulo
            for _, rectangulo, letra in dibujo.textos
            if letra == "texto" and dibujo.zona_lista.colliderect(rectangulo)
        ]
        self.assertEqual(
            fila.titulo, "La persona persona1 posee una caja con el contenido 'comida'"
        )
        self.assertGreater(len(lineas), 1)
        for linea in lineas:
            self.assertLessEqual(linea.right, dibujo.zona_lista.right)

    def test_un_detalle_que_no_cabe_en_una_linea_se_parte_por_palabras(self) -> None:
        """Comprueba que un detalle largo llena cada línea sin pasar de la lista.

        La persona necesita 40 contenidos, y la línea que los nombra no cabe en
        una. Partida, no pierde ninguno, ninguna línea pasa de la lista por la
        derecha y ninguna se corta antes de tiempo.
        """
        contenidos = [Contenido(f"c{numero}") for numero in range(10, 50)]
        persona = Persona("persona1", DEPOSITO, contenidos)
        self.mundo = Mundo(
            acciones=[],
            localizaciones=[DEPOSITO],
            drones=[],
            cajas=[],
            personas=[persona],
            contenidos=contenidos,
        )

        dibujo = self.abrir_panel_de(*TAMANO_VENTANA, "Objetos")

        [fila] = dibujo.filas()
        # La primera línea de detalle dice dónde está la persona y la última,
        # que no tiene ninguna caja.
        partidas = fila.detalles[1:-1]
        necesidades = ", ".join(contenido.nombre for contenido in contenidos)
        self.assertEqual(" ".join(partidas), f"Necesita: {necesidades}")
        self.assertGreater(len(partidas), 2)
        derecha = dibujo.zona_lista.right
        lineas = [
            (texto, rectangulo)
            for texto, rectangulo, _ in dibujo.textos
            if texto in partidas
        ]
        for _, rectangulo in lineas:
            self.assertLessEqual(rectangulo.right, derecha)
        # Las líneas de en medio solo tienen nombres de contenidos, todos igual
        # de largos: en lo que les sobra a la derecha no cabe uno más.
        for texto, rectangulo in lineas[1:-1]:
            ancho_de_un_nombre = rectangulo.width / len(texto.split())
            self.assertLess(derecha - rectangulo.right, ancho_de_un_nombre)

    def test_una_palabra_que_no_cabe_en_una_linea_se_acorta(self) -> None:
        """Comprueba que un nombre sin espacios más ancho que la lista se corta.

        No se puede partir por palabras, así que termina en puntos suspensivos y
        no pasa de la lista por la derecha.
        """
        dron = Dron("x" * 300, DEPOSITO, [])
        self.mundo = Mundo(
            acciones=[],
            localizaciones=[DEPOSITO],
            drones=[dron],
            cajas=[],
            personas=[],
            contenidos=[],
        )

        dibujo = self.abrir_panel_de(*TAMANO_VENTANA, "Objetos")

        [fila] = dibujo.filas()
        self.assertTrue(fila.titulo.startswith("xxx"))
        self.assertTrue(fila.titulo.endswith("..."))
        self.assertLessEqual(fila.rectangulo.right, dibujo.zona_lista.right)
