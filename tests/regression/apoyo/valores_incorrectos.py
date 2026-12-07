"""Valores de tipo incorrecto, para comprobar que un argumento los rechaza."""

from simulador_pddl.objetos import Contenido

# Valores que no son una cadena, para los argumentos que tienen que serlo.
NO_CADENAS = (
    5,
    -2.0,
    True,
    ["nombre_en_lista"],
    ("nombre_en_tupla",),
    {"nombre": "nombre_en_diccionario"},
    {"nombre_en_conjunto"},
    None,
    b"nombre_en_bytes",
)

# Valores que no son una localización.
NO_LOCALIZACIONES = ("deposito", 5, None, ["deposito"])

# Valores que no son un contenido. Una cadena tampoco lo es.
NO_CONTENIDOS = ("comida", 5, None, [Contenido("comida")])

# Valores que no son un número, para los argumentos que son un tiempo. Un bool es
# un int para Python, pero no un tiempo.
NO_NUMEROS = ("1", None, True, [1])
