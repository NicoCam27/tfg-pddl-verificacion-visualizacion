from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from simulador_pddl.objetos.caja import Caja
from simulador_pddl.objetos.transportador import Transportador
from simulador_pddl.objetos.utilidades_objetos import (
    _con_articulo,
    _con_preposicion_de,
    _describir_cantidad,
    _describir_necesidades,
    _validar_lista_brazos,
    _validar_objeto_localizacion,
)
from simulador_pddl.tipos_basicos import _validar_cadena

if TYPE_CHECKING:
    from collections.abc import Sequence

    from simulador_pddl.objetos.brazo import Brazo
    from simulador_pddl.objetos.localizacion import Localizacion
    from simulador_pddl.objetos.persona import Persona

_registrador = logging.getLogger(__name__)


class Dron:
    """Dron representa un dron en el dominio de logística con drones.

    Un dron se mueve entre localizaciones y, con sus brazos, coge y suelta cajas
    y transportadores, mete cajas en un transportador y las saca, y entrega cajas
    a personas. Al moverse se lleva todo lo que sujetan sus brazos. Se compara por
    identidad, así que las acciones y los objetivos tienen que usar este mismo
    objeto, no otro creado con el mismo nombre.

    Los métodos privados del dron aplican los efectos de las acciones, y solo
    los llaman las acciones durante la simulación. Siguiendo el modelo de las
    acciones durativas de PDDL, cada acción que ocupa solo un brazo tiene dos,
    ``_iniciar_*`` (efectos ``at start``) y ``_terminar_*`` (efectos ``at end``),
    y ``MoverTransportador`` reutiliza los de coger y soltar un transportador.

    Al empezar, se comprueban las condiciones de la acción, p. ej. que el dron
    esté en la misma localización que la caja y que el brazo esté libre. Si la
    acción coge una caja o un transportador, o mete una caja en un transportador
    o la saca, además se reserva lo que usa, para que ninguna otra acción que se
    solape en el tiempo pueda usarlo. Al terminar, se aplica el resultado, y la
    caja o el transportador queda donde lo deja la acción: en el brazo, dentro de
    un transportador, con una persona o en la localización. Entregar y soltar solo
    comprueban al empezar, porque la caja o el transportador no sale del brazo
    hasta el final.

    Moverse no se divide en dos métodos: ``_mover()`` aplica todo el movimiento
    al final (``at end``). Mientras dura el movimiento, el dron y lo que lleva
    siguen figurando en el origen, pero ninguna acción puede tratarlos como si
    estuvieran allí: el dron no puede empezar otra acción hasta que llegue, y
    ningún otro dron puede coger lo que lleva en sus brazos, porque ya es suyo.

    Args:
        nombre: El nombre del dron en el dominio.
        localizacion: La localización donde empieza el dron.
        brazos: Los brazos del dron, como una lista o una tupla sin repeticiones.
            Cada brazo pertenece a un solo dron: ``Mundo`` rechaza un brazo que
            esté en dos drones. La lista puede estar vacía: un dron sin brazos
            solo puede moverse.
    """

    def __init__(
        self, nombre: str, localizacion: Localizacion, brazos: Sequence[Brazo]
    ) -> None:
        _validar_cadena(nombre, "nombre")
        _validar_objeto_localizacion(localizacion)
        _validar_lista_brazos(brazos)

        self._nombre = nombre
        self._localizacion = localizacion
        # El dron guarda su propia lista, para que los cambios posteriores en la
        # lista de quien llama no lo afecten.
        self._brazos = list(brazos)

    def __repr__(self) -> str:
        return f"Dron({self._nombre!r})"

    def __str__(self) -> str:
        brazos_info = ""
        for brazo in self._brazos:
            brazos_info += f"  - {brazo}\n"
        return (
            f"Dron(nombre={self._nombre}, localizacion={self._localizacion}, "
            f"brazos=\n{brazos_info})"
        )

    # ------------------------------------------------------------------
    # Movimiento
    # ------------------------------------------------------------------

    def _mover(self, destino: Localizacion) -> None:
        """Cambia la localización del dron y de todo lo que lleva.

        Mueve con él las cajas que sujetan sus brazos y los transportadores que
        llevan, y cada transportador mueve las cajas que tiene dentro. Lo llama el
        ``_terminar_ejecucion()`` de ``Mover`` y de ``MoverTransportador``, porque
        el movimiento es un efecto ``at end``.

        No comprueba nada, porque el movimiento ya es válido cuando se llama:
        ``Mover`` y ``MoverTransportador`` rechazan un origen igual al destino al
        construirse y comprueban que el dron está en el origen cuando empiezan
        (``_exigir_en()``), y ``Simulacion`` no deja empezar ninguna otra acción
        del dron mientras dura el movimiento.
        """
        origen = self._localizacion

        numero_de_cajas_sujetas = 0
        numero_de_transportadores_sujetos = 0

        self._localizacion = destino

        for brazo in self._brazos:
            if brazo.caja is not None:
                brazo.caja._mover(destino)
                numero_de_cajas_sujetas += 1

            if brazo.transportador is not None:
                # El mensaje solo cuenta lo que llevan los brazos, no las cajas que
                # hay dentro del transportador.
                brazo.transportador._mover(destino)
                numero_de_transportadores_sujetos += 1

        _registrador.info(
            "El dron %s se ha movido de %s a %s%s",
            self._nombre,
            origen,
            self._localizacion,
            self._describir_sujetos(
                numero_de_cajas_sujetas, numero_de_transportadores_sujetos
            ),
        )

    @staticmethod
    def _describir_sujetos(
        numero_de_cajas_sujetas: int, numero_de_transportadores_sujetos: int
    ) -> str:
        """Devuelve el final del mensaje de movimiento que dice qué lleva el dron.

        Args:
            numero_de_cajas_sujetas: El número de cajas que sujetan los brazos del dron.
            numero_de_transportadores_sujetos: El número de transportadores que
                lleva el dron.

        Returns:
            Un texto como ``" con 2 cajas y 1 transportador"``, que empieza por un
            espacio, o una cadena vacía si el dron no lleva nada.
        """
        partes = []
        if numero_de_cajas_sujetas:
            partes.append(_describir_cantidad(numero_de_cajas_sujetas, Caja))
        if numero_de_transportadores_sujetos:
            partes.append(
                _describir_cantidad(numero_de_transportadores_sujetos, Transportador)
            )

        if not partes:
            return ""
        return f" con {' y '.join(partes)}"

    def _exigir_en(self, localizacion: Localizacion) -> None:
        """Lanza ``ValueError`` si el dron no está en ``localizacion``.

        Lo llama el ``_iniciar_ejecucion()`` de ``Mover`` y de
        ``MoverTransportador``, porque estar en el origen es una condición
        ``at start``.
        """
        if self._localizacion != localizacion:
            msg_localizacion_dron = (
                f"{_con_articulo(self)} no está en {_con_articulo(localizacion)}, "
                f"está en {_con_articulo(self._localizacion)}"
            )
            raise ValueError(msg_localizacion_dron)

    def _exigir_junto_a(self, objeto: Caja | Transportador | Persona) -> None:
        """Lanza ``ValueError`` si el dron no está donde está ``objeto``.

        Lo llaman los ``_iniciar_*`` de coger una caja o un transportador, de
        entregar una caja y de meter una caja en un transportador o sacarla,
        porque el dron tiene que estar donde está la caja, el transportador o la
        persona. Soltar no lo necesita: lo que se suelta va en un brazo del dron,
        así que está donde está él.
        """
        if self._localizacion != objeto.localizacion:
            msg_localizacion = (
                f"{_con_articulo(self)} está en {_con_articulo(self._localizacion)}, "
                f"pero {_con_articulo(objeto)} está en "
                f"{_con_articulo(objeto.localizacion)}"
            )
            raise ValueError(msg_localizacion)

    # ------------------------------------------------------------------
    # Transportadores: coger y soltar
    # ------------------------------------------------------------------

    def _exigir_propietario_transportador(
        self, transportador: Transportador, intento: str
    ) -> None:
        """Lanza ``ValueError`` si este dron no es el que sujeta el transportador.

        Lo llama ``_iniciar_soltar_transportador()``: solo el dron que sujeta un
        transportador puede soltarlo.

        Args:
            transportador: El transportador que tiene que sujetar el dron.
            intento: El verbo, en infinitivo, de lo que el dron no puede hacer con
                un transportador que no sujeta, p. ej. ``"soltar"``. El mensaje
                dice "el dron dron1 no puede soltar el transportador
                transportador1, …".
        """
        propietario = transportador.propietario_actual
        if propietario is not self:
            quien_lo_sujeta = (
                "ningún dron lo sujeta"
                if propietario is None
                else f"lo sujeta {_con_articulo(propietario)}"
            )
            msg_propietario_transportador = (
                f"{_con_articulo(self)} no puede {intento} "
                f"{_con_articulo(transportador)}, {quien_lo_sujeta}"
            )
            raise ValueError(msg_propietario_transportador)

    def _iniciar_coger_transportador(
        self, brazo: Brazo, transportador: Transportador
    ) -> None:
        """Reclama el transportador para este dron, que lo sujeta desde ahora.

        El brazo tiene que estar libre, ningún dron puede sujetar ya el
        transportador, no se puede estar metiendo ninguna caja en él ni sacándola
        y tiene que estar en la localización del dron. Desde ahora y hasta que se
        suelte, ninguna otra acción puede cogerlo, meter cajas en él ni sacarlas.
        Todavía no reserva el brazo: eso se hace al final, en
        ``_terminar_coger_transportador()``.
        """
        brazo._exigir_libre()

        intento = f"{_con_articulo(transportador)} no se puede coger"
        transportador._exigir_no_sujeto(intento)
        transportador._exigir_sin_carga_ni_descarga_en_curso(intento)

        self._exigir_junto_a(transportador)

        transportador._coger(self, brazo)

        _registrador.info(
            "El dron %s ha empezado a coger el transportador %s con el brazo %s",
            self._nombre,
            transportador.nombre,
            brazo.nombre,
        )

    def _terminar_coger_transportador(
        self, brazo: Brazo, transportador: Transportador
    ) -> None:
        """Reserva el brazo para el transportador: ahora el dron lo lleva.

        No comprueba que el dron sujeta el transportador, porque sigue siendo
        así desde ``_iniciar_coger_transportador()``: este dron solo podría
        soltarlo con este mismo brazo, que está ocupado por la acción, y otro
        dron no puede soltar un transportador que no sujeta. Tampoco comprueba
        que el brazo sigue libre: ``Simulacion`` no deja que otra acción del dron
        use el mismo brazo mientras tanto.
        """
        brazo._poner_transportador(transportador)

        _registrador.info(
            "El dron %s ha cogido el transportador %s con el brazo %s",
            self._nombre,
            transportador.nombre,
            brazo.nombre,
        )

    def _iniciar_soltar_transportador(
        self, brazo: Brazo, transportador: Transportador
    ) -> None:
        """Comprueba que el dron puede soltar el transportador que sujeta con el brazo.

        El transportador tiene que estar sujeto por este dron y con este brazo.
        Todavía no cambia nada: el dron lo sigue sujetando hasta el final.
        """
        self._exigir_propietario_transportador(transportador, "soltar")

        transportador._exigir_sujeto_con(
            brazo,
            f"{_con_articulo(self)} no puede soltar "
            f"{_con_articulo(transportador)} con {_con_articulo(brazo)}",
        )

        _registrador.info(
            "El dron %s ha empezado a soltar el transportador %s, "
            "que sujeta con el brazo %s",
            self._nombre,
            transportador.nombre,
            brazo.nombre,
        )

    def _terminar_soltar_transportador(
        self, brazo: Brazo, transportador: Transportador
    ) -> None:
        """Suelta el transportador: ni el dron ni su brazo lo sujetan ya.

        Desde este momento, cualquier dron puede cogerlo, y se pueden meter cajas
        en él o sacarlas. No comprueba nada, porque lo que comprobó
        ``_iniciar_soltar_transportador()`` sigue siendo cierto: el
        transportador solo se suelta aquí, este dron solo podría soltarlo con
        este mismo brazo, que está ocupado por la acción, y otro dron no puede
        soltar un transportador que no sujeta.
        """
        brazo._quitar_transportador()
        transportador._soltar()

        _registrador.info(
            "El dron %s ha soltado el transportador %s, que sujetaba con el brazo %s",
            self._nombre,
            transportador.nombre,
            brazo.nombre,
        )

    # ------------------------------------------------------------------
    # Cajas: coger, entregar y soltar
    # ------------------------------------------------------------------

    def _iniciar_coger_caja(self, brazo: Brazo, caja: Caja) -> None:
        """Reclama la caja para este dron, que es su propietario desde ahora.

        La caja tiene que estar disponible y en la localización del dron, y el
        brazo tiene que estar libre. Desde ahora, ninguna otra acción puede
        cogerla. Todavía no pone la caja en el brazo: eso se hace al final, en
        ``_terminar_coger_caja()``.
        """
        self._exigir_junto_a(caja)

        brazo._exigir_libre()

        # Si la caja ya es de este dron, el mensaje de _asignar_a() ("pertenece
        # al dron dron1") parecería decir que no puede coger su propia caja.
        if caja.propietario_actual is self:
            brazo_que_la_sujeta = next(
                (otro for otro in self._brazos if otro.caja is caja), None
            )
            que_hace_con_ella = (
                f"ya la sujeta con {_con_articulo(brazo_que_la_sujeta)}"
                if brazo_que_la_sujeta is not None
                else "ya la está cogiendo o sacando de un transportador con otro brazo"
            )
            msg_caja_ya_del_dron = (
                f"{_con_articulo(self)} no puede coger {_con_articulo(caja)}, "
                f"{que_hace_con_ella}"
            )
            raise ValueError(msg_caja_ya_del_dron)

        # Si la caja no está disponible, _asignar_a() lanza el error.
        caja._asignar_a(self)

        _registrador.info(
            "El dron %s ha empezado a coger la caja %s con el brazo %s",
            self._nombre,
            caja.nombre,
            brazo.nombre,
        )

    def _terminar_coger_caja(self, brazo: Brazo, caja: Caja) -> None:
        """Pone la caja en el brazo: ahora el dron la lleva.

        No comprueba que la caja sigue siendo del dron, porque nada puede
        cambiarlo desde ``_iniciar_coger_caja()``: ya no está disponible, así que
        ninguna otra acción puede cogerla, y para soltarla, entregarla o meterla
        en un transportador, un brazo tiene que sujetarla. Tampoco comprueba que
        el brazo sigue libre: ``Simulacion`` no deja que otra acción del dron use
        el mismo brazo mientras tanto.
        """
        brazo._poner_caja(caja)

        _registrador.info(
            "La caja %s está ahora en el brazo %s del dron %s",
            caja.nombre,
            brazo.nombre,
            self._nombre,
        )

    def _exigir_necesidad_persona(self, persona: Persona, caja: Caja) -> None:
        """Lanza ``ValueError`` si la persona no necesita el contenido de la caja.

        Lo llaman ``_iniciar_entregar_caja()`` y ``_terminar_entregar_caja()``:
        entre el inicio y el final de una entrega, otra entrega del mismo
        contenido puede cubrir la necesidad.
        """
        if caja.contenido not in persona.necesidades:
            msg_necesidad_persona = (
                f"{_con_articulo(caja)} no se puede entregar a "
                f"{_con_articulo(persona)}: tiene '{caja.contenido}', y la persona "
                f"{_describir_necesidades(persona.necesidades)}"
            )
            raise ValueError(msg_necesidad_persona)

    def _iniciar_entregar_caja(
        self, brazo: Brazo, caja: Caja, persona: Persona
    ) -> None:
        """Comprueba que la caja se puede entregar a la persona.

        El dron y la persona tienen que estar en la misma localización, la
        persona tiene que necesitar el contenido de la caja y el brazo tiene que
        sujetar la caja. Todavía no cambia nada: la caja sigue en el brazo y se
        entrega a la persona al final.
        """
        self._exigir_junto_a(persona)

        self._exigir_necesidad_persona(persona, caja)

        brazo._exigir_sujetando(caja)

        _registrador.info(
            "El dron %s ha empezado a entregar la caja %s del brazo %s a la persona %s",
            self._nombre,
            caja.nombre,
            brazo.nombre,
            persona.nombre,
        )

    def _terminar_entregar_caja(
        self, brazo: Brazo, caja: Caja, persona: Persona
    ) -> None:
        """Entrega la caja a la persona y libera el brazo.

        Si la persona dejó de necesitar el contenido entre el inicio y el final
        (terminó antes otra entrega del mismo contenido), lanza ``ValueError`` y
        la caja se queda en el brazo. Lo demás que comprobó
        ``_iniciar_entregar_caja()`` sigue siendo cierto: la caja no puede salir
        del brazo, que está ocupado por la acción, el dron no se puede mover
        mientras tanto y la persona nunca se mueve.
        """
        # Se comprueba otra vez antes de cambiar nada, para que una entrega que
        # no puede terminar deje la caja en el brazo, no medio entregada.
        self._exigir_necesidad_persona(persona, caja)

        caja._liberar()
        persona._anadir_caja_poseida(caja)
        brazo._quitar_caja()

        _registrador.info(
            "La caja %s ha salido del brazo %s del dron %s "
            "y se ha entregado a la persona %s",
            caja.nombre,
            brazo.nombre,
            self._nombre,
            persona.nombre,
        )

    def _iniciar_soltar(self, brazo: Brazo, caja: Caja) -> None:
        """Comprueba que el dron puede soltar la caja que sujeta con el brazo.

        El brazo tiene que sujetar la caja. Todavía no cambia nada: la caja sigue
        en el brazo hasta el final.
        """
        brazo._exigir_sujetando(caja)

        _registrador.info(
            "El dron %s ha empezado a soltar la caja %s del brazo %s",
            self._nombre,
            caja.nombre,
            brazo.nombre,
        )

    def _terminar_soltar(self, brazo: Brazo, caja: Caja) -> None:
        """Suelta la caja, sin entregarla a una persona.

        El brazo queda libre y la caja, disponible otra vez en la localización del
        dron para que cualquier dron la coja. No comprueba nada, porque lo que
        comprobó ``_iniciar_soltar()`` sigue siendo cierto: la caja no puede salir
        del brazo, que está ocupado por la acción.
        """
        caja._liberar()
        brazo._quitar_caja()

        _registrador.info(
            "La caja %s se ha soltado del brazo %s del dron %s en la localización %s",
            caja.nombre,
            brazo.nombre,
            self._nombre,
            self._localizacion,
        )

    # ------------------------------------------------------------------
    # Cajas en un transportador: poner y sacar
    # ------------------------------------------------------------------

    def _iniciar_poner_caja_en_transportador(
        self, brazo: Brazo, caja: Caja, transportador: Transportador
    ) -> None:
        """Reserva un hueco del transportador para la caja que sujeta el brazo.

        El dron y el transportador tienen que estar en la misma localización,
        ningún dron puede estar sujetando el transportador, el brazo tiene que
        sujetar la caja y el transportador tiene que tener un hueco libre. La
        caja sigue en el brazo hasta el final. Desde este momento y hasta
        entonces, el hueco está reservado y el transportador no se puede coger.
        """
        self._exigir_junto_a(transportador)

        transportador._exigir_no_sujeto(
            f"{_con_articulo(caja)} no se puede meter en {_con_articulo(transportador)}"
        )

        brazo._exigir_sujetando(caja)

        if not transportador._tiene_hueco_libre:
            msg_capacidad_maxima_transportador = (
                f"{_con_articulo(transportador)} ha llegado a su capacidad "
                f"máxima de {transportador.capacidad}, contando las cajas que se están "
                "metiendo en él o sacando de él"
            )
            raise ValueError(msg_capacidad_maxima_transportador)

        transportador._reservar_hueco(caja)

        _registrador.info(
            "El dron %s ha empezado a meter la caja %s del brazo %s "
            "en el transportador %s",
            self._nombre,
            caja.nombre,
            brazo.nombre,
            transportador.nombre,
        )

    def _terminar_poner_caja_en_transportador(
        self, brazo: Brazo, caja: Caja, transportador: Transportador
    ) -> None:
        """Pasa la caja del brazo al transportador.

        Desde ahora, esta carga ya no impide coger el transportador. No comprueba
        nada, porque lo que comprobó ``_iniciar_poner_caja_en_transportador()``
        sigue siendo cierto. El hueco está reservado desde el inicio, así que hay
        sitio para la caja. El transportador no se ha podido coger desde entonces,
        así que nadie lo sujeta y sigue en la localización del dron. La caja sigue
        en el brazo, que está ocupado por la acción, y el dron no se puede mover
        mientras tanto.
        """
        transportador._anadir_caja(caja)
        # _asignar_a() solo acepta una caja disponible, así que primero se libera
        # del dron.
        caja._liberar()
        brazo._quitar_caja()
        caja._asignar_a(transportador)

        _registrador.info(
            "La caja %s se ha metido en el transportador %s, que ahora tiene dentro %s",
            caja.nombre,
            transportador.nombre,
            _describir_cantidad(transportador._numero_de_cajas_dentro, Caja),
        )

    def _iniciar_sacar_caja_de_transportador(
        self, brazo: Brazo, caja: Caja, transportador: Transportador
    ) -> None:
        """Saca la caja del transportador: este dron es su propietario desde el inicio.

        El dron y el transportador tienen que estar en la misma localización, la
        caja tiene que estar dentro del transportador y no se puede estar sacando
        ya (otro dron, o el otro brazo de este), ningún dron puede estar
        sujetando el transportador, y el brazo tiene que estar libre. El
        transportador no se puede coger hasta que termine la descarga. La caja
        sigue ocupando su hueco hasta el final de la descarga, así que ninguna
        carga puede usarlo mientras tanto.
        """
        self._exigir_junto_a(transportador)

        # Una carga no mete la caja en cajas_dentro hasta que termina, y una
        # descarga la quita en cuanto empieza. Así que, si hay una carga o otra
        # descarga de esta caja en curso, la comprobación de abajo solo diría
        # "no está en el transportador". Estas comprobaciones indican por qué.
        # El dron de esa otra acción es el propietario de la caja, así que el mensaje
        # puede nombrarlo.
        if caja in transportador._cajas_entrantes:
            msg_caja_entrando_transportador = (
                f"{_con_articulo(caja)} no se puede sacar "
                f"{_con_preposicion_de(_con_articulo(transportador))}, "
                f"{caja._describir_propietario()} todavía la está metiendo"
            )
            raise ValueError(msg_caja_entrando_transportador)

        if caja in transportador._cajas_salientes:
            msg_caja_ya_saliendo_transportador = (
                f"{_con_articulo(caja)} no se puede sacar "
                f"{_con_preposicion_de(_con_articulo(transportador))}, "
                f"{caja._describir_propietario()} ya la está sacando"
            )
            raise ValueError(msg_caja_ya_saliendo_transportador)

        if caja not in transportador.cajas_dentro:
            msg_caja_no_en_transportador = (
                f"{_con_articulo(caja)} no está en {_con_articulo(transportador)}"
            )
            raise ValueError(msg_caja_no_en_transportador)

        transportador._exigir_no_sujeto(
            f"{_con_articulo(caja)} no se puede sacar "
            f"{_con_preposicion_de(_con_articulo(transportador))}"
        )

        brazo._exigir_libre()

        # _asignar_a() solo acepta una caja disponible, así que primero se libera
        # del transportador.
        caja._liberar()
        caja._asignar_a(self)
        transportador._quitar_caja(caja)
        transportador._anadir_caja_saliente(caja)

        _registrador.info(
            "El dron %s ha empezado a sacar la caja %s del transportador %s "
            "con el brazo %s",
            self._nombre,
            caja.nombre,
            transportador.nombre,
            brazo.nombre,
        )

    def _terminar_sacar_caja_de_transportador(
        self, brazo: Brazo, caja: Caja, transportador: Transportador
    ) -> None:
        """Pone la caja en el brazo: ahora el dron la lleva.

        Desde ahora, esta descarga ya no impide coger el transportador, y el hueco
        de la caja queda libre. No comprueba que la caja sigue siendo del dron,
        porque nada puede cambiarlo desde el inicio: ninguna otra acción puede
        cogerla ni sacarla otra vez, y para soltarla, entregarla o meterla en un
        transportador, un brazo tiene que sujetarla. Tampoco comprueba que el
        brazo sigue libre: ``Simulacion`` no deja que otra acción del dron use el
        mismo brazo mientras tanto.
        """
        brazo._poner_caja(caja)
        transportador._quitar_caja_saliente(caja)

        _registrador.info(
            "La caja %s está ahora en el brazo %s del dron %s, "
            "y el transportador %s tiene dentro %s",
            caja.nombre,
            brazo.nombre,
            self._nombre,
            transportador.nombre,
            _describir_cantidad(transportador._numero_de_cajas_dentro, Caja),
        )

    # ------------------------------------------------------------------
    # Propiedades
    # ------------------------------------------------------------------

    @property
    def nombre(self) -> str:
        """El nombre del dron."""
        return self._nombre

    @property
    def localizacion(self) -> Localizacion:
        """La localización donde está ahora el dron."""
        return self._localizacion

    @property
    def brazos(self) -> list[Brazo]:
        """Los brazos del dron, como copia de la lista interna."""
        return list(self._brazos)
