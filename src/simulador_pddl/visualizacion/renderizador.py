from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from simulador_pddl.acciones import Mover, MoverTransportador
from simulador_pddl.objetos import Caja
from simulador_pddl.visualizacion.colores import (
    _COLOR_BORDE,
    _COLOR_CAJA,
    _COLOR_CAJA_ENTREGADA,
    _COLOR_DRON,
    _COLOR_PERSONA,
    _COLOR_PERSONA_NECESIDADES_CUBIERTAS,
    _COLOR_TEXTO,
    _COLOR_TEXTO_CLARO,
    _COLOR_TRANSPORTADOR,
)
from simulador_pddl.visualizacion.utilidades_visualizacion import (
    _ALTO_MINIMO,
    _ALTO_POR_DEFECTO,
    _ANCHO_MINIMO,
    _ANCHO_POR_DEFECTO,
    _ESCALA_MAXIMA_MUNDO,
    _ESCALA_MINIMA_MUNDO,
    _describir_caja,
    _truncar,
)

if TYPE_CHECKING:
    from simulador_pddl.objetos import Dron, Localizacion, Persona, Transportador
    from simulador_pddl.simulacion.simulacion import Simulacion

# Una línea de la ayuda emergente: un solo texto, o un par (izquierda, derecha)
# que se dibuja en dos columnas.
type _LineaAyuda = str | tuple[str, str | None]

# Dónde se dibuja el centro de cada dron, de cada transportador y de cada caja que
# sujeta un dron, en coordenadas de la ventana.
type _PosicionesDibujo = dict[Dron | Transportador | Caja, tuple[float, float]]

# Los colores que solo usa el renderizador. Los que comparte con otras partes de
# la ventana están en colores.py.
_COLOR_FONDO = (240, 240, 240)
_COLOR_LOCALIZACION = (80, 80, 80)
_COLOR_BORDE_DRON = (20, 60, 150)
_COLOR_ERROR = (220, 0, 0)
_COLOR_FONDO_ERROR = (255, 230, 230)
_COLOR_FONDO_AYUDA = (255, 255, 225)
_COLOR_BORDE_AYUDA = (90, 90, 90)
_COLOR_TEXTO_AYUDA = (20, 20, 20)

# Medidas fijas del dibujo, en píxeles.
# Grosor del borde de las cajas, las personas y la ayuda emergente.
_GROSOR_BORDE_FINO = 1
# Grosor del borde de los drones, los transportadores y el mensaje de error.
# También es el grosor del contorno de un transportador sujeto.
_GROSOR_BORDE_GRUESO = 2
_RADIO_ESQUINA_AYUDA = 5
_RADIO_ESQUINA_TRANSPORTADOR = 4
# El contorno de un transportador sujeto mide esta cantidad de píxeles más que el
# transportador, de ancho y de alto. Como va centrado, sobresale la mitad de esa
# cantidad por cada uno de sus cuatro lados.
_AUMENTO_CONTORNO_SUJETO = 6
# El radio de las esquinas de ese contorno.
_RADIO_ESQUINA_CONTORNO_SUJETO = 6


class Renderizador:
    """Renderizador dibuja el estado de una ``Simulacion`` en una ventana de pygame.

    Crear un renderizador arranca pygame y abre la ventana, que se puede
    redimensionar. Los argumentos no se comprueban aquí: los comprueba
    ``Mundo.simulacion_visual()`` antes de abrir la ventana.

    ``_ejecutar_ventana()`` (en ``ventana.py``) le da las localizaciones con
    ``_poner_localizaciones()`` y el espacio de los dos paneles con
    ``_reservar_panel_control()`` y ``_reservar_panel_lateral()``, y en cada
    fotograma le pasa los eventos con ``_gestionar_evento()`` y lo dibuja con
    ``_dibujar()``. Al terminar, ``_cerrar()`` cierra la ventana.

    Args:
        ancho: El ancho de la ventana, en píxeles. Opcional: ``_ANCHO_POR_DEFECTO``
            por defecto. Un ancho menor que ``_ANCHO_MINIMO`` se sube a
            ``_ANCHO_MINIMO``.
        alto: El alto de la ventana, en píxeles. Opcional: ``_ALTO_POR_DEFECTO``
            por defecto. Un alto menor que ``_ALTO_MINIMO`` se sube a
            ``_ALTO_MINIMO``.
        titulo: El título de la ventana. Opcional: ``"Simulación PDDL"`` por
            defecto.
    """

    # Espacio inferior reservado para el panel de control, en píxeles, hasta que
    # _reservar_panel_control() da el que ocupa de verdad.
    _ALTO_PANEL_CONTROL_INICIAL = 110

    # Espacio entre la cuadrícula de localizaciones y los bordes de la zona del
    # mundo, a escala 1, en píxeles.
    _MARGEN_MUNDO = 60

    # El tamaño mínimo de cada figura, en píxeles, para que se vea y quepa su
    # nombre o su número aunque la ventana sea pequeña. Por encima del mínimo, la
    # localización crece con su celda, la caja que sujeta un dron, con el radio del
    # dron, y las demás figuras, con el radio de la localización.
    _RADIO_MINIMO_LOCALIZACION = 22
    _LADO_MINIMO_CAJA = 22
    _ANCHO_MINIMO_TRANSPORTADOR = 30
    _ALTO_MINIMO_TRANSPORTADOR = 18
    _RADIO_MINIMO_PERSONAS = 14
    _RADIO_MINIMO_DRON = 12
    _LADO_MINIMO_CAJA_SUJETA = 9

    # Distancia mínima, en píxeles, entre una ayuda emergente y el borde de la
    # zona del mundo.
    _MARGEN_AYUDA = 4
    # Mínimos, en píxeles, del relleno de una ayuda emergente, del espacio entre
    # sus líneas y del espacio entre sus dos columnas, para que el texto no quede
    # pegado al borde ni entre sí.
    _RELLENO_MINIMO_AYUDA = 6
    _ESPACIADO_MINIMO_AYUDA = 2
    _SEPARACION_MINIMA_COLUMNAS_AYUDA = 6

    # Tamaño mínimo, en puntos, de la fuente pequeña, para que se lea con la
    # ventana al mínimo.
    _TAMANO_MINIMO_FUENTE_PEQUENA = 18

    def __init__(
        self,
        ancho: int | None = None,
        alto: int | None = None,
        titulo: str = "Simulación PDDL",
    ) -> None:
        pygame.init()

        ancho = _ANCHO_POR_DEFECTO if ancho is None else ancho
        alto = _ALTO_POR_DEFECTO if alto is None else alto

        # Las localizaciones se guardan para poder recalcular la cuadrícula en
        # cada cambio de tamaño, sin que quien llama tenga que darlas otra vez.
        self._localizaciones: list[Localizacion] = []
        self._posiciones_localizaciones: dict[Localizacion, tuple[int, int]] = {}
        # Lo pone _calcular_disposicion(), a partir del tamaño de la ventana.
        self._radio_localizacion: int

        # Las pone _crear_fuentes(), a partir del tamaño de la ventana.
        self._fuente: pygame.font.Font
        self._fuente_pequena: pygame.font.Font
        self._fuente_error: pygame.font.Font

        # La ayuda emergente pendiente de dibujar en el fotograma actual: sus
        # líneas y el rectángulo del elemento sobre el que está el ratón, o None
        # si no hay ninguna.
        self._ayuda: tuple[list[_LineaAyuda], pygame.Rect] | None = None

        self._ancho = max(_ANCHO_MINIMO, ancho)
        self._alto = max(_ALTO_MINIMO, alto)
        self._alto_panel_control = self._ALTO_PANEL_CONTROL_INICIAL
        # El ancho que ocupa a la derecha el panel lateral (0 si está cerrado) y
        # el que ocupa su botón sobre el mundo, en la esquina superior derecha.
        # Los da _reservar_panel_lateral().
        self._ancho_panel_lateral = 0
        self._ancho_esquina = 0

        self._pantalla = pygame.display.set_mode(
            (self._ancho, self._alto), pygame.RESIZABLE
        )
        pygame.display.set_caption(titulo)

        self._crear_fuentes()
        self._calcular_disposicion()

    def __repr__(self) -> str:
        return f"Renderizador(ancho={self._ancho!r}, alto={self._alto!r})"

    # ------------------------------------------------------------------
    # Tamaño y disposición
    # ------------------------------------------------------------------

    def _crear_fuentes(self) -> None:
        """Crea las tres fuentes al tamaño que encaja con la ventana actual.

        Cada tamaño, en puntos, es el de la ventana por defecto multiplicado por
        la escala, que va de ``_ESCALA_MINIMA_MUNDO`` a ``_ESCALA_MAXIMA_MUNDO``.
        Con los valores actuales, cada fuente mide:

        * ``_fuente``, para los nombres de las localizaciones: 24 a escala 1, y 14
          como mínimo.
        * ``_fuente_pequena``, para el resto de etiquetas y la ayuda emergente: 20
          a escala 1, y nunca baja de ``_TAMANO_MINIMO_FUENTE_PEQUENA`` (18), para
          que se lea con la ventana al mínimo (800 x 600), donde la cuenta daría 12.
        * ``_fuente_error``, para el mensaje de error: 26 a escala 1, y 15 como
          mínimo.
        """
        self._fuente = pygame.font.SysFont(None, int(24 * self._escala))
        self._fuente_pequena = pygame.font.SysFont(
            None, max(self._TAMANO_MINIMO_FUENTE_PEQUENA, int(20 * self._escala))
        )
        self._fuente_error = pygame.font.SysFont(None, int(26 * self._escala))

    def _poner_localizaciones(self, localizaciones: list[Localizacion]) -> None:
        """Guarda las localizaciones y calcula sus posiciones en la cuadrícula."""
        self._localizaciones = list(localizaciones)
        self._calcular_disposicion()

    def _redimensionar(self, ancho: int, alto: int) -> None:
        """Cambia el tamaño de la ventana y vuelve a colocarlo todo para ese tamaño.

        Solo lo usa ``_gestionar_evento()``, para devolver la ventana al tamaño
        mínimo cuando el usuario la encoge por debajo de él.
        """
        self._ancho = max(_ANCHO_MINIMO, ancho)
        self._alto = max(_ALTO_MINIMO, alto)

        self._pantalla = pygame.display.set_mode(
            (self._ancho, self._alto), pygame.RESIZABLE
        )

        self._crear_fuentes()
        self._calcular_disposicion()

    def _reservar_panel_control(self, alto: int) -> None:
        """Reserva ``alto`` píxeles abajo para el panel de control y recoloca el mundo.

        Hay que volver a calcular la disposición porque las posiciones de las
        localizaciones se guardan, no se calculan en cada fotograma.
        """
        self._alto_panel_control = alto
        self._calcular_disposicion()

    def _reservar_panel_lateral(self, ancho: int, ancho_esquina: int) -> None:
        """Reserva ``ancho`` píxeles a la derecha para el panel lateral.

        ``ancho_esquina`` es el ancho que ocupa su botón sobre el mundo, en la
        esquina superior derecha: el mensaje de error se acorta para no quedar
        debajo. Como ``_reservar_panel_control()``, vuelve a colocar el mundo.
        """
        self._ancho_panel_lateral = ancho
        self._ancho_esquina = ancho_esquina
        self._calcular_disposicion()

    def _cerrar(self) -> None:
        """Cierra la ventana y apaga pygame."""
        pygame.quit()

    def _gestionar_evento(self, evento: pygame.event.Event) -> bool:
        """Atiende ``evento`` si es un cambio de tamaño de la ventana.

        Returns:
            ``True`` si ``evento`` era un cambio de tamaño y se recalculó la
            disposición, ``False`` para cualquier otro evento.
        """
        if evento.type != pygame.VIDEORESIZE:
            return False

        self._pantalla = pygame.display.get_surface()
        self._ancho, self._alto = self._pantalla.get_size()
        # _redimensionar() (que llama a set_mode) solo se ejecuta cuando el nuevo
        # tamaño queda por debajo del mínimo: en Linux (X11/XWayland) el evento
        # llega mientras el usuario todavía está arrastrando, y llamar a set_mode
        # entraría en conflicto con el gestor de ventanas por el tamaño.
        if self._ancho < _ANCHO_MINIMO or self._alto < _ALTO_MINIMO:
            self._redimensionar(evento.w, evento.h)
        else:
            self._crear_fuentes()
            self._calcular_disposicion()
        return True

    def _calcular_disposicion(self) -> None:
        """Coloca las localizaciones en una cuadrícula, en la zona del mundo.

        También fija ``_radio_localizacion``, del que dependen los tamaños de todo
        lo que se dibuja junto a una localización.
        """
        self._posiciones_localizaciones.clear()

        numero_de_localizaciones = len(self._localizaciones)
        if numero_de_localizaciones == 0:
            # Ocurre al construir el renderizador, antes de _poner_localizaciones(),
            # y con un problema sin localizaciones, que no puede tener drones, cajas,
            # personas ni transportadores: cada uno tiene que estar en una
            # localización declarada. El radio solo necesita un valor, porque los
            # métodos de dibujo lo leen aunque no haya nada que dibujar.
            self._radio_localizacion = self._RADIO_MINIMO_LOCALIZACION
            return

        columnas = math.ceil(math.sqrt(numero_de_localizaciones))
        filas = math.ceil(numero_de_localizaciones / columnas)

        margen = int(self._MARGEN_MUNDO * self._escala)

        ancho_celda = (self._ancho_mundo - 2 * margen) / columnas
        alto_celda = (self._alto_mundo - 2 * margen) / filas

        # El radio es un tercio del lado más corto de la celda, para que los
        # círculos no se solapen. Nunca baja del mínimo, para que los nombres se
        # puedan leer. Con la ventana en su tamaño mínimo, a partir de unas 30
        # localizaciones las cajas de una localización se solapan con las personas
        # de la de debajo, y a partir de unas 110 se solapan los propios círculos.
        self._radio_localizacion = int(
            max(self._RADIO_MINIMO_LOCALIZACION, min(ancho_celda, alto_celda) * 0.33)
        )

        for indice, localizacion in enumerate(self._localizaciones):
            fila = indice // columnas
            columna = indice % columnas

            x = margen + columna * ancho_celda + ancho_celda / 2
            y = margen + fila * alto_celda + alto_celda / 2

            self._posiciones_localizaciones[localizacion] = (int(x), int(y))

    # ------------------------------------------------------------------
    # Posiciones de dibujo
    # ------------------------------------------------------------------

    def _obtener_posiciones_dibujo(self, simulacion: Simulacion) -> _PosicionesDibujo:
        """Devuelve dónde dibujar ahora cada dron, cada transportador y lo que sujetan.

        Un dron que se está moviendo se coloca entre su origen y su destino. Lo que
        sujeta, cajas y transportadores, va en una fila debajo de él.
        """
        posiciones: _PosicionesDibujo = {}

        for dron in simulacion._drones:
            posiciones[dron] = self._posiciones_localizaciones[dron.localizacion]

        # Interpolación: mientras un dron se mueve, se dibuja entre el origen y el
        # destino, aunque su localización lógica solo cambia cuando termina la
        # acción (``at end``).
        for accion in simulacion._acciones_activas:
            if not isinstance(accion, (Mover, MoverTransportador)):
                continue

            progreso = accion._progreso(simulacion._tiempo_simulacion)
            x0, y0 = self._posiciones_localizaciones[accion.origen]
            x1, y1 = self._posiciones_localizaciones[accion.destino]

            posiciones[accion.dron] = (
                x0 + ((x1 - x0) * progreso),
                y0 + ((y1 - y0) * progreso),
            )

        # Lo que sujeta cada dron se coloca después de él, para poder usar su
        # posición. Va en una fila debajo del dron, en el orden de sus brazos, con 3
        # píxeles entre cada cosa. Un transportador ocupa además su contorno (ver
        # _dibujar_transportador_sujeto()), para que no pise al de al lado. El borde
        # superior queda 2 píxeles por encima del borde inferior del dron, para que
        # lo pise un poco, como si colgara de él.
        transportadores = simulacion._todos_los_transportadores
        for dron in simulacion._drones:
            x, y = posiciones[dron]
            carga = self._carga_de(dron, transportadores)
            tamanos = [self._tamano_sujeto(objeto) for objeto in carga]
            anchos_ocupados = [
                ancho if isinstance(objeto, Caja) else ancho + _AUMENTO_CONTORNO_SUJETO
                for objeto, (ancho, _) in zip(carga, tamanos, strict=True)
            ]
            ancho_fila = sum(anchos_ocupados) + 3 * (len(carga) - 1)
            x_objeto = x - ancho_fila / 2
            y_arriba = y + self._radio_dron - 2
            for objeto, (_, alto), ancho_ocupado in zip(
                carga, tamanos, anchos_ocupados, strict=True
            ):
                posiciones[objeto] = (x_objeto + ancho_ocupado / 2, y_arriba + alto / 2)
                x_objeto += ancho_ocupado + 3

        # Un transportador suelto va abajo a la izquierda del centro de su
        # localización (0.75 radios a la izquierda y 0.35 más abajo), para dejar libre
        # el centro, donde van el nombre de la localización y los drones, y no tapar
        # las cajas, que van abajo. Todos los de una localización comparten ese
        # sitio: se dibujan juntos, como una pila (ver _dibujar_transportadores()).
        for transportador in transportadores:
            if transportador.propietario_actual is None:
                x, y = self._posiciones_localizaciones[transportador.localizacion]
                posiciones[transportador] = (
                    x - int(self._radio_localizacion * 0.75),
                    y + int(self._radio_localizacion * 0.35),
                )

        return posiciones

    # ------------------------------------------------------------------
    # Consultas del estado de los objetos
    # ------------------------------------------------------------------

    @staticmethod
    def _carga_de(
        dron: Dron, transportadores: list[Transportador]
    ) -> list[Caja | Transportador]:
        """Devuelve lo que sujeta ``dron``, en el orden de sus brazos.

        Un transportador cuenta desde que el dron empieza a cogerlo, porque su
        propietario y su brazo se ponen ``at start``, aunque el brazo no lo sujeta
        hasta el final. Una caja, en cambio, cuenta cuando el brazo ya la sujeta.
        """
        sujetos = {
            transportador.brazo_actual: transportador
            for transportador in transportadores
            if transportador.propietario_actual is dron
        }
        carga: list[Caja | Transportador] = []
        for brazo in dron.brazos:
            if brazo.caja is not None:
                carga.append(brazo.caja)
            elif brazo in sujetos:
                carga.append(sujetos[brazo])
        return carga

    @staticmethod
    def _caja_en_un_brazo(caja: Caja, drones: list[Dron]) -> bool:
        """Si algún brazo de ``drones`` sujeta la caja."""
        return any(brazo.caja is caja for dron in drones for brazo in dron.brazos)

    @staticmethod
    def _cajas_dibujadas_en(transportador: Transportador) -> list[Caja]:
        """Devuelve las cajas que se dibujan dentro del transportador.

        Son las cajas que tiene dentro y las que se están sacando de él. Una
        descarga saca la caja del transportador ``at start``, pero el brazo solo
        la sujeta ``at end``: sin esto, la caja se dibujaría en la localización
        mientras dura la descarga, un sitio al que nunca va.
        """
        return transportador.cajas_dentro + transportador._cajas_salientes

    def _caja_en_transportador(
        self, caja: Caja, transportadores: list[Transportador]
    ) -> bool:
        """Si la caja se dibuja dentro de uno de los ``transportadores``."""
        return any(
            caja in self._cajas_dibujadas_en(transportador)
            for transportador in transportadores
        )

    @staticmethod
    def _esta_entregada(caja: Caja) -> bool:
        """Devuelve si la caja se ha entregado a una persona.

        Se mira su estado y no si tiene propietario. Una caja que se está cogiendo
        también lo tiene: ``CogerCaja`` le pone el dron como propietario
        ``at start``, pero el brazo no la sujeta hasta ``at end``, así que mientras
        tanto se sigue dibujando en la localización. Si se mirara el propietario,
        se contaría allí como entregada.
        """
        return caja.estado == Caja.ENTREGADA

    # ------------------------------------------------------------------
    # Ayudas emergentes
    # ------------------------------------------------------------------

    def _dejar_ayuda_pendiente(
        self, lineas: list[_LineaAyuda], rectangulo: pygame.Rect
    ) -> None:
        """Deja pendiente una ayuda si el ratón está en ``rectangulo``.

        Si en el mismo fotograma ya hay una pendiente, la sustituye: el elemento que
        se dibuja después queda encima, así que la ayuda es la del que se ve.
        """
        if not lineas:
            return

        if rectangulo.collidepoint(pygame.mouse.get_pos()):
            self._ayuda = (list(lineas), rectangulo)

    def _dibujar_ayuda(self) -> None:
        """Dibuja la ayuda pendiente a la derecha de su elemento.

        Si no cabe, la pone a la izquierda, y nunca fuera de la zona del mundo. Se
        llama después de dibujar los paneles para que no la tape el botón del panel
        lateral, que con el panel cerrado está en la esquina superior derecha de la
        zona del mundo.
        """
        if self._ayuda is None:
            return

        lineas, rectangulo = self._ayuda

        # En píxeles: el tamaño a escala 1 multiplicado por la escala, con un
        # mínimo para que el texto no quede pegado al borde ni entre sí.
        relleno = max(self._RELLENO_MINIMO_AYUDA, int(8 * self._escala))
        espaciado = max(self._ESPACIADO_MINIMO_AYUDA, int(3 * self._escala))
        separacion_columnas = max(
            self._SEPARACION_MINIMA_COLUMNAS_AYUDA, int(8 * self._escala)
        )

        # Cada línea es un solo texto o un par (izquierda, derecha). Un par se
        # dibuja en dos columnas alineadas: rellenar con espacios no funcionaría,
        # porque la fuente tiene ancho variable y las cajas no quedarían alineadas
        # en vertical.
        lineas_en_pares = [
            linea if isinstance(linea, tuple) else (linea, None) for linea in lineas
        ]

        # Todas las líneas de la ayuda tienen el mismo alto: el del texto más alto,
        # de cualquiera de las dos columnas. Si cada línea tuviera el alto de su
        # propio texto, unas serían más bajas que otras, porque el alto depende de
        # las letras. Por ejemplo, en la ayuda de un transportador solo la primera
        # línea lleva su nombre a la izquierda, y en las demás esa columna está
        # vacía. Las líneas quedarían separadas de forma desigual, y al recortar no
        # se podría saber cuántas caben. También cuenta la línea "… y N líneas más",
        # que se añade si hay que recortar.
        alto_linea = max(
            self._fuente_pequena.size(texto)[1]
            for texto in (
                f"… y {len(lineas_en_pares)} líneas más",
                *(izquierda for izquierda, _ in lineas_en_pares),
                *(derecha for _, derecha in lineas_en_pares if derecha),
            )
        )
        lineas_en_pares = self._recortar_ayuda(
            lineas_en_pares, alto_linea, relleno, espaciado
        )
        # Tampoco puede ser más ancha que el mundo: pasaría por encima del panel
        # lateral.
        ancho_libre = self._ancho_mundo - 2 * self._MARGEN_AYUDA - 2 * relleno
        lineas_en_pares = self._acortar_ayuda(
            lineas_en_pares, ancho_libre, separacion_columnas
        )

        superficies_izquierda = [
            self._fuente_pequena.render(izquierda, True, _COLOR_TEXTO_AYUDA)
            for izquierda, _ in lineas_en_pares
        ]
        superficies_derecha = [
            self._fuente_pequena.render(derecha, True, _COLOR_TEXTO_AYUDA)
            if derecha
            else None
            for _, derecha in lineas_en_pares
        ]

        # La columna derecha empieza después del texto izquierdo más ancho de las
        # líneas que tienen dos columnas. Una línea de una sola columna, como
        # "… y N líneas más", no la desplaza: puede ocupar todo el ancho.
        superficies = list(zip(superficies_izquierda, superficies_derecha, strict=True))
        ancho_izquierda = max(
            (
                izquierda.get_width()
                for izquierda, derecha in superficies
                if derecha is not None
            ),
            default=0,
        )
        ancho_derecha = max(
            (derecha.get_width() for _, derecha in superficies if derecha is not None),
            default=0,
        )
        ancho_una_columna = max(
            (
                izquierda.get_width()
                for izquierda, derecha in superficies
                if derecha is None
            ),
            default=0,
        )

        ancho_contenido = ancho_una_columna
        if ancho_derecha:
            # La separación y la columna derecha solo se suman si alguna línea la
            # tiene: si no, la ayuda quedaría con un espacio vacío a la derecha.
            ancho_contenido = max(
                ancho_contenido, ancho_izquierda + separacion_columnas + ancho_derecha
            )

        ancho = ancho_contenido + relleno * 2
        numero_lineas = len(lineas_en_pares)
        alto = numero_lineas * alto_linea + (numero_lineas - 1) * espaciado
        alto += relleno * 2

        # Anclada junto al elemento, pero nunca fuera de la zona del mundo, para
        # que no pase por encima de los paneles.
        x = rectangulo.right + relleno
        y = rectangulo.top - relleno

        if x + ancho > self._ancho_mundo:
            # A la derecha del elemento no cabe: se pone a su izquierda.
            x = rectangulo.left - ancho - relleno
        x = max(
            self._MARGEN_AYUDA, min(x, self._ancho_mundo - ancho - self._MARGEN_AYUDA)
        )
        y = max(
            self._MARGEN_AYUDA, min(y, self._alto_mundo - alto - self._MARGEN_AYUDA)
        )

        fondo = pygame.Rect(x, y, ancho, alto)

        pygame.draw.rect(
            self._pantalla,
            _COLOR_FONDO_AYUDA,
            fondo,
            border_radius=_RADIO_ESQUINA_AYUDA,
        )
        pygame.draw.rect(
            self._pantalla,
            _COLOR_BORDE_AYUDA,
            fondo,
            _GROSOR_BORDE_FINO,
            border_radius=_RADIO_ESQUINA_AYUDA,
        )

        # Cada columna empieza en la misma x en todas las líneas, así que quedan
        # alineadas (la derecha, después del texto izquierdo más ancho). De una
        # línea a la siguiente solo baja la y.
        x_izquierda = x + relleno
        x_derecha = x_izquierda + ancho_izquierda + separacion_columnas
        y_linea = y + relleno
        for superficie_izquierda, superficie_derecha in superficies:
            self._pantalla.blit(superficie_izquierda, (x_izquierda, y_linea))

            if superficie_derecha is not None:
                self._pantalla.blit(superficie_derecha, (x_derecha, y_linea))

            y_linea += alto_linea + espaciado

    def _acortar_ayuda(
        self,
        lineas: list[tuple[str, str | None]],
        ancho_libre: int,
        separacion_columnas: int,
    ) -> list[tuple[str, str | None]]:
        """Devuelve las líneas de una ayuda acortadas a ``ancho_libre`` píxeles.

        Una línea de una sola columna se acorta a todo el ancho. Si las dos columnas
        no caben juntas, se acorta primero la más ancha: si una ocupa menos de la
        mitad del ancho que queda tras la separación, la otra se queda con el resto,
        y si las dos ocupan más, cada una se queda con la mitad. Así se acorta lo
        menos posible, y un nombre corto, a la izquierda, se ve entero.
        """
        fuente = self._fuente_pequena
        pares = [(izquierda, derecha) for izquierda, derecha in lineas if derecha]
        ancho_izquierda = max(
            (fuente.size(izquierda)[0] for izquierda, _ in pares), default=0
        )
        ancho_derecha = max(
            (fuente.size(derecha)[0] for _, derecha in pares), default=0
        )

        # La columna izquierda se queda entera si cabe junto a la derecha o si ocupa
        # menos de la mitad. Si no, deja a la derecha lo que esta necesite, pero sin
        # bajar de la mitad. La derecha se queda con el resto.
        disponible = ancho_libre - separacion_columnas
        mitad = disponible // 2
        if ancho_izquierda + ancho_derecha <= disponible or ancho_izquierda <= mitad:
            maximo_izquierda = ancho_izquierda
        else:
            maximo_izquierda = max(mitad, disponible - ancho_derecha)
        maximo_derecha = disponible - maximo_izquierda

        return [
            (
                _truncar(fuente, izquierda, maximo_izquierda),
                _truncar(fuente, derecha, maximo_derecha),
            )
            if derecha
            else (_truncar(fuente, izquierda, ancho_libre), derecha)
            for izquierda, derecha in lineas
        ]

    def _recortar_ayuda(
        self,
        lineas: list[tuple[str, str | None]],
        alto_linea: int,
        relleno: int,
        espaciado: int,
    ) -> list[tuple[str, str | None]]:
        """Devuelve las líneas de una ayuda que caben en el alto del mundo.

        Una ayuda más alta que el mundo no cabría en ningún sitio. Si no caben
        todas sus líneas, se dejan las primeras y el último hueco lo ocupa una
        línea que dice cuántas faltan (``"… y N líneas más"``). Siempre caben
        varias: el alto de una línea depende de la fuente, que crece y encoge con
        la ventana igual que el mundo, y la ventana tiene un alto mínimo.
        """
        alto_libre = self._alto_mundo - 2 * self._MARGEN_AYUDA - 2 * relleno + espaciado
        maximo_lineas = alto_libre // (alto_linea + espaciado)
        if len(lineas) <= maximo_lineas:
            return lineas

        ocultas = len(lineas) - (maximo_lineas - 1)
        return [*lineas[: maximo_lineas - 1], (f"… y {ocultas} líneas más", None)]

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------

    def _dibujar(self, simulacion: Simulacion) -> None:
        """Dibuja el estado actual de la simulación, de abajo arriba.

        Primero el mundo (localizaciones, cajas, transportadores, personas y
        drones) y, si una acción ha fallado, el error. La ayuda pendiente no se
        dibuja aquí: ``_dibujar_ayuda()`` la dibuja después de los paneles.
        """
        posiciones = self._obtener_posiciones_dibujo(simulacion)

        drones = simulacion._drones
        cajas = simulacion._cajas
        personas = simulacion._personas
        transportadores = simulacion._todos_los_transportadores

        # Cada fotograma empieza sin ayuda. Al dibujar las localizaciones, las cajas,
        # los transportadores y las personas, el que tiene el ratón encima guarda su
        # ayuda en _ayuda (_dejar_ayuda_pendiente()). Si son varios, gana el último,
        # que queda encima de los demás. _dibujar_ayuda() la dibuja después de
        # dibujar los paneles.
        self._ayuda = None

        self._pantalla.fill(_COLOR_FONDO)

        self._dibujar_localizaciones()
        self._dibujar_cajas(cajas, drones, transportadores)
        self._dibujar_transportadores(transportadores, posiciones)
        self._dibujar_personas(personas)
        self._dibujar_drones(drones, posiciones)

        error = simulacion._error
        if error is not None:
            self._dibujar_error(error)

    def _dibujar_localizaciones(self) -> None:
        """Dibuja cada localización como un círculo con su nombre.

        Un nombre que no cabe en el círculo se acorta. La ayuda de la localización
        lo da entero, y también sirve cuando un dron, que se dibuja en el centro,
        tapa el nombre.
        """
        radio = self._radio_localizacion
        # El nombre va en el centro, donde el círculo es más ancho, y se deja un
        # margen de una décima del radio a cada lado para que no toque el borde.
        ancho_maximo = int(radio * 1.8)

        for localizacion, (x, y) in self._posiciones_localizaciones.items():
            pygame.draw.circle(self._pantalla, _COLOR_LOCALIZACION, (x, y), radio)

            nombre = _truncar(self._fuente, localizacion.nombre, ancho_maximo)
            texto = self._fuente.render(nombre, True, _COLOR_TEXTO_CLARO)
            self._pantalla.blit(texto, texto.get_rect(center=(x, y)))

            # La zona de la ayuda es el cuadrado que rodea el círculo. Como las
            # localizaciones se dibujan antes que todo lo demás, cualquier figura
            # que esté encima da su propia ayuda.
            circulo = pygame.Rect(x - radio, y - radio, 2 * radio, 2 * radio)
            self._dejar_ayuda_pendiente([localizacion.nombre], circulo)

    def _dibujar_cajas(
        self,
        cajas: list[Caja],
        drones: list[Dron],
        transportadores: list[Transportador],
    ) -> None:
        """Dibuja un cuadrado por localización, con el número de cajas por entregar.

        Las cajas que lleva un dron o que están dentro de un transportador no se
        cuentan: se dibujan con lo que las lleva. Si quedan cajas por entregar, el
        cuadrado tiene el color normal y muestra cuántas son. Si todas las de la
        localización están entregadas, se dibuja con el color de entregada y sin
        número: esas cajas aparecen en la ayuda de la persona que las tiene.
        """
        # El lado del cuadrado: casi la mitad del radio de la localización, con un
        # mínimo para que quepa el número.
        tamano = max(self._LADO_MINIMO_CAJA, int(self._radio_localizacion * 0.45))

        cajas_por_localizacion: dict[Localizacion, list[Caja]] = {}
        for caja in cajas:
            if self._caja_en_un_brazo(caja, drones):
                continue
            if self._caja_en_transportador(caja, transportadores):
                continue
            cajas_por_localizacion.setdefault(caja.localizacion, []).append(caja)

        for localizacion, cajas_aqui in cajas_por_localizacion.items():
            x, y = self._posiciones_localizaciones[localizacion]

            # Pisa un poco el borde inferior del círculo, para que se vea que las
            # cajas son de esa localización.
            rectangulo = pygame.Rect(
                x - tamano // 2,
                y + self._radio_localizacion - tamano // 3,
                tamano,
                tamano,
            )

            por_entregar = [
                caja for caja in cajas_aqui if not self._esta_entregada(caja)
            ]

            color = _COLOR_CAJA if por_entregar else _COLOR_CAJA_ENTREGADA
            pygame.draw.rect(self._pantalla, color, rectangulo)
            pygame.draw.rect(
                self._pantalla, _COLOR_BORDE, rectangulo, _GROSOR_BORDE_FINO
            )

            if por_entregar:
                self._dibujar_cuenta(len(por_entregar), rectangulo)
                self._dejar_ayuda_pendiente(
                    [_describir_caja(caja) for caja in por_entregar], rectangulo
                )

    def _dibujar_transportadores(
        self, transportadores: list[Transportador], posiciones: _PosicionesDibujo
    ) -> None:
        """Dibuja los transportadores: primero los sueltos y después los sujetos.

        Los sueltos de una misma localización se dibujan juntos (ver
        ``_dibujar_transportadores_sueltos()``). Los sujetos van después, encima:
        si un dron pasa con uno por encima de otro suelto, se ve el que lleva.
        """
        sueltos: dict[Localizacion, list[Transportador]] = {}
        for transportador in transportadores:
            if transportador.propietario_actual is None:
                sueltos.setdefault(transportador.localizacion, []).append(transportador)

        for grupo in sueltos.values():
            self._dibujar_transportadores_sueltos(grupo, posiciones[grupo[0]])

        for transportador in transportadores:
            if transportador.propietario_actual is not None:
                self._dibujar_transportador_sujeto(
                    transportador, posiciones[transportador]
                )

    def _dibujar_transportadores_sueltos(
        self, grupo: list[Transportador], posicion: tuple[float, float]
    ) -> None:
        """Dibuja los transportadores sueltos de una localización en ``posicion``.

        Uno solo se dibuja con su carga, p. ej. ``"1/2"``. Varios se dibujan como
        una pila, con un rectángulo detrás si son dos y dos si son más, y con su
        número, p. ej. ``"x3"``, igual que las cajas de una localización se cuentan
        en un solo cuadrado. Su ayuda los lista todos, cada uno con sus cajas.
        """
        ancho, alto = self._tamano_transportador_suelto
        x, y = posicion
        delante = pygame.Rect(int(x) - ancho // 2, int(y) - alto // 2, ancho, alto)

        # Los de detrás asoman arriba a la derecha, cada uno 5 píxeles más (a escala
        # 1) que el anterior. Se dibujan del último al primero, para que el de
        # delante quede encima.
        desplazamiento = int(5 * self._escala)
        detras = [
            delante.move(indice * desplazamiento, -indice * desplazamiento)
            for indice in range(1, min(len(grupo), 3))
        ]
        for rectangulo in reversed(detras):
            self._dibujar_rectangulo_transportador(rectangulo, None)
        self._dibujar_rectangulo_transportador(
            delante, self._etiqueta_transportadores(grupo)
        )

        self._dejar_ayuda_pendiente(
            self._lineas_ayuda_transportadores(grupo), delante.unionall(detras)
        )

    def _dibujar_transportador_sujeto(
        self, transportador: Transportador, posicion: tuple[float, float]
    ) -> None:
        """Dibuja un transportador que sujeta un dron, en ``posicion``.

        Es más pequeño que uno suelto (ver ``_tamano_sujeto()``) y lleva un contorno
        del color de los drones, que indica que mientras está sujeto no se pueden
        meter ni sacar cajas.
        """
        ancho, alto = self._tamano_sujeto(transportador)
        x, y = posicion
        rectangulo = pygame.Rect(int(x) - ancho // 2, int(y) - alto // 2, ancho, alto)

        self._dibujar_rectangulo_transportador(
            rectangulo, self._etiqueta_transportadores([transportador])
        )
        pygame.draw.rect(
            self._pantalla,
            _COLOR_DRON,
            rectangulo.inflate(_AUMENTO_CONTORNO_SUJETO, _AUMENTO_CONTORNO_SUJETO),
            _GROSOR_BORDE_GRUESO,
            border_radius=_RADIO_ESQUINA_CONTORNO_SUJETO,
        )

        self._dejar_ayuda_pendiente(
            self._lineas_ayuda_transportadores([transportador]), rectangulo
        )

    def _dibujar_rectangulo_transportador(
        self, rectangulo: pygame.Rect, etiqueta: str | None
    ) -> None:
        """Dibuja un transportador en ``rectangulo``, con ``etiqueta`` en el centro."""
        pygame.draw.rect(
            self._pantalla,
            _COLOR_TRANSPORTADOR,
            rectangulo,
            border_radius=_RADIO_ESQUINA_TRANSPORTADOR,
        )
        pygame.draw.rect(
            self._pantalla,
            _COLOR_BORDE,
            rectangulo,
            _GROSOR_BORDE_GRUESO,
            border_radius=_RADIO_ESQUINA_TRANSPORTADOR,
        )

        if etiqueta is not None:
            texto = self._fuente_pequena.render(etiqueta, True, _COLOR_TEXTO_CLARO)
            self._pantalla.blit(texto, texto.get_rect(center=rectangulo.center))

    def _etiqueta_transportadores(self, grupo: list[Transportador]) -> str:
        """Devuelve la etiqueta de un transportador o de una pila de ellos.

        De uno solo, su carga, p. ej. ``"1/2"``. De varios, cuántos son, p. ej.
        ``"x3"``.
        """
        if len(grupo) > 1:
            return f"x{len(grupo)}"
        transportador = grupo[0]
        cajas_dentro = self._cajas_dibujadas_en(transportador)
        return f"{len(cajas_dentro)}/{transportador.capacidad}"

    def _lineas_ayuda_transportadores(
        self, grupo: list[Transportador]
    ) -> list[_LineaAyuda]:
        """Devuelve la ayuda de un transportador o de una pila de ellos.

        Cada transportador lleva su nombre en la primera línea y, al lado, una caja
        por línea, como en la ayuda de las personas. Uno vacío solo muestra su
        nombre. En una pila, cada nombre lleva su carga entre paréntesis, p. ej.
        ``"transportador1 (1/2)"``, porque la etiqueta de la pila solo dice cuántos
        son.
        """
        lineas: list[_LineaAyuda] = []
        for transportador in grupo:
            cajas_dentro = self._cajas_dibujadas_en(transportador)
            nombre = transportador.nombre
            if len(grupo) > 1:
                nombre += f" ({self._etiqueta_transportadores([transportador])})"
            if cajas_dentro:
                lineas += [
                    (nombre if indice == 0 else "", f"| {_describir_caja(caja)}")
                    for indice, caja in enumerate(cajas_dentro)
                ]
            else:
                lineas.append((nombre, None))
        return lineas

    def _dibujar_personas(self, personas: list[Persona]) -> None:
        """Dibuja un círculo por localización, con el número de personas que hay.

        El círculo lleva un color más oscuro cuando ninguna de esas personas tiene
        necesidades pendientes. Su ayuda enumera las personas y las cajas que posee
        cada una.
        """
        # Algo más de un cuarto del radio de la localización, con un mínimo para
        # que quepa el número.
        radio_personas = max(
            self._RADIO_MINIMO_PERSONAS, int(self._radio_localizacion * 0.28)
        )
        # El centro del círculo queda un poco por encima del borde superior de la
        # localización, así que el círculo de las personas pisa el de la
        # localización.
        separacion_sobre_localizacion = int(5 * self._escala)

        personas_por_localizacion: dict[Localizacion, list[Persona]] = {}
        for persona in personas:
            personas_por_localizacion.setdefault(persona.localizacion, []).append(
                persona
            )

        for localizacion, personas_aqui in personas_por_localizacion.items():
            x, y = self._posiciones_localizaciones[localizacion]
            centro_personas = (
                x,
                y - self._radio_localizacion - separacion_sobre_localizacion,
            )

            necesidades_cubiertas = all(
                not persona.necesidades for persona in personas_aqui
            )

            pygame.draw.circle(
                self._pantalla,
                _COLOR_PERSONA_NECESIDADES_CUBIERTAS
                if necesidades_cubiertas
                else _COLOR_PERSONA,
                centro_personas,
                radio_personas,
            )
            pygame.draw.circle(
                self._pantalla,
                _COLOR_BORDE,
                centro_personas,
                radio_personas,
                _GROSOR_BORDE_FINO,
            )

            rectangulo = pygame.Rect(
                centro_personas[0] - radio_personas,
                centro_personas[1] - radio_personas,
                radio_personas * 2,
                radio_personas * 2,
            )
            self._dibujar_cuenta(len(personas_aqui), rectangulo)

            # El nombre de cada persona y su caja, en dos columnas alineadas. Si tiene
            # varias cajas, una por línea, con el nombre solo en la primera.
            lineas: list[_LineaAyuda] = []
            for persona in personas_aqui:
                cajas_poseidas = persona.cajas_poseidas

                if not cajas_poseidas:
                    lineas.append((persona.nombre, None))
                    continue

                for indice, caja in enumerate(cajas_poseidas):
                    lineas.append(
                        (
                            persona.nombre if indice == 0 else "",
                            f"| {_describir_caja(caja)}",
                        )
                    )

            self._dejar_ayuda_pendiente(lineas, rectangulo)

    def _dibujar_drones(
        self, drones: list[Dron], posiciones: _PosicionesDibujo
    ) -> None:
        """Dibuja cada dron como un círculo con su nombre y las cajas que sujeta.

        Las cajas van donde las coloca ``_obtener_posiciones_dibujo()``, en la fila
        de lo que sujeta, junto con sus transportadores.
        """
        radio_dron = self._radio_dron
        lado_caja = self._lado_caja_sujeta
        # La distancia entre el borde superior del dron y el centro de su nombre, que
        # va encima.
        separacion_nombre_dron = int(9 * self._escala)

        for dron in drones:
            x, y = posiciones[dron]
            centro_dron = (int(x), int(y))

            pygame.draw.circle(self._pantalla, _COLOR_DRON, centro_dron, radio_dron)
            pygame.draw.circle(
                self._pantalla,
                _COLOR_BORDE_DRON,
                centro_dron,
                radio_dron,
                _GROSOR_BORDE_GRUESO,
            )

            nombre = self._fuente_pequena.render(dron.nombre, True, _COLOR_TEXTO)
            self._pantalla.blit(
                nombre,
                nombre.get_rect(
                    center=(
                        centro_dron[0],
                        centro_dron[1] - radio_dron - separacion_nombre_dron,
                    )
                ),
            )

            for brazo in dron.brazos:
                if brazo.caja is None:
                    continue
                x_caja, y_caja = posiciones[brazo.caja]
                rectangulo = pygame.Rect(
                    int(x_caja) - lado_caja // 2,
                    int(y_caja) - lado_caja // 2,
                    lado_caja,
                    lado_caja,
                )
                pygame.draw.rect(self._pantalla, _COLOR_CAJA, rectangulo)
                pygame.draw.rect(
                    self._pantalla, _COLOR_BORDE, rectangulo, _GROSOR_BORDE_FINO
                )

    def _dibujar_cuenta(self, cuenta: int, rectangulo: pygame.Rect) -> None:
        """Dibuja un número centrado en ``rectangulo``."""
        texto = self._fuente_pequena.render(str(cuenta), True, _COLOR_TEXTO_CLARO)
        self._pantalla.blit(texto, texto.get_rect(center=rectangulo.center))

    def _dibujar_error(self, error: str) -> None:
        """Dibuja un mensaje de error en la parte superior del mundo, centrado."""
        relleno = int(10 * self._escala)
        # El mensaje va centrado en la parte superior de la zona del mundo, y se
        # corta si no cabe. Con el panel lateral cerrado, el botón del panel ocupa
        # la esquina superior derecha de esa zona, y el mensaje no debe llegar hasta
        # él. Como el mensaje está centrado, para dejar libre el ancho del botón a la
        # derecha hay que dejar el mismo a la izquierda: por eso ese ancho se resta
        # dos veces. A cada lado se restan también el relleno del recuadro y un
        # margen del mismo tamaño.
        ancho_maximo = self._ancho_mundo - 4 * relleno - 2 * self._ancho_esquina
        mensaje = _truncar(self._fuente_error, f"Error: {error}", ancho_maximo)
        texto = self._fuente_error.render(mensaje, True, _COLOR_ERROR)

        rectangulo = texto.get_rect(centerx=self._ancho_mundo // 2, top=relleno)
        fondo = rectangulo.inflate(relleno * 2, relleno * 2)

        pygame.draw.rect(self._pantalla, _COLOR_FONDO_ERROR, fondo)
        pygame.draw.rect(self._pantalla, _COLOR_ERROR, fondo, _GROSOR_BORDE_GRUESO)
        self._pantalla.blit(texto, rectangulo)

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def _ancho_mundo(self) -> int:
        """El ancho que queda para el mundo, en píxeles, descontado el panel lateral."""
        return self._ancho - self._ancho_panel_lateral

    @property
    def _alto_mundo(self) -> int:
        """El alto que queda para el mundo, sin el panel de control, en píxeles."""
        return self._alto - self._alto_panel_control

    @property
    def _radio_dron(self) -> int:
        """El radio de un dron: algo menos de un tercio del de la localización."""
        return max(self._RADIO_MINIMO_DRON, int(self._radio_localizacion * 0.3))

    @property
    def _lado_caja_sujeta(self) -> int:
        """El lado de una caja que sujeta un dron: algo menos que el radio del dron."""
        return max(self._LADO_MINIMO_CAJA_SUJETA, int(self._radio_dron * 0.7))

    @property
    def _tamano_transportador_suelto(self) -> tuple[int, int]:
        """El ancho y el alto de un transportador suelto.

        Casi tan ancho como el radio de la localización y la mitad de alto.
        """
        return (
            max(self._ANCHO_MINIMO_TRANSPORTADOR, int(self._radio_localizacion * 0.9)),
            max(self._ALTO_MINIMO_TRANSPORTADOR, int(self._radio_localizacion * 0.5)),
        )

    def _tamano_sujeto(self, objeto: Caja | Transportador) -> tuple[int, int]:
        """El ancho y el alto de una caja o un transportador que sujeta un dron.

        Los dos son más pequeños que en una localización, para que quepan juntos en
        la fila de debajo del dron. Un transportador sujeto mide algo más de la
        mitad que uno suelto.
        """
        if isinstance(objeto, Caja):
            return self._lado_caja_sujeta, self._lado_caja_sujeta
        return (
            max(self._ANCHO_MINIMO_TRANSPORTADOR, int(self._radio_localizacion * 0.55)),
            max(self._ALTO_MINIMO_TRANSPORTADOR, int(self._radio_localizacion * 0.3)),
        )

    @property
    def _escala(self) -> float:
        """Cuánto escalar los tamaños, respecto al tamaño de ventana por defecto.

        Es el menor de los dos cocientes, el del ancho y el del alto, para que todo
        quepa en las dos direcciones, y se limita entre ``_ESCALA_MINIMA_MUNDO`` y
        ``_ESCALA_MAXIMA_MUNDO``.
        """
        escala_sin_limitar = min(
            self._ancho / _ANCHO_POR_DEFECTO, self._alto / _ALTO_POR_DEFECTO
        )
        return max(_ESCALA_MINIMA_MUNDO, min(_ESCALA_MAXIMA_MUNDO, escala_sin_limitar))
