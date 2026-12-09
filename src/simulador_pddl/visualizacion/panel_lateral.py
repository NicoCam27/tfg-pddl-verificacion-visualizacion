from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from simulador_pddl.objetos.caja import Caja
from simulador_pddl.objetos.dron import Dron
from simulador_pddl.objetos.persona import Persona
from simulador_pddl.objetos.transportador import Transportador
from simulador_pddl.objetos.utilidades_objetos import _con_articulo, _con_preposicion_de
from simulador_pddl.simulacion.verificacion import InformeVerificacion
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
    _COLOR_TEXTO,
    _COLOR_TEXTO_CLARO,
    _COLOR_TRANSPORTADOR,
)
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _EN_EJECUCION,
    _FALLIDA,
    _INTERRUMPIDA,
    _LADO_MINIMO_PULSABLE,
    _SIN_EMPEZAR,
    _TERMINADA,
    Boton,
    _clase_accion,
    _describir_caja,
    _escala_ventana,
    _tamano_fuente,
    _truncar,
)

if TYPE_CHECKING:
    from simulador_pddl.acciones.accion import Accion
    from simulador_pddl.simulacion.simulacion import Simulacion
    from simulador_pddl.simulacion.verificacion import EstadoObjetivo
    from simulador_pddl.visualizacion.colores import _Color

# Los colores que solo usa el panel lateral. Los que comparte con otras partes de
# la ventana están en colores.py.
_COLOR_FONDO_PANEL = (225, 225, 230)
_COLOR_BORDE_PANEL = (150, 150, 150)
_COLOR_TEXTO_DETALLE = (80, 80, 85)
_COLOR_BARRA_LISTA = (200, 200, 205)
_COLOR_MANDO_LISTA = (130, 130, 140)
_COLOR_PESTANA = (200, 200, 207)
_COLOR_PESTANA_ELEGIDA = (245, 245, 248)
_COLOR_FILA_BAJO_RATON = (240, 240, 245)

# Los dos estados del plan mientras no ha terminado ni ha fallado ninguna acción.
# No son veredictos: el de un plan sin terminar sería siempre "INCOMPLETO". Está sin
# empezar en el instante 0, antes de que empiece ninguna acción, y después, en curso.
_PLAN_SIN_EMPEZAR = "SIN EMPEZAR"
_EN_CURSO = "EN CURSO"

# El color de cada estado del plan.
_COLORES_ESTADO: dict[str, _Color] = {
    _PLAN_SIN_EMPEZAR: _COLOR_PENDIENTE,
    _EN_CURSO: (110, 110, 120),
    InformeVerificacion.VALIDO: _COLOR_EXITO,
    InformeVerificacion.NO_RESUELVE: _COLOR_AVISO,
    InformeVerificacion.EJECUTABLE: _COLOR_NEUTRO,
    InformeVerificacion.NO_EJECUTABLE: _COLOR_FALLO,
}

# Cómo va cada objetivo, que se muestra con su color. Un objetivo que todavía no
# se ha cumplido no cuenta como no logrado mientras el plan puede seguir: está
# pendiente hasta que el plan termina o falla.
_PENDIENTE = "pendiente"
_CUMPLIDO = "cumplido"
_ROTO = "roto"
_NO_LOGRADO = "no logrado"

_COLORES_OBJETIVO: dict[str, _Color] = {
    _PENDIENTE: _COLOR_PENDIENTE,
    _CUMPLIDO: _COLOR_EXITO,
    _ROTO: _COLOR_AVISO,
    _NO_LOGRADO: _COLOR_FALLO,
}

# El color de cada estado de una acción del plan (ver _clase_accion()).
_COLORES_ACCION: dict[str, _Color] = {
    _SIN_EMPEZAR: _COLOR_PENDIENTE,
    _EN_EJECUCION: _COLOR_NEUTRO,
    _TERMINADA: _COLOR_EXITO,
    _INTERRUMPIDA: _COLOR_AVISO,
    _FALLIDA: _COLOR_FALLO,
}

# Las pestañas del panel, en el orden en que aparecen. Cada una muestra una lista.
_PESTANA_PLAN = "Plan"
_PESTANA_OBJETIVOS = "Objetivos"
_PESTANA_OBJETOS = "Objetos"
_PESTANAS = (_PESTANA_PLAN, _PESTANA_OBJETIVOS, _PESTANA_OBJETOS)

# Lo que dice cada pestaña cuando no tiene nada que listar. La de objetos no muestra
# las localizaciones, así que no puede decir que no hay objetos.
_AVISO_SIN_ACCIONES = "El plan no tiene acciones."
_AVISO_SIN_OBJETIVOS = (
    "El problema no tiene objetivos, así que solo se comprueba que el plan se ejecuta."
)
_AVISO_SIN_OBJETOS = "No hay drones, transportadores, cajas ni personas."

# Espacio entre las líneas de texto del panel, en píxeles.
_INTERLINEADO = 6

# Medidas fijas del dibujo, en píxeles.
# Grosor de las líneas del panel: su borde izquierdo y la línea bajo las pestañas.
_GROSOR_LINEA_PANEL = 2
_RADIO_ESQUINA_PESTANA = 6
_RADIO_ESQUINA_ESTADO = 6
# Radio de las esquinas del fondo de una fila bajo el ratón y del cuadrado de
# color con que empieza cada fila.
_RADIO_ESQUINA_FILA = 4
_RADIO_ESQUINA_CUADRADO_FILA = 3


def _estado_del_plan(simulacion: Simulacion, informe: InformeVerificacion) -> str:
    """Devuelve el estado del plan que muestra el panel.

    Si el plan ha terminado o ha fallado una acción, es el veredicto del informe.
    Si no, es ``"SIN EMPEZAR"`` en el instante 0, mientras no ha empezado ninguna
    acción (al abrir la ventana y al reiniciar), y ``"EN CURSO"`` después.
    """
    if not informe.ejecutable or informe.completado:
        return informe.veredicto
    if simulacion._tiempo_simulacion == 0 and not any(
        accion.iniciada for accion in simulacion._acciones
    ):
        return _PLAN_SIN_EMPEZAR
    return _EN_CURSO


def _texto_tiempo(simulacion: Simulacion) -> str:
    """Devuelve el tiempo simulado, p. ej. ``"Tiempo: 1.50 s"``."""
    return f"Tiempo: {simulacion._tiempo_simulacion:.2f} s"


def _texto_objetivos(informe: InformeVerificacion) -> str:
    """Devuelve cuántos objetivos se cumplen, p. ej. ``"Objetivos cumplidos: 1/2"``."""
    if not informe.tiene_objetivos:
        return "Sin objetivos"
    cumplidos = len(informe.objetivos_cumplidos)
    return f"Objetivos cumplidos: {cumplidos}/{len(informe.estados_objetivos)}"


def _clase_objetivo(estado: EstadoObjetivo, informe: InformeVerificacion) -> str:
    """Devuelve cómo va un objetivo: pendiente, cumplido, roto o no logrado.

    Un objetivo que se cumple está cumplido, y uno que se cumplió y después se
    deshizo está roto, aunque el plan haya terminado. Uno que nunca se ha cumplido
    está pendiente mientras el plan no ha terminado ni ha fallado, y no logrado
    después.
    """
    if estado.cumplido:
        return _CUMPLIDO
    if estado.roto_en is not None:
        return _ROTO
    if informe.ejecutable and not informe.completado:
        return _PENDIENTE
    return _NO_LOGRADO


def _detalles_objetivo(estado: EstadoObjetivo, clase: str) -> list[str]:
    """Devuelve las líneas que se muestran debajo de un objetivo.

    La primera dice cuándo se cumplió o se rompió, o que todavía no se ha cumplido.
    Si no se cumple, la segunda dice por qué en el instante actual (``"Ahora: ..."``).
    """
    if clase == _PENDIENTE:
        tiempos = "todavía no se ha cumplido"
    else:
        tiempos = estado._texto_tiempos()
    detalles = [_con_mayuscula(tiempos)]

    if estado.explicacion_fallo is not None:
        detalles.append(f"Ahora: {estado.explicacion_fallo}")
    return detalles


def _detalles_accion(accion: Accion, error: str | None) -> list[str]:
    """Devuelve las líneas que se muestran debajo de una acción.

    La primera dice con qué objetos se hace, y la segunda, cuándo empieza y
    termina. Si la acción falló, ``error`` es su mensaje, y la tercera lo muestra.
    """
    detalles = [
        ", ".join(objeto.nombre for objeto in accion.objetos.values()),
        f"De t={accion.inicio_sim:.2f}s a t={accion.tiempo_fin:.2f}s",
    ]
    if error is not None:
        detalles.append(f"Falló: {error}")
    return detalles


def _detalles_dron(dron: Dron) -> list[str]:
    """Devuelve las líneas que se muestran debajo de un dron.

    Dicen dónde está y, por cada brazo, lo que sujeta: una caja, un transportador
    o nada.
    """
    detalles = [f"En {dron.localizacion.nombre}"]
    for brazo in dron.brazos:
        if brazo.caja is not None:
            sujeta = _describir_caja(brazo.caja)
        elif brazo.transportador is not None:
            sujeta = brazo.transportador.nombre
        else:
            sujeta = "vacío"
        detalles.append(f"Brazo {brazo.nombre}: {sujeta}")
    return detalles


def _detalles_transportador(transportador: Transportador) -> list[str]:
    """Devuelve las líneas que se muestran debajo de un transportador.

    Dicen dónde está, qué dron lo lleva y con qué brazo, y las cajas que tiene
    dentro, junto a cuántas son y su capacidad. Mientras se mete o se saca una
    caja, otra línea la nombra: ocupa un hueco sin estar dentro.
    """
    propietario = transportador.propietario_actual
    brazo = transportador.brazo_actual
    # El dron y el brazo se ponen y se quitan a la vez: se comprueban los dos
    # para que mypy sepa que ninguno es None.
    if propietario is None or brazo is None:
        llevado = "No lo lleva ningún dron"
    else:
        llevado = f"Lo lleva {_con_articulo(propietario)} con {_con_articulo(brazo)}"
    cajas = transportador.cajas_dentro
    nombres_cajas = ", ".join(_describir_caja(caja) for caja in cajas)
    lineas = [
        f"En {transportador.localizacion.nombre}",
        llevado,
        f"Cajas ({len(cajas)}/{transportador.capacidad}): {nombres_cajas or 'ninguna'}",
    ]
    for titulo, cajas_en_curso in (
        ("Entrando", transportador.cajas_entrantes),
        ("Saliendo", transportador.cajas_salientes),
    ):
        if cajas_en_curso:
            nombres = ", ".join(_describir_caja(caja) for caja in cajas_en_curso)
            lineas.append(f"{titulo}: {nombres}")
    return lineas


def _detalles_caja(caja: Caja) -> list[str]:
    """Devuelve las líneas que se muestran debajo de una caja.

    Dicen quién la tiene (un dron, un transportador o la persona a la que se
    entregó), o que está disponible si no la tiene nadie, y dónde está.
    """
    propietario = caja.propietario_actual
    if isinstance(propietario, Dron):
        estado = f"La lleva {_con_articulo(propietario)}"
    elif isinstance(propietario, Transportador):
        estado = f"Dentro {_con_preposicion_de(_con_articulo(propietario))}"
    elif isinstance(propietario, Persona):
        estado = f"Entregada a {_con_articulo(propietario)}"
    else:
        estado = "Disponible"
    return [estado, f"En {caja.localizacion.nombre}"]


def _detalles_persona(persona: Persona) -> list[str]:
    """Devuelve las líneas que se muestran debajo de una persona.

    Dicen dónde está, lo que todavía necesita y las cajas que se le han entregado.
    """
    necesidades = ", ".join(necesidad.nombre for necesidad in persona.necesidades)
    cajas = ", ".join(_describir_caja(caja) for caja in persona.cajas_poseidas)
    return [
        f"En {persona.localizacion.nombre}",
        f"Necesita: {necesidades}" if necesidades else "No necesita nada",
        f"Tiene: {cajas}" if cajas else "No tiene ninguna caja",
    ]


def _con_mayuscula(texto: str) -> str:
    """Devuelve ``texto`` con la primera letra en mayúscula."""
    return texto[:1].upper() + texto[1:]


def _partir_en_lineas(fuente: pygame.font.Font, texto: str, ancho: int) -> list[str]:
    """Parte ``texto`` en líneas de ``ancho`` píxeles como mucho, por palabras.

    Una palabra que no cabe sola en una línea se acorta con ``_truncar()``.
    """
    lineas: list[str] = []
    linea = ""
    for palabra in texto.split():
        candidata = f"{linea} {palabra}" if linea else palabra
        if fuente.size(candidata)[0] <= ancho:
            linea = candidata
            continue
        if linea:
            lineas.append(linea)
        linea = _truncar(fuente, palabra, ancho)
    if linea:
        lineas.append(linea)
    return lineas


class PanelLateral:
    """PanelLateral es el panel plegable del lado derecho de la ventana.

    Un botón en la esquina superior derecha lo abre y lo cierra. Abierto, ocupa una
    franja a la derecha, encima del panel de control, y el renderizador le deja
    ese ancho libre para no dibujar el mundo debajo.

    Arriba muestra el tiempo simulado, el estado del plan, con su color, y cuántos
    objetivos se cumplen. Debajo, tres pestañas, cada una con una lista:

    * La del plan tiene sus acciones, numeradas, cada una con el color de cómo va,
      sus objetos, cuándo empieza y termina y, mientras se ejecuta, una barra con
      lo que ha avanzado. Al pulsar una, la simulación salta a su inicio.
    * La de objetivos tiene cada objetivo con el color de cómo va, cuándo se
      cumplió o se rompió y, si no se cumple, por qué.
    * La de objetos tiene los drones, los transportadores, las cajas y las
      personas, agrupados por tipo y con el color que tienen en el mundo, cada uno
      con dónde está y lo que lleva, tiene o necesita.

    Cuando la lista no cabe, se desplaza con la rueda del ratón o con la barra de
    su derecha, que se puede pulsar para saltar a un punto o arrastrar.

    Args:
        ancho_ventana: El ancho de la ventana, en píxeles.
        alto_ventana: El alto de la ventana, en píxeles.
        alto_panel_control: El alto del panel de control, en píxeles.
    """

    def __init__(
        self, ancho_ventana: int, alto_ventana: int, alto_panel_control: int
    ) -> None:
        self._abierto = False
        self._boton = Boton("Mostrar panel")
        self._pestana = _PESTANA_PLAN

        # Cuántos píxeles se ha desplazado la lista hacia arriba, con la rueda del
        # ratón o con la barra, y si se está arrastrando la barra.
        self._desplazamiento = 0
        self._arrastrando = False
        # La zona de la lista, la de su barra y el alto de la lista entera. Los pone
        # _dibujar_panel(), porque solo se conocen al dibujar: la lista empieza
        # debajo de la cabecera (el tiempo, el estado del plan, los objetivos y las
        # pestañas), y su alto cambia con lo que muestra en cada momento.
        self._zona_lista = pygame.Rect(0, 0, 0, 0)
        self._barra_lista = pygame.Rect(0, 0, 0, 0)
        self._alto_lista = 0
        # También los pone _dibujar_panel(): dónde está cada pestaña y, con la del
        # plan elegida, dónde está la fila de cada acción, para saber qué se pulsa.
        self._rectangulos_pestanas: dict[str, pygame.Rect] = {}
        self._filas_plan: list[tuple[pygame.Rect, Accion]] = []

        # Los pone _redimensionar(), a partir del tamaño de la ventana.
        self._rectangulo: pygame.Rect
        self._margen: int
        self._desplazamiento_por_unidad_rueda: int
        self._ancho_barra: int
        self._fuente_texto: pygame.font.Font
        self._fuente_detalle: pygame.font.Font
        self._fuente_estado: pygame.font.Font

        self._redimensionar(ancho_ventana, alto_ventana, alto_panel_control)

    def __repr__(self) -> str:
        return f"PanelLateral(abierto={self._abierto!r}, pestana={self._pestana!r})"

    # ------------------------------------------------------------------
    # Tamaño y disposición
    # ------------------------------------------------------------------

    def _redimensionar(
        self, ancho_ventana: int, alto_ventana: int, alto_panel_control: int
    ) -> None:
        """Coloca el panel y su botón para una ventana de ese tamaño.

        Lo llama ``__init__()`` y, después, ``_ejecutar_ventana()`` cada vez que
        cambia el tamaño de la ventana. Las medidas se escalan con la escala de la
        ventana, como las del panel de control. El botón y las pestañas miden al
        menos ``_LADO_MINIMO_PULSABLE`` de alto, y las fuentes no bajan del mínimo
        de ``_tamano_fuente()``.
        """
        escala = _escala_ventana(ancho_ventana, alto_ventana)
        self._margen = int(12 * escala)
        self._desplazamiento_por_unidad_rueda = int(40 * escala)
        self._ancho_barra = int(10 * escala)

        # El ancho del panel es, como sus demás medidas, un valor de diseño escalado:
        # 420 píxeles a escala 1, 30 % del ancho por defecto de la ventana.
        # Así crece con su texto.
        ancho_panel = int(420 * escala)
        self._rectangulo = pygame.Rect(
            ancho_ventana - ancho_panel,
            0,
            ancho_panel,
            alto_ventana - alto_panel_control,
        )

        ancho_boton = int(160 * escala)
        alto_boton = max(_LADO_MINIMO_PULSABLE, int(34 * escala))
        tamano_fuente_boton = _tamano_fuente(21, escala)
        tamano_fuente_texto = _tamano_fuente(21, escala)
        tamano_fuente_detalle = _tamano_fuente(18, escala)
        tamano_fuente_estado = _tamano_fuente(26, escala)

        self._boton._colocar(
            ancho_ventana - self._margen - ancho_boton,
            self._margen,
            ancho_boton,
            alto_boton,
            tamano_fuente_boton,
        )

        self._fuente_texto = pygame.font.SysFont(None, tamano_fuente_texto)
        self._fuente_detalle = pygame.font.SysFont(None, tamano_fuente_detalle)
        self._fuente_estado = pygame.font.SysFont(None, tamano_fuente_estado)

    # ------------------------------------------------------------------
    # Eventos
    # ------------------------------------------------------------------

    def _gestionar_evento(self, evento: pygame.event.Event) -> bool:
        """Atiende ``evento``: el botón, las pestañas y el desplazamiento de la lista.

        Un clic izquierdo en el botón abre o cierra el panel. Con el panel abierto,
        un clic izquierdo en una pestaña muestra su lista, la rueda del ratón sobre
        la lista la desplaza, y un clic izquierdo en su barra la lleva a ese punto.
        Si se mantiene pulsado, la lista sigue al ratón hasta que se suelta, aunque
        se salga de la barra. Un clic en una acción del plan no lo atiende este
        método, sino ``_accion_pulsada()``.

        Returns:
            ``True`` si el panel se ha abierto o cerrado, que es cuando cambia el
            ancho que ocupa, ``False`` en otro caso.
        """
        if self._boton._pulsado(evento):
            self._abierto = not self._abierto
            self._boton._texto = "Ocultar panel" if self._abierto else "Mostrar panel"
            self._arrastrando = False
            return True

        clic_izquierdo = (
            evento.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)
            and evento.button == pygame.BUTTON_LEFT
        )
        if clic_izquierdo and evento.type == pygame.MOUSEBUTTONDOWN and self._abierto:
            for pestana, rectangulo in self._rectangulos_pestanas.items():
                if rectangulo.collidepoint(evento.pos):
                    self._elegir_pestana(pestana)
                    return False

        if (
            clic_izquierdo
            and evento.type == pygame.MOUSEBUTTONDOWN
            and self._abierto
            and self._lista_desborda
            and self._barra_lista.collidepoint(evento.pos)
        ):
            self._arrastrando = True
            self._saltar_a(evento.pos[1])
        elif clic_izquierdo and evento.type == pygame.MOUSEBUTTONUP:
            self._arrastrando = False
        elif (
            evento.type == pygame.MOUSEMOTION
            and self._arrastrando
            # Mientras se arrastra, el plan sigue avanzando, y la lista puede
            # encoger hasta caber y quedarse sin barra.
            and self._lista_desborda
        ):
            self._saltar_a(evento.pos[1])
        elif (
            self._abierto
            and evento.type == pygame.MOUSEWHEEL
            and self._zona_lista.collidepoint(pygame.mouse.get_pos())
        ):
            # La rueda hacia arriba da un valor positivo, y sube la lista hacia
            # su principio.
            self._desplazar(-evento.y * self._desplazamiento_por_unidad_rueda)
        return False

    def _accion_pulsada(self, evento: pygame.event.Event) -> Accion | None:
        """Devuelve la acción de la lista del plan que pulsa ``evento``, o ``None``.

        Solo cuenta un clic izquierdo con el panel abierto y dentro de la zona de la
        lista: una fila que el desplazamiento deja fuera de la zona no se ve, así
        que no se puede pulsar.
        """
        if not (
            self._abierto
            and evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == pygame.BUTTON_LEFT
            and self._zona_lista.collidepoint(evento.pos)
        ):
            return None
        for fila, accion in self._filas_plan:
            if fila.collidepoint(evento.pos):
                return accion
        return None

    def _elegir_pestana(self, pestana: str) -> None:
        """Muestra la lista de ``pestana``, desde su principio.

        Las filas del plan se olvidan hasta que se vuelva a dibujar su lista, para
        que un clic no elija una acción que ya no se ve.
        """
        self._pestana = pestana
        self._desplazamiento = 0
        self._filas_plan = []

    # ------------------------------------------------------------------
    # Desplazamiento de la lista
    # ------------------------------------------------------------------

    def _desplazar(self, pixeles: int) -> None:
        """Desplaza la lista ``pixeles`` hacia arriba, sin salirse de ella."""
        self._desplazamiento = max(
            0, min(self._desplazamiento_maximo, self._desplazamiento + pixeles)
        )

    def _saltar_a(self, y: int) -> None:
        """Desplaza la lista para que el mando de su barra quede centrado en ``y``.

        Solo se llama cuando la lista no cabe en su zona, así que el mando es más
        corto que la barra y tiene recorrido.
        """
        mando = self._mando_lista
        recorrido = self._barra_lista.height - mando.height
        # Dónde quedaría el borde de arriba del mando con su centro en la coordenada y,
        # como fracción de su recorrido: 0 arriba del todo y 1 abajo del todo.
        fraccion = (y - self._barra_lista.y - mando.height / 2) / recorrido
        # Un clic cerca de un extremo de la barra, o un arrastre fuera de ella, da
        # una fracción menor que 0 o mayor que 1, y se lleva al extremo más cercano.
        fraccion = max(0.0, min(1.0, fraccion))
        # La lista baja la misma fracción de su desplazamiento máximo. Es lo contrario
        # de _mando_lista, que sitúa el mando a partir del desplazamiento.
        self._desplazamiento = round(fraccion * self._desplazamiento_maximo)

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------

    def _dibujar(self, pantalla: pygame.Surface, simulacion: Simulacion) -> None:
        """Dibuja el botón y, si el panel está abierto, el panel entero."""
        if self._abierto:
            self._dibujar_panel(pantalla, simulacion)
        self._boton._dibujar(pantalla)

    def _dibujar_panel(self, pantalla: pygame.Surface, simulacion: Simulacion) -> None:
        """Dibuja el fondo del panel, la cabecera, las pestañas y la lista elegida."""
        pygame.draw.rect(pantalla, _COLOR_FONDO_PANEL, self._rectangulo)
        pygame.draw.line(
            pantalla,
            _COLOR_BORDE_PANEL,
            self._rectangulo.topleft,
            self._rectangulo.bottomleft,
            _GROSOR_LINEA_PANEL,
        )

        informe = simulacion._crear_informe()
        x = self._rectangulo.x + self._margen
        ancho_texto = self._rectangulo.width - 2 * self._margen
        # La altura a la que se dibuja el siguiente elemento: cada uno la baja
        # hasta debajo de sí mismo.
        y = self._boton._rectangulo.bottom + self._margen

        # El tiempo simulado
        y = self._dibujar_linea(pantalla, _texto_tiempo(simulacion), x, y, ancho_texto)
        # El estado del plan
        y = self._dibujar_estado(
            pantalla, _estado_del_plan(simulacion, informe), x, y, ancho_texto
        )
        # Cuántos objetivos se cumplen
        y = self._dibujar_linea(pantalla, _texto_objetivos(informe), x, y, ancho_texto)
        # Las pestañas
        y = self._dibujar_pestanas(pantalla, x, y, ancho_texto)

        # La lista de la pestaña elegida ocupa el resto del panel, salvo una franja a la
        # derecha para su barra. Solo se dibuja dentro de su zona, así que lo que
        # queda fuera al desplazarla no se ve. La franja se reserva siempre, aunque
        # la lista quepa y no haya barra: si dependiera de eso, al aparecer la barra
        # la lista se estrecharía, sus líneas se partirían de otra forma y podría
        # dejar de necesitarla.
        alto_zona = self._rectangulo.bottom - self._margen - y
        separacion = self._margen // 2
        self._zona_lista = pygame.Rect(
            x, y, ancho_texto - self._ancho_barra - separacion, alto_zona
        )
        self._barra_lista = pygame.Rect(
            self._zona_lista.right + separacion, y, self._ancho_barra, alto_zona
        )
        pantalla.set_clip(self._zona_lista)
        y_lista = self._zona_lista.y - self._desplazamiento
        if self._pestana == _PESTANA_PLAN:
            y_lista = self._dibujar_plan(pantalla, simulacion, x, y_lista)
        elif self._pestana == _PESTANA_OBJETIVOS:
            y_lista = self._dibujar_objetivos(pantalla, informe, x, y_lista)
        else:
            y_lista = self._dibujar_objetos(pantalla, simulacion, x, y_lista)
        pantalla.set_clip(None)

        # Lo que mide la lista cambia con la ejecución: si ha encogido, el
        # desplazamiento se ajusta para que no quede espacio vacío abajo.
        self._alto_lista = y_lista + self._desplazamiento - self._zona_lista.y
        self._desplazar(0)

        if self._lista_desborda:
            radio = self._ancho_barra // 2
            pygame.draw.rect(
                pantalla, _COLOR_BARRA_LISTA, self._barra_lista, border_radius=radio
            )
            pygame.draw.rect(
                pantalla, _COLOR_MANDO_LISTA, self._mando_lista, border_radius=radio
            )

    def _dibujar_pestanas(
        self, pantalla: pygame.Surface, x: int, y: int, ancho: int
    ) -> int:
        """Dibuja las pestañas en ``(x, y)`` y devuelve la ``y`` siguiente.

        Se reparten el ``ancho`` a partes iguales. La elegida es más clara y las
        demás, más oscuras. Debajo, una línea las separa de la lista.
        """
        alto = max(
            _LADO_MINIMO_PULSABLE, self._fuente_texto.get_height() + self._margen
        )
        for indice, pestana in enumerate(_PESTANAS):
            izquierda = x + ancho * indice // len(_PESTANAS)
            derecha = x + ancho * (indice + 1) // len(_PESTANAS)
            rectangulo = pygame.Rect(izquierda, y, derecha - izquierda, alto)
            self._rectangulos_pestanas[pestana] = rectangulo

            color = (
                _COLOR_PESTANA_ELEGIDA if pestana == self._pestana else _COLOR_PESTANA
            )
            pygame.draw.rect(
                pantalla,
                color,
                rectangulo,
                border_top_left_radius=_RADIO_ESQUINA_PESTANA,
                border_top_right_radius=_RADIO_ESQUINA_PESTANA,
            )
            texto = self._fuente_texto.render(
                _truncar(self._fuente_texto, pestana, rectangulo.width),
                True,
                _COLOR_TEXTO,
            )
            pantalla.blit(texto, texto.get_rect(center=rectangulo.center))

        fondo = y + alto
        pygame.draw.line(
            pantalla,
            _COLOR_BORDE_PANEL,
            (x, fondo),
            (x + ancho, fondo),
            _GROSOR_LINEA_PANEL,
        )
        return fondo + self._margen

    def _dibujar_plan(
        self, pantalla: pygame.Surface, simulacion: Simulacion, x: int, y: int
    ) -> int:
        """Dibuja las acciones del plan desde ``y`` y devuelve la ``y`` siguiente.

        Las acciones van en el orden del plan, numeradas desde 1. Guarda la fila de
        cada una, para saber cuál se pulsa.
        """
        self._filas_plan = []
        if not simulacion._acciones:
            return self._dibujar_aviso(pantalla, _AVISO_SIN_ACCIONES, x, y)
        for numero, accion in enumerate(simulacion._acciones, start=1):
            clase = _clase_accion(accion, simulacion)
            error = simulacion._error if clase == _FALLIDA else None
            progreso = None
            if clase == _EN_EJECUCION:
                progreso = accion._progreso(simulacion._tiempo_simulacion)
            fila = self._dibujar_fila(
                pantalla,
                _COLORES_ACCION[clase],
                f"{numero}. {type(accion).__name__}",
                _detalles_accion(accion, error),
                x,
                y,
                progreso=progreso,
                pulsable=True,
            )
            self._filas_plan.append((fila, accion))
            y = fila.bottom + self._margen
        return y

    def _dibujar_objetivos(
        self, pantalla: pygame.Surface, informe: InformeVerificacion, x: int, y: int
    ) -> int:
        """Dibuja los objetivos desde ``y`` y devuelve la ``y`` siguiente."""
        if not informe.estados_objetivos:
            return self._dibujar_aviso(pantalla, _AVISO_SIN_OBJETIVOS, x, y)
        for estado in informe.estados_objetivos:
            clase = _clase_objetivo(estado, informe)
            fila = self._dibujar_fila(
                pantalla,
                _COLORES_OBJETIVO[clase],
                _con_mayuscula(estado.objetivo._describir()),
                _detalles_objetivo(estado, clase),
                x,
                y,
            )
            y = fila.bottom + self._margen
        return y

    def _dibujar_objetos(
        self, pantalla: pygame.Surface, simulacion: Simulacion, x: int, y: int
    ) -> int:
        """Dibuja los objetos desde ``y`` y devuelve la ``y`` siguiente.

        Van agrupados por tipo, cada grupo con un título y el número de objetos.
        Un tipo sin objetos no se muestra, como los transportadores en un problema
        que no los tiene. Las cajas entregadas y las personas que ya no necesitan
        nada llevan el color más oscuro que tienen en el mundo.
        """
        grupos = [
            (
                "Drones",
                [
                    (dron.nombre, _COLOR_DRON, _detalles_dron(dron))
                    for dron in simulacion._drones
                ],
            ),
            (
                "Transportadores",
                [
                    (
                        transportador.nombre,
                        _COLOR_TRANSPORTADOR,
                        _detalles_transportador(transportador),
                    )
                    for transportador in simulacion._todos_los_transportadores
                ],
            ),
            (
                "Cajas",
                [
                    (
                        _describir_caja(caja),
                        _COLOR_CAJA_ENTREGADA
                        if caja.estado == Caja.ENTREGADA
                        else _COLOR_CAJA,
                        _detalles_caja(caja),
                    )
                    for caja in simulacion._cajas
                ],
            ),
            (
                "Personas",
                [
                    (
                        persona.nombre,
                        _COLOR_PERSONA
                        if persona.necesidades
                        else _COLOR_PERSONA_NECESIDADES_CUBIERTAS,
                        _detalles_persona(persona),
                    )
                    for persona in simulacion._personas
                ],
            ),
        ]
        if not any(filas for _, filas in grupos):
            return self._dibujar_aviso(pantalla, _AVISO_SIN_OBJETOS, x, y)
        for titulo, filas in grupos:
            if not filas:
                continue
            y = self._dibujar_linea(
                pantalla, f"{titulo} ({len(filas)})", x, y, self._zona_lista.width
            )
            for nombre, color, detalles in filas:
                fila = self._dibujar_fila(pantalla, color, nombre, detalles, x, y)
                y = fila.bottom + self._margen
        return y

    def _dibujar_aviso(
        self, pantalla: pygame.Surface, texto: str, x: int, y: int
    ) -> int:
        """Dibuja ``texto`` en ``(x, y)`` y devuelve la ``y`` siguiente.

        Es lo que muestra una pestaña que no tiene nada que listar, para que su
        lista no quede en blanco. Se parte en líneas, porque el panel es estrecho.
        """
        for linea in _partir_en_lineas(
            self._fuente_texto, texto, self._zona_lista.width
        ):
            superficie = self._fuente_texto.render(linea, True, _COLOR_TEXTO_DETALLE)
            pantalla.blit(superficie, (x, y))
            y += superficie.get_height()
        return y + _INTERLINEADO

    def _dibujar_fila(
        self,
        pantalla: pygame.Surface,
        color: _Color,
        titulo: str,
        detalles: list[str],
        x: int,
        y: int,
        *,
        progreso: float | None = None,
        pulsable: bool = False,
    ) -> pygame.Rect:
        """Dibuja una fila de una lista en ``(x, y)`` y devuelve lo que ocupa.

        A la izquierda, un cuadrado de ``color``. A su derecha, ``titulo`` y, debajo,
        en letra más pequeña, los ``detalles``. Si se da ``progreso``, de 0 a 1,
        debajo va una barra con esa parte rellena. Si la fila es ``pulsable`` y el
        ratón está encima, se dibuja sobre un fondo más claro, para que se vea que
        se puede pulsar.
        """
        lado = self._fuente_texto.get_height()
        x_texto = x + lado + self._margen // 2
        ancho = self._zona_lista.right - x_texto
        superficies = [
            self._fuente_texto.render(linea, True, _COLOR_TEXTO)
            for linea in _partir_en_lineas(self._fuente_texto, titulo, ancho)
        ]
        for detalle in detalles:
            superficies += [
                self._fuente_detalle.render(linea, True, _COLOR_TEXTO_DETALLE)
                for linea in _partir_en_lineas(self._fuente_detalle, detalle, ancho)
            ]

        # El alto de la fila se calcula antes de dibujarla porque el fondo de la
        # fila bajo el ratón va debajo de todo y se dibuja primero.
        alto_barra = self._margen // 2
        alto = sum(superficie.get_height() for superficie in superficies)
        if progreso is not None:
            alto += alto_barra + _INTERLINEADO
        fila = pygame.Rect(x, y, self._zona_lista.right - x, alto)

        raton = pygame.mouse.get_pos()
        if (
            pulsable
            and fila.collidepoint(raton)
            and self._zona_lista.collidepoint(raton)
        ):
            pygame.draw.rect(
                pantalla,
                _COLOR_FILA_BAJO_RATON,
                fila.inflate(0, self._margen // 2),
                border_radius=_RADIO_ESQUINA_FILA,
            )

        pygame.draw.rect(
            pantalla,
            color,
            (x, y, lado, lado),
            border_radius=_RADIO_ESQUINA_CUADRADO_FILA,
        )
        for superficie in superficies:
            pantalla.blit(superficie, (x_texto, y))
            y += superficie.get_height()

        if progreso is not None:
            barra = pygame.Rect(x_texto, y + _INTERLINEADO, ancho, alto_barra)
            pygame.draw.rect(pantalla, _COLOR_BARRA_LISTA, barra)
            pygame.draw.rect(
                pantalla,
                color,
                (barra.x, barra.y, int(barra.width * progreso), barra.h),
            )
        return fila

    def _dibujar_estado(
        self, pantalla: pygame.Surface, estado: str, x: int, y: int, ancho: int
    ) -> int:
        """Dibuja ``estado`` en blanco sobre su color y devuelve la ``y`` siguiente.

        El recuadro ocupa todo el ``ancho`` y el texto va centrado dentro.
        """
        texto = self._fuente_estado.render(
            _truncar(self._fuente_estado, estado, ancho - 2 * self._margen),
            True,
            _COLOR_TEXTO_CLARO,
        )
        fondo = pygame.Rect(x, y, ancho, texto.get_height() + self._margen)
        pygame.draw.rect(
            pantalla,
            _COLORES_ESTADO[estado],
            fondo,
            border_radius=_RADIO_ESQUINA_ESTADO,
        )
        pantalla.blit(texto, texto.get_rect(center=fondo.center))
        return fondo.bottom + _INTERLINEADO

    def _dibujar_linea(
        self, pantalla: pygame.Surface, texto: str, x: int, y: int, ancho: int
    ) -> int:
        """Dibuja una línea de texto en ``(x, y)`` y devuelve la ``y`` siguiente."""
        superficie = self._fuente_texto.render(
            _truncar(self._fuente_texto, texto, ancho), True, _COLOR_TEXTO
        )
        pantalla.blit(superficie, (x, y))
        return y + superficie.get_height() + _INTERLINEADO

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def _ancho_ocupado(self) -> int:
        """El ancho que ocupa el panel, en píxeles: 0 si está cerrado."""
        return self._rectangulo.width if self._abierto else 0

    @property
    def _ancho_esquina(self) -> int:
        """El ancho de la esquina que ocupa el botón sobre el mundo, en píxeles.

        Con el panel cerrado, el botón queda encima del mundo, en la esquina
        superior derecha, y la esquina incluye un margen a cada lado. Con el panel
        abierto, queda dentro del panel y no ocupa nada del mundo: vale 0.
        """
        if self._abierto:
            return 0
        return self._boton._rectangulo.width + 2 * self._margen

    @property
    def _desplazamiento_maximo(self) -> int:
        """Lo que sobra de la lista por debajo de su zona, en píxeles: 0 si cabe."""
        return max(0, self._alto_lista - self._zona_lista.height)

    @property
    def _lista_desborda(self) -> bool:
        """Si la lista no cabe entera en su zona, y por eso tiene barra."""
        return self._desplazamiento_maximo > 0

    @property
    def _mando_lista(self) -> pygame.Rect:
        """El mando de la barra de la lista, en la posición del desplazamiento.

        La parte de la barra que ocupa es la misma que la parte de la lista que se ve:
        si se ve la mitad de la lista, el mando mide la mitad de la barra. Tiene un alto
        mínimo para que se pueda pulsar. Solo tiene sentido cuando la lista no cabe en
        su zona.
        """
        barra = self._barra_lista
        # Nunca menos de dos anchos de barra. Se multiplica antes de dividir porque,
        # con la división entera, la fracción sola daría 0.
        alto = max(
            self._ancho_barra * 2,
            barra.height * self._zona_lista.height // self._alto_lista,
        )
        # Lo que el mando puede bajar dentro de la barra. Baja la misma fracción de
        # ese recorrido que la lista ha bajado de su desplazamiento máximo.
        recorrido = barra.height - alto
        y = barra.y + recorrido * self._desplazamiento // self._desplazamiento_maximo
        return pygame.Rect(barra.x, y, barra.width, alto)
