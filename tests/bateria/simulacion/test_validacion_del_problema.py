"""Pruebas de lo que ``Mundo`` acepta y rechaza al construirse.

``Mundo`` entrega sus listas a la simulación, que comprueba lo que se puede ver
sin ejecutar el plan. Primero se prueba lo que acepta. Después, lo que rechaza, en
cuatro grupos: un valor de tipo incorrecto, que lanza ``TypeError``; y tres clases
de valores del tipo correcto que no están permitidos, que lanzan ``ValueError``:
algo que no se ha declarado, algo que se repite o ya se ha usado (un nombre, un
brazo, una acción) y un objetivo que ningún plan puede lograr. Un error que ocurre
mientras se ejecuta un plan no se lanza: se devuelve en el ``InformeVerificacion``
(ver las pruebas de ``acciones/``).
"""

from __future__ import annotations

import unittest
from typing import Any

from bateria.apoyo.contenidos_y_localizaciones import (
    AGUA,
    COMIDA,
    DEPOSITO,
    MEDICINA,
)
from simulador_pddl.acciones import (
    CogerCaja,
    CogerTransportador,
    EntregarCaja,
    Mover,
)
from simulador_pddl.mundo import Mundo
from simulador_pddl.objetivos import (
    DronEnLocalizacion,
    PersonaTieneContenido,
    TransportadorEnLocalizacion,
)
from simulador_pddl.objetos import (
    Brazo,
    Caja,
    Contenido,
    Dron,
    Localizacion,
    Persona,
    Transportador,
)
from simulador_pddl.simulacion import InformeVerificacion

# El tipo de los elementos de cada lista que recibe Mundo, por el nombre del argumento.
TIPO_DE_CADA_ARGUMENTO = {
    "acciones": "Accion",
    "localizaciones": "Localizacion",
    "drones": "Dron",
    "cajas": "Caja",
    "personas": "Persona",
    "contenidos": "Contenido",
    "transportadores": "Transportador",
    "objetivos": "Objetivo",
}


class EscenarioDeConstruccion(unittest.TestCase):
    """Base de las pruebas del módulo: un problema pequeño que ``Mundo`` acepta.

    No tiene pruebas propias.
    """

    def setUp(self) -> None:
        """Crea los objetos de un problema pequeño, una acción y un objetivo.

        ``Mundo`` los acepta: las pruebas parten de ellos y cambian una sola cosa.
        """
        self.brazo = Brazo("brazo")
        self.dron = Dron("dron1", DEPOSITO, [self.brazo])
        self.caja = Caja("caja1", DEPOSITO, COMIDA)
        self.persona = Persona("persona1", DEPOSITO, COMIDA)
        self.transportador = Transportador("transportador1", DEPOSITO, 4)

        self.coger_caja = CogerCaja(self.dron, self.brazo, self.caja, inicio_sim=0)
        self.objetivo = PersonaTieneContenido(self.persona, COMIDA)

    def objetos(self) -> dict[str, list[Any]]:
        """Devuelve los objetos del problema, sin lista de transportadores."""
        return {
            "localizaciones": [DEPOSITO],
            "drones": [self.dron],
            "cajas": [self.caja],
            "personas": [self.persona],
            "contenidos": [COMIDA, MEDICINA],
        }

    def comprobar_rechazo(self, mensaje: str, **cambios: Any) -> None:
        """Comprueba que ``Mundo`` lanza ``ValueError`` con ``mensaje``.

        El mundo se construye con el plan y el problema de partida, cambiando los
        argumentos que se dan en ``cambios`` (p. ej. ``acciones``, ``drones`` u
        ``objetivos``).
        """
        argumentos = {"acciones": [self.coger_caja], **self.objetos(), **cambios}
        with self.assertRaises(ValueError) as contexto:
            Mundo(**argumentos)
        self.assertEqual(str(contexto.exception), mensaje)

    def comprobar_error_de_tipo(self, mensaje: str, **cambios: Any) -> None:
        """Comprueba lo mismo que ``comprobar_rechazo()``, con ``TypeError``."""
        argumentos = {"acciones": [self.coger_caja], **self.objetos(), **cambios}
        with self.assertRaises(TypeError) as contexto:
            Mundo(**argumentos)
        self.assertEqual(str(contexto.exception), mensaje)


class TestProblemasAceptados(EscenarioDeConstruccion):
    """Lo que ``Mundo`` acepta."""

    def test_el_problema_de_partida_se_acepta(self) -> None:
        """Comprueba que ``Mundo`` acepta el problema de partida de las pruebas.

        Se construye con sus objetos, su acción y su objetivo, sin cambiar nada. No
        tiene transportadores, que son opcionales.
        """
        Mundo(acciones=[self.coger_caja], **self.objetos(), objetivos=[self.objetivo])

    def test_acciones_objetos_y_objetivos_pueden_ser_tuplas(self) -> None:
        """Comprueba que cada lista que recibe ``Mundo`` se puede dar como una tupla.

        El mundo las devuelve siempre como listas.
        """
        mundo = Mundo(
            acciones=(self.coger_caja,),
            localizaciones=(DEPOSITO,),
            drones=(self.dron,),
            cajas=(self.caja,),
            personas=(self.persona,),
            contenidos=(COMIDA,),
            transportadores=(self.transportador,),
            objetivos=(self.objetivo,),
        )

        self.assertEqual(mundo.acciones, [self.coger_caja])
        self.assertEqual(mundo.localizaciones, [DEPOSITO])
        self.assertEqual(mundo.drones, [self.dron])
        self.assertEqual(mundo.cajas, [self.caja])
        self.assertEqual(mundo.personas, [self.persona])
        self.assertEqual(mundo.contenidos, [COMIDA])
        self.assertEqual(mundo.transportadores, [self.transportador])
        self.assertEqual(mundo.objetivos, [self.objetivo])

    def test_un_problema_sin_ningun_objeto_se_acepta(self) -> None:
        """Comprueba que todas las listas de objetos pueden estar vacías."""
        mundo = Mundo(
            acciones=[],
            localizaciones=[],
            drones=[],
            cajas=[],
            personas=[],
            contenidos=[],
        )

        self.assertEqual(mundo.verificar().veredicto, InformeVerificacion.EJECUTABLE)

    def test_dos_acciones_con_los_mismos_argumentos_se_juzgan_al_ejecutar(
        self,
    ) -> None:
        """Comprueba que dos acciones iguales, que no son la misma, llegan a ejecutarse.

        ``Mundo`` no las rechaza al construirse: son dos pasos del plan. Es al
        ejecutarlo cuando la segunda choca con la primera, y eso lo dice el informe,
        no una excepción.
        """
        otra_igual = CogerCaja(self.dron, self.brazo, self.caja, inicio_sim=0)
        mundo = Mundo(acciones=[self.coger_caja, otra_igual], **self.objetos())

        informe = mundo.verificar()

        self.assertEqual(informe.veredicto, InformeVerificacion.NO_EJECUTABLE)
        self.assertIs(informe.accion_fallida, otra_igual)

    def test_un_objetivo_repetido_se_acepta(self) -> None:
        """Comprueba que el mismo objetivo se puede dar más de una vez.

        Se da tres veces: dos con el mismo objeto y otra con uno igual. Un objetivo
        repetido significa lo mismo que uno solo, como un literal repetido en el
        objetivo de un problema PDDL, así que no se rechaza. El veredicto no cambia,
        y el informe tiene un estado por cada vez que se dio.
        """
        otro_igual = PersonaTieneContenido(self.persona, COMIDA)
        objetivos = [self.objetivo, self.objetivo, otro_igual]
        entregar_caja = EntregarCaja(
            self.dron, self.brazo, self.caja, self.persona, inicio_sim=1
        )
        mundo = Mundo(
            acciones=[self.coger_caja, entregar_caja],
            **self.objetos(),
            objetivos=objetivos,
        )

        informe = mundo.verificar()

        self.assertEqual(mundo.objetivos, objetivos)
        self.assertEqual(informe.veredicto, InformeVerificacion.VALIDO)
        self.assertEqual(len(informe.objetivos_cumplidos), 3)

    def test_objetivo_ya_cumplido_se_acepta_sin_la_necesidad(self) -> None:
        """Comprueba que un objetivo que ya se cumple no se rechaza.

        Tras entregar la caja de comida, la persona ya no necesita comida, pero
        la posee. Lo habitual es que cada mundo tenga sus propios objetos, pero si
        se construye uno nuevo sobre los mismos, parte de un estado en el que el
        objetivo ya se cumple, así que no lo rechaza como inalcanzable.
        """
        entregar_caja = EntregarCaja(
            self.dron, self.brazo, self.caja, self.persona, inicio_sim=1
        )
        mundo = Mundo(
            acciones=[self.coger_caja, entregar_caja],
            **self.objetos(),
            objetivos=[self.objetivo],
        )
        mundo.verificar()
        self.assertNotIn(COMIDA, self.persona.necesidades)

        mundo_siguiente = Mundo(
            acciones=[], **self.objetos(), objetivos=[self.objetivo]
        )

        self.assertEqual(
            mundo_siguiente.verificar().veredicto, InformeVerificacion.VALIDO
        )


class TestExcepcionesDeTipo(EscenarioDeConstruccion):
    """Un valor de tipo incorrecto lanza ``TypeError``."""

    def test_cada_argumento_tiene_que_ser_una_lista_o_una_tupla(self) -> None:
        """Comprueba que ningún argumento acepta algo que no sea una lista o una tupla.

        Tampoco un objeto suelto, sin lista. ``transportadores`` y ``objetivos``
        son opcionales y sí aceptan ``None``, que significa que no se dan: por eso su
        mensaje lo incluye entre los valores válidos, y el de los demás no.
        """
        for nombre in TIPO_DE_CADA_ARGUMENTO:
            opcional = nombre in ("transportadores", "objetivos")
            validos = (
                "una lista, una tupla o None" if opcional else "una lista o una tupla"
            )
            for incorrecto in (None, 5, "texto", {"clave": 1}, {1, 2}, self.caja):
                if opcional and incorrecto is None:
                    continue
                with self.subTest(nombre=nombre, incorrecto=incorrecto):
                    self.comprobar_error_de_tipo(
                        f"'{nombre}' debe ser {validos}, se recibió {incorrecto!r}",
                        **{nombre: incorrecto},
                    )

    def test_cada_lista_solo_contiene_objetos_de_su_tipo(self) -> None:
        """Comprueba que ninguna lista acepta un elemento de otro tipo.

        A cada lista, que por lo demás es correcta, se le añade un objeto que no le
        corresponde: un transportador, o una caja en la lista de transportadores.
        """
        completo: dict[str, list[Any]] = {
            "acciones": [self.coger_caja],
            **self.objetos(),
            "transportadores": [self.transportador],
            "objetivos": [self.objetivo],
        }
        for nombre, tipo in TIPO_DE_CADA_ARGUMENTO.items():
            intruso = self.caja if nombre == "transportadores" else self.transportador
            with self.subTest(nombre=nombre):
                self.comprobar_error_de_tipo(
                    f"'{nombre}' solo puede contener objetos {tipo}, "
                    f"se recibió {intruso!r}",
                    **{**completo, nombre: [*completo[nombre], intruso]},
                )


class TestObjetosNoDeclarados(EscenarioDeConstruccion):
    """El plan, el problema y los objetivos solo usan lo que se ha declarado."""

    def test_accion_con_un_objeto_no_declarado(self) -> None:
        """Comprueba que una acción solo puede usar los objetos que se dieron.

        Hay un caso por cada tipo de objeto que usan las acciones. El brazo no
        cuenta: no hay lista de brazos, y cada acción ya exige que sea de su dron.
        """
        otra_localizacion = Localizacion("otra-localizacion")
        otro_brazo = Brazo("otro-brazo")
        otro_dron = Dron("dron2", DEPOSITO, [otro_brazo])
        otra_caja = Caja("caja2", DEPOSITO, COMIDA)
        otra_persona = Persona("persona2", DEPOSITO, COMIDA)

        no_declarado = {
            "dron": (
                CogerCaja(otro_dron, otro_brazo, self.caja, inicio_sim=0),
                "el dron dron2 no aparece en la lista de drones dada",
            ),
            "caja": (
                CogerCaja(self.dron, self.brazo, otra_caja, inicio_sim=0),
                "la caja caja2 no aparece en la lista de cajas dada",
            ),
            "persona": (
                EntregarCaja(
                    self.dron, self.brazo, self.caja, otra_persona, inicio_sim=1
                ),
                "la persona persona2 no aparece en la lista de personas dada",
            ),
            "localizacion": (
                Mover(self.dron, DEPOSITO, otra_localizacion, inicio_sim=1),
                (
                    "la localización otra-localizacion no aparece en la lista de "
                    "localizaciones dada"
                ),
            ),
            "transportador": (
                CogerTransportador(
                    self.dron, self.brazo, self.transportador, inicio_sim=0
                ),
                (
                    "el transportador transportador1 no aparece en la lista de "
                    "transportadores dada"
                ),
            ),
        }

        for tipo, (accion, mensaje) in no_declarado.items():
            with self.subTest(no_declarado=tipo):
                # Con una lista de transportadores vacía, para que el transportador
                # falte en la lista. Que no haya lista es otro error, con su prueba.
                self.comprobar_rechazo(mensaje, acciones=[accion], transportadores=[])

    def test_accion_de_transportador_sin_lista_de_transportadores(self) -> None:
        """Comprueba que una acción de transportador exige una lista de transportadores.

        La lista es opcional: un problema sin ella es válido mientras ninguna acción
        use un transportador. El error no es el de un objeto que falta en su lista.
        """
        coger = CogerTransportador(
            self.dron, self.brazo, self.transportador, inicio_sim=0
        )

        self.comprobar_rechazo(
            "la acción CogerTransportador no se puede realizar si no se dan "
            "transportadores",
            acciones=[coger],
        )

    def test_caja_o_persona_con_un_contenido_no_declarado(self) -> None:
        """Comprueba que las cajas y las personas solo usan contenidos que se dieron.

        Un contenido mal escrito daría un veredicto falso sobre el plan, así que se
        rechaza al construir el mundo.
        """
        no_declarado: dict[str, tuple[dict[str, list[Any]], str]] = {
            "caja": (
                {"cajas": [self.caja, Caja("caja2", DEPOSITO, AGUA)]},
                (
                    "la caja caja2 tiene el contenido 'agua', que no aparece en la "
                    "lista de contenidos dada"
                ),
            ),
            "necesidad": (
                {"personas": [self.persona, Persona("persona2", DEPOSITO, AGUA)]},
                (
                    "la persona persona2 necesita el contenido 'agua', que no aparece "
                    "en la lista de contenidos dada"
                ),
            ),
        }

        for tipo, (cambio, mensaje) in no_declarado.items():
            with self.subTest(no_declarado=tipo):
                self.comprobar_rechazo(mensaje, **cambio)

    def test_objeto_en_una_localizacion_no_declarada(self) -> None:
        """Comprueba que los objetos del problema solo están en localizaciones dadas.

        Una localización que no se ha declarado no forma parte del problema, así que
        ningún objeto puede empezar en ella.
        """
        almacen = Localizacion("almacen")
        no_declarada: dict[str, tuple[dict[str, list[Any]], str]] = {
            "dron": (
                {"drones": [self.dron, Dron("dron2", almacen, [Brazo("otro-brazo")])]},
                (
                    "el dron dron2 está en la localización almacen, que no aparece "
                    "en la lista de localizaciones dada"
                ),
            ),
            "caja": (
                {"cajas": [self.caja, Caja("caja2", almacen, COMIDA)]},
                (
                    "la caja caja2 está en la localización almacen, que no aparece "
                    "en la lista de localizaciones dada"
                ),
            ),
            "persona": (
                {"personas": [self.persona, Persona("persona2", almacen, COMIDA)]},
                (
                    "la persona persona2 está en la localización almacen, que no "
                    "aparece en la lista de localizaciones dada"
                ),
            ),
            "transportador": (
                {"transportadores": [Transportador("transportador2", almacen, 4)]},
                (
                    "el transportador transportador2 está en la localización "
                    "almacen, que no aparece en la lista de localizaciones dada"
                ),
            ),
        }

        for tipo, (cambio, mensaje) in no_declarada.items():
            with self.subTest(no_declarada=tipo):
                self.comprobar_rechazo(mensaje, **cambio)

    def test_objetivo_con_un_objeto_no_declarado(self) -> None:
        """Comprueba que un objetivo solo se puede referir a objetos que se dieron."""
        otra_localizacion = Localizacion("otra-localizacion")
        otro_dron = Dron("dron2", DEPOSITO, [Brazo("otro-brazo")])
        otra_persona = Persona("persona2", DEPOSITO, COMIDA)

        # Cada mensaje nombra el objeto con su artículo, contraído con "a" si hace
        # falta ("al dron dron2").
        no_declarado = {
            "persona": (
                PersonaTieneContenido(otra_persona, COMIDA),
                (
                    'el objetivo "la persona persona2 posee una caja con el contenido '
                    "'comida'\" se refiere a la persona persona2, que no aparece en la "
                    "lista de personas dada"
                ),
            ),
            "dron": (
                DronEnLocalizacion(otro_dron, DEPOSITO),
                (
                    "el objetivo 'el dron dron2 está en la localización deposito' se "
                    "refiere al dron dron2, que no aparece en la lista de drones dada"
                ),
            ),
            "localizacion": (
                DronEnLocalizacion(self.dron, otra_localizacion),
                (
                    "el objetivo 'el dron dron1 está en la localización "
                    "otra-localizacion' se refiere a la localización "
                    "otra-localizacion, que no aparece en la lista de "
                    "localizaciones dada"
                ),
            ),
            "contenido": (
                PersonaTieneContenido(self.persona, AGUA),
                (
                    'el objetivo "la persona persona1 posee una caja con el contenido '
                    "'agua'\" se refiere al contenido 'agua', que no aparece en la "
                    "lista de contenidos dada"
                ),
            ),
            # El problema de _objetos() no tiene lista de transportadores.
            "transportador": (
                TransportadorEnLocalizacion(self.transportador, DEPOSITO),
                (
                    "el objetivo 'el transportador transportador1 está en la "
                    "localización deposito' se refiere a un transportador, pero no se "
                    "dan transportadores"
                ),
            ),
        }

        for tipo, (objetivo, mensaje) in no_declarado.items():
            with self.subTest(no_declarado=tipo):
                self.comprobar_rechazo(mensaje, objetivos=[objetivo])


class TestObjetosYAccionesRepetidos(EscenarioDeConstruccion):
    """Un nombre, un brazo o una acción no pueden repetirse ni venir ya usados."""

    def test_nombre_repetido(self) -> None:
        """Comprueba que dos objetos del problema no pueden llamarse igual.

        En PDDL todos los objetos comparten un único espacio de nombres, así que el
        nombre tiene que ser único aunque los objetos sean de tipos distintos. Un
        mismo objeto repetido en una lista también se rechaza.
        """
        repetido: dict[str, tuple[dict[str, list[Any]], str]] = {
            "misma localizacion": (
                {"localizaciones": [DEPOSITO, DEPOSITO]},
                (
                    "la localización deposito aparece más de una vez en la lista "
                    "de localizaciones dada"
                ),
            ),
            "localizacion": (
                {"localizaciones": [DEPOSITO, Localizacion("deposito")]},
                "hay más de una localización con el nombre deposito",
            ),
            "mismo dron": (
                {"drones": [self.dron, self.dron]},
                "el dron dron1 aparece más de una vez en la lista de drones dada",
            ),
            "dron": (
                {
                    "drones": [
                        self.dron,
                        Dron("dron1", DEPOSITO, [Brazo("otro-brazo")]),
                    ]
                },
                "hay más de un dron con el nombre dron1",
            ),
            "brazo": (
                {"drones": [self.dron, Dron("dron2", DEPOSITO, [Brazo("brazo")])]},
                "hay más de un brazo con el nombre brazo",
            ),
            "caja": (
                {"cajas": [self.caja, Caja("caja1", DEPOSITO, COMIDA)]},
                "hay más de una caja con el nombre caja1",
            ),
            "persona": (
                {
                    "personas": [
                        self.persona,
                        Persona("persona1", DEPOSITO, COMIDA),
                    ]
                },
                "hay más de una persona con el nombre persona1",
            ),
            "contenido": (
                {"contenidos": [COMIDA, Contenido("comida")]},
                "hay más de un contenido con el nombre comida",
            ),
            "transportador": (
                {
                    "transportadores": [
                        self.transportador,
                        Transportador("transportador1", DEPOSITO, 4),
                    ]
                },
                "hay más de un transportador con el nombre transportador1",
            ),
            "dron y caja": (
                {"cajas": [self.caja, Caja("dron1", DEPOSITO, COMIDA)]},
                "el dron dron1 y la caja dron1 tienen el mismo nombre",
            ),
            # Los brazos no tienen lista propia, pero comparten los nombres con todo.
            "brazo y caja": (
                {"cajas": [self.caja, Caja("brazo", DEPOSITO, COMIDA)]},
                "el brazo brazo y la caja brazo tienen el mismo nombre",
            ),
            "localizacion y contenido": (
                {"contenidos": [COMIDA, MEDICINA, Contenido("deposito")]},
                (
                    "la localización deposito y el contenido 'deposito' tienen el "
                    "mismo nombre"
                ),
            ),
        }

        for caso, (cambio, mensaje) in repetido.items():
            with self.subTest(repetido=caso):
                self.comprobar_rechazo(mensaje, **cambio)

    def test_brazo_de_dos_drones(self) -> None:
        """Comprueba que un brazo no puede pertenecer a dos drones.

        Los dos drones compartirían lo que sujeta el brazo, y un plan imposible
        podría ejecutarse sin ningún error.
        """
        otro_dron = Dron("dron2", DEPOSITO, [self.brazo])

        self.comprobar_rechazo(
            "el brazo brazo no puede pertenecer a más de un dron, pertenece al "
            "dron dron1 y al dron dron2",
            drones=[self.dron, otro_dron],
        )

    def test_accion_repetida_en_el_plan(self) -> None:
        """Comprueba que una misma acción no puede aparecer dos veces en el plan.

        Se rechaza el mismo objeto dos veces. Dos acciones distintas con los mismos
        argumentos no se rechazan aquí: se juzgan al ejecutar el plan (ver
        ``TestProblemasAceptados``).
        """
        self.comprobar_rechazo(
            f"la acción {self.coger_caja.desc!r} aparece más de una vez en la "
            "lista de acciones dada",
            acciones=[self.coger_caja, self.coger_caja],
        )

    def test_accion_ya_empezada_en_otro_mundo(self) -> None:
        """Comprueba que se rechaza una acción que otro mundo ya empezó o terminó.

        En el mundo nuevo no estaría ni en curso ni pendiente, así que nunca
        terminaría y el plan no llegaría a acabar.
        """
        primer_mundo = Mundo(acciones=[self.coger_caja], **self.objetos())

        for instante, caso in ((0, "empezada"), (1, "terminada")):
            with self.subTest(caso=caso):
                primer_mundo.avanzar_hasta(instante)
                self.comprobar_rechazo(
                    f"la acción {self.coger_caja.desc!r} ya empezó en otro mundo: "
                    "cada mundo necesita acciones nuevas"
                )


class TestObjetivosInalcanzables(EscenarioDeConstruccion):
    """Un objetivo que ningún plan puede lograr se rechaza."""

    def test_objetivo_con_un_contenido_que_la_persona_no_necesita(self) -> None:
        """Comprueba que se rechaza un objetivo que ningún plan puede lograr.

        ``EntregarCaja`` solo entrega cajas con algo que la persona necesita, así
        que una persona que necesita comida nunca podrá poseer una caja de
        medicina.
        """
        objetivo = PersonaTieneContenido(self.persona, MEDICINA)

        self.comprobar_rechazo(
            'el objetivo "la persona persona1 posee una caja con el contenido '
            "'medicina'\" no se puede lograr: la persona persona1 necesita 'comida', "
            "y solo se le pueden entregar cajas con algo que necesita",
            objetivos=[objetivo],
        )

    def test_objetivo_para_una_persona_sin_necesidades(self) -> None:
        """Comprueba que el mensaje dice que la persona no necesita nada."""
        persona_sin_necesidades = Persona("persona2", DEPOSITO)
        objetivo = PersonaTieneContenido(persona_sin_necesidades, COMIDA)

        self.comprobar_rechazo(
            'el objetivo "la persona persona2 posee una caja con el contenido '
            "'comida'\" no se puede lograr: la persona persona2 no necesita nada, y "
            "solo se le pueden entregar cajas con algo que necesita",
            personas=[persona_sin_necesidades],
            objetivos=[objetivo],
        )

    def test_objetivo_para_una_persona_con_varias_necesidades(self) -> None:
        """Comprueba que el mensaje enumera todas las necesidades de la persona.

        Las separa con comas y une las dos últimas con ``"y"``.
        """
        ropa = Contenido("ropa")
        persona_con_tres = Persona("persona2", DEPOSITO, [COMIDA, MEDICINA, AGUA])
        objetivo = PersonaTieneContenido(persona_con_tres, ropa)

        self.comprobar_rechazo(
            'el objetivo "la persona persona2 posee una caja con el contenido '
            "'ropa'\" no se puede lograr: la persona persona2 necesita 'comida', "
            "'medicina' y 'agua', y solo se le pueden entregar cajas con algo que "
            "necesita",
            personas=[persona_con_tres],
            contenidos=[COMIDA, MEDICINA, AGUA, ropa],
            objetivos=[objetivo],
        )
