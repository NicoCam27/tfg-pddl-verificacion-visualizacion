"""Validadores de los argumentos de los objetos, las acciones y los objetivos.

Cada función comprueba un argumento al construir: lanza ``TypeError`` o
``ValueError`` con un mensaje que nombra el argumento, o devuelve ``None``. El
tipo de un número o de una cadena lo comprueban los validadores comunes de
``simulador_pddl.tipos_basicos``. Al final están las funciones que escriben
partes de los mensajes: ``_con_articulo()``, ``_con_preposicion_a()`` y
``_con_preposicion_de()`` escriben un objeto con su artículo, ``_tipo_en_plural()``,
``_tipo_con_articulo_indefinido()`` y ``_describir_cantidad()``, un tipo en plural,
con su artículo indefinido o con una cantidad, y ``_describir_necesidades()``, lo que
necesita una persona.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from simulador_pddl.tipos_basicos import _validar_entero

if TYPE_CHECKING:
    from simulador_pddl.objetos import _ObjetoDominio
    from simulador_pddl.objetos.brazo import Brazo
    from simulador_pddl.objetos.contenido import Contenido
    from simulador_pddl.objetos.dron import Dron

# Validadores de los argumentos de cada objeto
# Cada validador de un tipo de objeto importa su clase dentro de la función, para
# evitar una importación circular.


def _validar_objeto_brazo(brazo: object) -> None:
    """Lanza ``TypeError`` si ``brazo`` no es un ``Brazo``."""
    from simulador_pddl.objetos.brazo import Brazo

    if not isinstance(brazo, Brazo):
        msg_objeto_brazo = f"'brazo' debe ser un objeto Brazo, se recibió {brazo!r}"
        raise TypeError(msg_objeto_brazo)


def _validar_objeto_caja(caja: object) -> None:
    """Lanza ``TypeError`` si ``caja`` no es una ``Caja``."""
    from simulador_pddl.objetos.caja import Caja

    if not isinstance(caja, Caja):
        msg_objeto_caja = f"'caja' debe ser un objeto Caja, se recibió {caja!r}"
        raise TypeError(msg_objeto_caja)


def _validar_objeto_transportador(transportador: object) -> None:
    """Lanza ``TypeError`` si ``transportador`` no es un ``Transportador``."""
    from simulador_pddl.objetos.transportador import Transportador

    if not isinstance(transportador, Transportador):
        msg_objeto_transportador = (
            "'transportador' debe ser un objeto Transportador, "
            f"se recibió {transportador!r}"
        )
        raise TypeError(msg_objeto_transportador)


def _validar_objeto_dron(dron: object) -> None:
    """Lanza ``TypeError`` si ``dron`` no es un ``Dron``."""
    from simulador_pddl.objetos.dron import Dron

    if not isinstance(dron, Dron):
        msg_objeto_dron = f"'dron' debe ser un objeto Dron, se recibió {dron!r}"
        raise TypeError(msg_objeto_dron)


def _validar_objeto_localizacion(
    localizacion: object, nombre: str = "localizacion"
) -> None:
    """Lanza ``TypeError`` si ``localizacion`` no es una ``Localizacion``.

    ``nombre`` es el nombre del argumento que aparece en el mensaje de error.
    Hace falta porque una localización llega en argumentos con nombres
    distintos: ``localizacion`` en los objetos y los objetivos, y ``origen`` y
    ``destino`` en ``Mover`` y ``MoverTransportador``. Así el mensaje nombra el
    argumento con el valor incorrecto, p. ej. ``'destino' debe ser un objeto
    Localizacion``.
    """
    from simulador_pddl.objetos.localizacion import Localizacion

    if not isinstance(localizacion, Localizacion):
        msg_objeto_localizacion = (
            f"'{nombre}' debe ser un objeto Localizacion, se recibió {localizacion!r}"
        )
        raise TypeError(msg_objeto_localizacion)


def _validar_objeto_persona(persona: object) -> None:
    """Lanza ``TypeError`` si ``persona`` no es una ``Persona``."""
    from simulador_pddl.objetos.persona import Persona

    if not isinstance(persona, Persona):
        msg_objeto_persona = (
            f"'persona' debe ser un objeto Persona, se recibió {persona!r}"
        )
        raise TypeError(msg_objeto_persona)


def _validar_objeto_contenido(contenido: object) -> None:
    """Lanza ``TypeError`` si ``contenido`` no es un ``Contenido``."""
    from simulador_pddl.objetos.contenido import Contenido

    if not isinstance(contenido, Contenido):
        msg_objeto_contenido = (
            f"'contenido' debe ser un objeto Contenido, se recibió {contenido!r}"
        )
        raise TypeError(msg_objeto_contenido)


def _validar_necesidades(necesidades: object) -> None:
    """Lanza un error si ``necesidades`` no tiene un tipo válido o repite un contenido.

    Los valores válidos son ``None``, un ``Contenido`` y una lista o una tupla de
    objetos ``Contenido`` distintos. Dos contenidos con el mismo nombre son el
    mismo contenido.

    Raises:
        TypeError: Si ``necesidades`` no es ``None``, un ``Contenido`` ni una lista
            o una tupla de objetos ``Contenido``.
        ValueError: Si un contenido aparece más de una vez.
    """
    from simulador_pddl.objetos.contenido import Contenido

    es_grupo_de_contenidos = isinstance(necesidades, (list, tuple)) and all(
        isinstance(necesidad, Contenido) for necesidad in necesidades
    )
    if (
        necesidades is not None
        and not isinstance(necesidades, Contenido)
        and not es_grupo_de_contenidos
    ):
        msg_necesidades = (
            "'necesidades' debe ser un objeto Contenido, o una lista o una tupla "
            f"de objetos Contenido, se recibió {necesidades!r}"
        )
        raise TypeError(msg_necesidades)

    if isinstance(necesidades, (list, tuple)):
        vistos: set[Contenido] = set()
        for necesidad in necesidades:
            if necesidad in vistos:
                msg_necesidades_unicas = (
                    "'necesidades' no puede repetir contenidos, "
                    f"{_con_articulo(necesidad)} aparece más de una vez"
                )
                raise ValueError(msg_necesidades_unicas)
            vistos.add(necesidad)


def _validar_lista_brazos(brazos: object) -> None:
    """Lanza un error si ``brazos`` no es una lista o una tupla de brazos distintos.

    Raises:
        TypeError: Si ``brazos`` no es una lista o una tupla, o contiene algo que
            no es un brazo.
        ValueError: Si un brazo aparece más de una vez.
    """
    from simulador_pddl.objetos.brazo import Brazo

    if not isinstance(brazos, (list, tuple)):
        msg_lista = f"'brazos' debe ser una lista o una tupla, se recibió {brazos!r}"
        raise TypeError(msg_lista)

    if not all(isinstance(brazo, Brazo) for brazo in brazos):
        msg_lista_brazos = (
            f"'brazos' solo puede contener objetos Brazo, se recibió {brazos!r}"
        )
        raise TypeError(msg_lista_brazos)

    if len(brazos) != len(set(brazos)):
        msg_lista_brazos_unicos = (
            "'brazos' debe contener objetos Brazo distintos, "
            "un mismo objeto Brazo no puede aparecer más de una vez"
        )
        raise ValueError(msg_lista_brazos_unicos)


def _validar_capacidad(capacidad: object) -> None:
    """Lanza un error si ``capacidad`` no es un entero mayor que 0.

    Raises:
        TypeError: Si ``capacidad`` no es un entero.
        ValueError: Si ``capacidad`` es 0 o negativa.
    """
    if _validar_entero(capacidad, "capacidad") < 1:
        msg_rango_capacidad = (
            f"'capacidad' debe ser mayor que 0, se recibió {capacidad!r}"
        )
        raise ValueError(msg_rango_capacidad)


# Validación de a qué dron pertenece un brazo


def _validar_brazo_en_dron(dron: Dron, brazo: Brazo) -> None:
    """Lanza ``ValueError`` si ``brazo`` no es uno de los brazos de ``dron``."""
    if brazo not in dron.brazos:
        msg_propietario_brazo = (
            f"{_con_articulo(brazo)} no forma parte "
            f"{_con_preposicion_de(_con_articulo(dron))}"
        )
        raise ValueError(msg_propietario_brazo)


# Objetos con su artículo, para los mensajes de error


# El artículo, el nombre y el plural de cada tipo de objeto.
_GRAMATICA_TIPOS = {
    "Brazo": ("el", "brazo", "brazos"),
    "Caja": ("la", "caja", "cajas"),
    "Contenido": ("el", "contenido", "contenidos"),
    "Dron": ("el", "dron", "drones"),
    "Localizacion": ("la", "localización", "localizaciones"),
    "Persona": ("la", "persona", "personas"),
    "Transportador": ("el", "transportador", "transportadores"),
}


def _con_articulo(objeto: _ObjetoDominio) -> str:
    """Devuelve el objeto con su artículo y su tipo, p. ej. ``"la caja caja1"``.

    El nombre de un contenido va entre comillas simples, como en el resto de los
    mensajes: ``"el contenido 'comida'"``.
    """
    articulo, tipo, _ = _GRAMATICA_TIPOS[type(objeto).__name__]
    nombre = f"'{objeto.nombre}'" if tipo == "contenido" else objeto.nombre
    return f"{articulo} {tipo} {nombre}"


def _tipo_en_plural(objeto: _ObjetoDominio) -> str:
    """Devuelve el tipo del objeto en plural, p. ej. ``"cajas"``."""
    _, _, plural = _GRAMATICA_TIPOS[type(objeto).__name__]
    return plural


def _tipo_con_articulo_indefinido(objeto: _ObjetoDominio) -> str:
    """Devuelve el tipo del objeto con el artículo indefinido, p. ej. ``"una caja"``."""
    articulo, tipo, _ = _GRAMATICA_TIPOS[type(objeto).__name__]
    return f"{'un' if articulo == 'el' else 'una'} {tipo}"


def _describir_cantidad(numero: int, tipo: type[_ObjetoDominio]) -> str:
    """Devuelve ``numero`` con el nombre del tipo, en singular o en plural.

    Por ejemplo, devuelve ``"1 caja"`` o ``"2 cajas"``.
    """
    _, singular, plural = _GRAMATICA_TIPOS[tipo.__name__]
    return f"{numero} {singular if numero == 1 else plural}"


def _con_preposicion_a(texto: str) -> str:
    """Devuelve ``texto`` precedido de ``"a"``, p. ej. ``"al dron dron1"``.

    ``texto`` empieza por su artículo (lo que devuelve ``_con_articulo()``) o es
    ``"nadie"`` (lo que devuelve ``Caja._describir_propietario()`` para una caja
    sin propietario). ``"a"`` y ``"el"`` se contraen en ``"al"``:
    ``"el dron dron1"`` da ``"al dron dron1"``, y ``"la persona persona1"``,
    ``"a la persona persona1"``.
    """
    if texto.startswith("el "):
        return "al " + texto.removeprefix("el ")
    return "a " + texto


def _con_preposicion_de(texto: str) -> str:
    """Devuelve ``texto`` precedido de ``"de"``, p. ej. ``"del dron dron1"``.

    ``texto`` empieza por su artículo (lo que devuelve ``_con_articulo()``).
    ``"de"`` y ``"el"`` se contraen en ``"del"``: ``"el transportador
    transportador1"`` da ``"del transportador transportador1"``, y
    ``"la caja caja1"``, ``"de la caja caja1"``.
    """
    if texto.startswith("el "):
        return "del " + texto.removeprefix("el ")
    return "de " + texto


# Necesidades de una persona, para los mensajes de error


def _describir_necesidades(necesidades: list[Contenido]) -> str:
    """Devuelve lo que necesita una persona, p. ej. ``"necesita 'comida' y 'agua'"``.

    Si la lista está vacía, devuelve ``"no necesita nada"``.
    """
    if not necesidades:
        return "no necesita nada"
    contenidos = [f"'{necesidad}'" for necesidad in necesidades]
    if len(contenidos) == 1:
        return f"necesita {contenidos[0]}"
    return f"necesita {', '.join(contenidos[:-1])} y {contenidos[-1]}"
