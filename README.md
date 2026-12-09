# TFG: Software para la verificación y visualización de resultados de Planificación Automática en dominios de logística de drones utilizando PDDL y Python

## Autor

Iubal Nicolás Camjalli Spiegel

## Requisitos

- Python 3.12.x
- pygame 2.6 o superior

## Instalación

La biblioteca se puede instalar de dos formas distintas:

### Opción 1: Instalación directa desde GitHub

```bash
pip install git+https://github.com/NicoCam27/tfg-pddl-verificacion-visualizacion.git
```

### Opción 2: Instalación desde una copia local del repositorio

Clona el repositorio:

```bash
git clone https://github.com/NicoCam27/tfg-pddl-verificacion-visualizacion.git
cd tfg-pddl-verificacion-visualizacion
```

Instala la biblioteca:

```bash
pip install .
```

## Uso

Una vez instalada, la biblioteca se importa con:

```python
from simulador_pddl import *
```

Un problema se describe con tres cosas: los **objetos** del dominio, un **plan** (una lista de acciones, cada una con su instante de inicio y su duración, que en un plan clásico son su número de paso y 1) y los **objetivos** que el plan debe cumplir. `Mundo` comprueba el plan, lo simula y devuelve un veredicto.

Ejemplo básico:

<!-- ejemplo: tests/ejemplo_basico.py -->
```python
"""Ejemplo básico: un dron con dos brazos entrega dos cajas.

El dron coge las dos cajas en el depósito, lleva cada una a su persona y vuelve
al depósito. Simula el plan en la terminal, que muestra el informe con su
veredicto, ``"VÁLIDO"``.
"""

from simulador_pddl import *

# Objetos del dominio
deposito = Localizacion("deposito")
localizacion1 = Localizacion("localizacion1")
localizacion2 = Localizacion("localizacion2")

izq = Brazo("izq")
der = Brazo("der")

dron1 = Dron("dron1", deposito, [izq, der])

comida = Contenido("comida")
medicina = Contenido("medicina")

caja1 = Caja("caja1", deposito, comida)
caja2 = Caja("caja2", deposito, medicina)

persona1 = Persona("persona1", localizacion1, comida)
persona2 = Persona("persona2", localizacion2, medicina)

# Plan: cada acción indica cuándo empieza (inicio_sim) y cuánto dura (duracion_sim)
acciones = [
    CogerCaja(dron1, izq, caja1, inicio_sim=0, duracion_sim=1),
    CogerCaja(dron1, der, caja2, inicio_sim=1, duracion_sim=1),
    Mover(dron1, deposito, localizacion1, inicio_sim=2, duracion_sim=1),
    EntregarCaja(dron1, izq, caja1, persona1, inicio_sim=3, duracion_sim=1),
    Mover(dron1, localizacion1, localizacion2, inicio_sim=4, duracion_sim=1),
    EntregarCaja(dron1, der, caja2, persona2, inicio_sim=5, duracion_sim=1),
    Mover(dron1, localizacion2, deposito, inicio_sim=6, duracion_sim=1),
]

# Objetos del problema: una lista por tipo
localizaciones = [deposito, localizacion1, localizacion2]
drones = [dron1]
cajas = [caja1, caja2]
personas = [persona1, persona2]
contenidos = [comida, medicina]

# Objetivos: lo que debe cumplirse cuando el plan termina
objetivos = [
    PersonaTieneContenido(persona1, comida),
    PersonaTieneContenido(persona2, medicina),
    DronEnLocalizacion(dron1, deposito),
]

nuevo_mundo = Mundo(
    acciones=acciones,
    localizaciones=localizaciones,
    drones=drones,
    cajas=cajas,
    personas=personas,
    contenidos=contenidos,
    objetivos=objetivos,
)

# Simula el plan en la terminal y devuelve el informe con el veredicto
informe = nuevo_mundo.simulacion_texto()
```

Al terminar, `simulacion_texto()` muestra el informe con el veredicto:

```text
Veredicto: VÁLIDO
Ejecución: 7/7 acciones terminadas sin errores
Objetivos: 3 de 3 cumplidos
  [OK] la persona persona1 posee una caja con el contenido 'comida'  (cumplido desde t=4.00s)
  [OK] la persona persona2 posee una caja con el contenido 'medicina'  (cumplido desde t=6.00s)
  [OK] el dron dron1 está en la localización deposito  (cumplido desde t=7.00s)
```

Este ejemplo y otros cuatro están en el directorio `tests/` (`ejemplo_basico.py`, `ejemplo_transportador.py`, `ejemplo_dos_drones_paralelos.py`, `ejemplo_varios_planificadores.py` y `ejemplo_veredictos.py`).

### Objetos

| Clase | Constructor | Significado |
|---|---|---|
| `Localizacion` | `Localizacion(nombre)` | Un lugar. Dos localizaciones con el mismo nombre son la misma. |
| `Brazo` | `Brazo(nombre)` | Un brazo de un dron. Sujeta como máximo una caja, o queda reservado por el transportador que lleva. |
| `Dron` | `Dron(nombre, localizacion, brazos)` | Un dron, con su localización y su lista de brazos. |
| `Caja` | `Caja(nombre, localizacion, contenido)` | Una caja, con su contenido. |
| `Contenido` | `Contenido(nombre)` | Lo que contiene una caja y lo que necesita una persona (por ejemplo `Contenido("comida")`). Dos contenidos con el mismo nombre son el mismo. |
| `Persona` | `Persona(nombre, localizacion, necesidades)` | Una persona, con lo que necesita: un contenido o una lista de contenidos distintos. Sin `necesidades`, no necesita nada. |
| `Transportador` | `Transportador(nombre, localizacion, capacidad)` | Un transportador en el que caben `capacidad` cajas. Un problema puede no tener ninguno. |

Cada objeto ofrece en propiedades de solo lectura los datos con los que se creó (por ejemplo `caja.contenido` o `transportador.capacidad`) y su estado actual, que cambia al ejecutar el plan: por ejemplo `dron.localizacion`, `brazo.caja`, `caja.estado`, `persona.necesidades` (lo que aún necesita), `persona.cajas_poseidas` o `transportador.cajas_dentro`. Mientras se mete o se saca una caja de un transportador, la caja ocupa un hueco sin estar dentro: está en `transportador.cajas_entrantes` o en `transportador.cajas_salientes`.

### Acciones

Cada acción tiene un instante de inicio y una duración, y sus efectos se aplican en dos fases, como en las *durative actions* de PDDL: al empezar (*at start*) y al terminar (*at end*). Después de sus objetos, cada acción recibe `inicio_sim` (instante de inicio) y `duracion_sim` (duración, 1 por defecto). Opcionalmente admite `desc`, una descripción que se muestra al simular y que, si no se indica, se genera automáticamente.

| Acción | Argumentos | Qué hace |
|---|---|---|
| `Mover` | `dron, origen, destino` | El dron va de una localización a otra, con lo que lleve en sus brazos. |
| `CogerCaja` | `dron, brazo, caja` | El dron coge una caja de su localización con un brazo. |
| `EntregarCaja` | `dron, brazo, caja, persona` | El dron entrega la caja a una persona que necesita su contenido. |
| `Soltar` | `dron, brazo, caja` | El dron deja la caja en su localización, sin entregarla. |
| `PonerCajaEnTransportador` | `dron, brazo, caja, transportador` | El dron mete en el transportador la caja que sujeta. |
| `SacarCajaDeTransportador` | `dron, brazo, caja, transportador` | El dron saca una caja del transportador. Su hueco queda libre al terminar. |
| `CogerTransportador` | `dron, brazo, transportador` | El dron coge el transportador con un brazo, para llevarlo. |
| `SoltarTransportador` | `dron, brazo, transportador` | El dron suelta el transportador que lleva. |
| `MoverTransportador` | `dron, brazo, transportador, origen, destino` | El dron coge el transportador, lo lleva a otra localización y lo suelta. |

Mientras un dron hace un `Mover` o un `MoverTransportador`, no puede hacer ninguna otra acción. Las demás acciones solo ocupan su brazo, así que un dron con dos brazos puede, por ejemplo, coger dos cajas al mismo tiempo, pero no moverse mientras alguno de sus brazos trabaja. Un plan que incumple estas reglas es `NO EJECUTABLE`.

**Planes clásicos.** Un planificador clásico (LAMA, Metric-FF...) devuelve una secuencia de pasos sin tiempos. Se escribe numerando sus pasos desde 0: la acción del paso `i` tiene `inicio_sim=i` y `duracion_sim=1`, el valor por defecto, así que basta con indicar el inicio (por ejemplo, `CogerCaja(dron, brazo, caja, 0)`). Como sus acciones no se solapan, aplicar los efectos en dos fases produce el mismo estado que aplicarlos a la vez, y el veredicto es el mismo que tendría el plan en PDDL clásico.

**Planes temporales.** Un planificador temporal (p. ej. OPTIC) da a cada acción su instante de inicio y su duración, que pueden tener decimales. Una acción puede empezar en el instante en que termina otra, aunque ese final sea una suma con decimales, que el ordenador no calcula de forma exacta (0.1 + 0.2 da 0.30000000000000004, no 0.3): la biblioteca admite una diferencia de hasta 10⁻⁹.

### Objetivos

| Objetivo | Se cumple cuando |
|---|---|
| `PersonaTieneContenido(persona, contenido)` | La persona posee al menos una caja con ese contenido. |
| `DronEnLocalizacion(dron, localizacion)` | El dron está en esa localización. |
| `TransportadorEnLocalizacion(transportador, localizacion)` | El transportador está en esa localización. |

### Problemas con transportadores

Si el problema tiene transportadores, se pasan en el argumento `transportadores`:

<!-- ejemplo: tests/ejemplo_transportador.py -->
```python
"""Ejemplo básico con un transportador: un dron entrega dos cajas.

El dron mete las dos cajas en un transportador en el depósito, lleva el
transportador hasta cada persona, saca su caja y se la entrega, y vuelve al
depósito. Muestra la simulación en una ventana de pygame e imprime su veredicto,
``"VÁLIDO"``, al cerrarla.
"""

from simulador_pddl import *

deposito = Localizacion("deposito")
localizacion1 = Localizacion("localizacion1")
localizacion2 = Localizacion("localizacion2")

localizaciones = [deposito, localizacion1, localizacion2]

izq = Brazo("izq")
der = Brazo("der")

dron1 = Dron("dron1", deposito, [izq, der])

comida = Contenido("comida")
medicina = Contenido("medicina")

caja1 = Caja("caja1", deposito, comida)
caja2 = Caja("caja2", deposito, medicina)

transportador1 = Transportador("transportador1", deposito, 2)

persona1 = Persona("persona1", localizacion1, comida)
persona2 = Persona("persona2", localizacion2, medicina)

acciones = [
    CogerCaja(dron1, izq, caja1, 0, 1),
    PonerCajaEnTransportador(dron1, izq, caja1, transportador1, 1, 1),
    CogerCaja(dron1, der, caja2, 2, 1),
    PonerCajaEnTransportador(dron1, der, caja2, transportador1, 3, 1),
    MoverTransportador(dron1, izq, transportador1, deposito, localizacion1, 4, 1),
    SacarCajaDeTransportador(dron1, izq, caja1, transportador1, 5, 1),
    EntregarCaja(dron1, izq, caja1, persona1, 6, 1),
    MoverTransportador(dron1, izq, transportador1, localizacion1, localizacion2, 7, 1),
    SacarCajaDeTransportador(dron1, izq, caja2, transportador1, 8, 1),
    EntregarCaja(dron1, izq, caja2, persona2, 9, 1),
    Mover(dron1, localizacion2, deposito, 10, 1),
]

drones = [dron1]
cajas = [caja1, caja2]
personas = [persona1, persona2]
contenidos = [comida, medicina]
transportadores = [transportador1]

# El problema se resuelve cuando cada persona tiene lo que necesita y el dron ha
# vuelto al depósito. El transportador se queda donde se sacó la última caja.
objetivos = [
    PersonaTieneContenido(persona1, comida),
    PersonaTieneContenido(persona2, medicina),
    DronEnLocalizacion(dron1, deposito),
    TransportadorEnLocalizacion(transportador1, localizacion2),
]

nuevo_mundo = Mundo(
    acciones=acciones,
    localizaciones=localizaciones,
    drones=drones,
    cajas=cajas,
    personas=personas,
    contenidos=contenidos,
    transportadores=transportadores,
    objetivos=objetivos,
)

# Simula el plan en la ventana de pygame y devuelve el informe con el veredicto
informe = nuevo_mundo.simulacion_visual()

print(informe.resumen())  # Al cerrar la ventana, se imprime el resumen del informe
```

### Errores: al construir y al simular

Los errores se detectan en tres momentos:

- **Al crear cada objeto, acción u objetivo**, se lanza una excepción si sus argumentos son incorrectos: por ejemplo, un `inicio_sim` negativo, un transportador con capacidad 0 o una persona que necesita dos veces lo mismo.
- **Al construir el `Mundo`**, se lanza una excepción si el problema o el plan están mal escritos, cosas que se ven sin simular nada: una acción o un objetivo que usa un objeto que no está en su lista, un objeto en una localización que no se ha dado, una caja o una persona con un contenido que no está en `contenidos`, un brazo en dos drones, dos objetos con el mismo nombre, una misma acción dos veces en el plan, una acción que ya empezó en otro mundo o un objetivo que ningún plan puede lograr.
- **Al simular**, se juzga todo lo demás: si cada acción se puede aplicar en el estado de ese momento, si se respetan las reglas de solapamiento y si se logran los objetivos. Un fallo en este punto no lanza ninguna excepción: queda en el informe, con el veredicto `NO EJECUTABLE`.

Así, una excepción indica un error al escribir el problema o el plan, y un veredicto, un defecto del plan.

### Simulación y veredicto

`Mundo` ofrece tres formas de ejecutar el plan. Las tres devuelven un informe (`InformeVerificacion`):

- `verificar()`: ejecuta el plan entero sin mostrar nada. Es la forma de comprobar un plan desde otro programa o desde una batería de pruebas.
- `simulacion_texto()`: muestra en la terminal el inicio y el final de cada acción y, al terminar, el informe con el veredicto.
- `simulacion_visual()`: abre una ventana de pygame y devuelve el informe cuando se cierra. La ventana tiene botones para reproducir, pausar y reiniciar el plan, y un control de velocidad. Un botón en la esquina superior derecha abre un panel lateral con el tiempo simulado, el estado del plan y tres pestañas:
  - **Plan:** cada acción, con un color que indica si está sin empezar, en ejecución, terminada, interrumpida o fallida, y una barra de progreso mientras se ejecuta. Al pulsar una acción, la simulación salta a su inicio, en pausa.
  - **Objetivos:** cada objetivo, con un color que indica si está pendiente, cumplido, roto o no logrado.
  - **Objetos:** dónde está cada dron, transportador, caja y persona, y lo que lleva, tiene o necesita.

```python
informe = nuevo_mundo.simulacion_visual()
print(informe.resumen())
```

Para ver el estado del plan en un instante intermedio, `avanzar_hasta(instante)` ejecuta el plan, sin mostrar nada, hasta ese instante (o hasta que termine o falle una acción) y devuelve el informe de ese punto, `INCOMPLETO` si el plan no ha terminado. Los sucesos de ese instante se aplican todos, así que `mundo.avanzar_hasta(accion.inicio_sim)` deja el mundo con `accion` recién empezada. Después se puede seguir con otro `avanzar_hasta()` posterior, con `verificar()`, con `simulacion_texto()` o con `simulacion_visual()`. Para volver atrás, hay que llamar a `reiniciar()`.

El informe indica el veredicto en `informe.veredicto`:

| Veredicto | Significado |
|---|---|
| `VÁLIDO` | El plan se ejecuta entero sin errores y cumple todos los objetivos. |
| `NO RESUELVE` | El plan se ejecuta entero sin errores, pero al terminar no se cumple algún objetivo. |
| `EJECUTABLE` | El plan se ejecuta entero sin errores, pero no se han definido objetivos. |
| `INCOMPLETO` | La simulación se detuvo antes de terminar el plan (por ejemplo, al cerrar la ventana o con `avanzar_hasta()`). |
| `NO EJECUTABLE` | Una acción no se pudo aplicar: el plan no es ejecutable. |

Cada veredicto es también una constante de `InformeVerificacion` (`VALIDO`, `NO_RESUELVE`, `EJECUTABLE`, `INCOMPLETO` y `NO_EJECUTABLE`), para compararlo sin escribir el texto a mano: `informe.veredicto == InformeVerificacion.NO_RESUELVE`.

Además, el informe ofrece:

- `informe.es_valido`: `True` solo si el veredicto es `VÁLIDO`.
- `informe.instante`: el instante de la simulación al que corresponde el informe: el último suceso del plan si terminó, el del fallo si falló una acción, o aquel en que se detuvo la ejecución (p. ej. el instante pedido a `avanzar_hasta()`).
- `informe.error`: el mensaje de la acción que falló.
- `informe.accion_fallida`: la acción que falló, la misma instancia que está en el plan.
- `informe.fallo_en`: el instante en que falló.
- `informe.resumen()`: el texto completo del informe, con el estado de cada objetivo.

`error`, `accion_fallida` y `fallo_en` son `None` si no falló ninguna acción. Para usar el estado de los objetivos desde el código (por ejemplo, para comparar planes o en pruebas), el informe lo ofrece como objetos `EstadoObjetivo`, uno por objetivo, en `informe.estados_objetivos`, `informe.objetivos_cumplidos` e `informe.objetivos_no_cumplidos`, con las propiedades `objetivo`, `cumplido`, `logrado_en`, `roto_en` y `explicacion_fallo`.

Para ver un ejemplo de cada veredicto, con su informe, basta con ejecutar `tests/ejemplo_veredictos.py`.

### Varios planes para el mismo problema

`Mundo` ejecuta el plan sobre los objetos que recibe, no sobre copias: al terminar, los objetos quedan como los ha dejado el plan (la caja entregada, el dron en su destino), y se pueden consultar, también a través del mundo: cada lista que recibe se lee con una propiedad del mismo nombre (`mundo.drones`, `mundo.cajas`...), que devuelve una copia de la lista, aunque los objetos se crearan dentro de la llamada a `Mundo`. Por eso un `Mundo` parte del estado en que estén sus objetos al construirlo, y un segundo `Mundo` con los mismos objetos partiría del estado final del primero.

Lo mismo vale para las acciones: guardan si han empezado y terminado, y `Mundo` rechaza una acción que ya empezó en otro mundo, así que el plan también se crea de nuevo para cada `Mundo`.

Para comprobar los planes de varios planificadores sobre el mismo problema, el problema se escribe una sola vez en funciones que crean los objetos y los objetivos, y esas funciones se llaman una vez por plan:

```python
def crear_problema():         # Crea los objetos: nuevos en cada llamada
    ...

def crear_objetivos(p):       # Crea los objetivos sobre los objetos de p
    ...

def plan_planificador_a(p):   # Una función por plan, sobre los objetos de p
    ...

def plan_planificador_b(p):   # El plan de otro planificador
    ...

for crear_plan in (plan_planificador_a, plan_planificador_b):
    p = crear_problema()      # Objetos nuevos para cada plan
    mundo = Mundo(acciones=crear_plan(p), ..., objetivos=crear_objetivos(p))
    informe = mundo.simulacion_texto()
```

El ejemplo completo está en `tests/ejemplo_varios_planificadores.py`: dos planificadores que, para el mismo problema, devuelven dos planes válidos distintos, uno con menos acciones y otro que termina antes.

## Ejecución

Ejecuta cualquier programa de Python que utilice la biblioteca:

```bash
python mi_programa.py
```

Por ejemplo, desde la raíz del repositorio:

```bash
python tests/ejemplo_basico.py
```

## Pruebas

Las pruebas necesitan, además de la biblioteca, las herramientas de desarrollo del grupo `dev` de `pyproject.toml`: Hypothesis, que genera los planes al azar de las pruebas de propiedades, mypy y ruff. Se instalan desde una copia local del repositorio (la opción `--group` necesita pip 25.1 o posterior):

```bash
pip install -e . --group dev
```

El directorio `tests/bateria/` contiene la batería de pruebas, que conviene ejecutar después de cada cambio en la biblioteca:

```bash
python -m unittest discover -s tests/bateria -t tests -p "test_*.py"
```

Las pruebas están organizadas por capas, con un directorio por cada paquete de la biblioteca (`objetos/`, `acciones/`, `objetivos/`, `simulacion/`, `mundo/` y `visualizacion/`), más `sistema/`, con planes completos, y `documentacion/`, que comprueba los ejemplos de este README. Para ejecutar solo una capa:

```bash
python -m unittest discover -s tests/bateria/acciones -t tests -p "test_*.py"
```

Las pruebas de `visualizacion/` comprueban lo que la ventana dibuja, pero no miran la imagen. Para revisarla a la vista, `tests/capturas/generar_capturas.py` guarda una captura de la ventana en varias situaciones (un plan válido, una acción en curso, un plan que falla...). No es una prueba: no comprueba nada. Ejecuta la ventana sin pantalla, así que las capturas son siempre las mismas. Recibe el directorio en el que las guarda:

```bash
python tests/capturas/generar_capturas.py capturas
```

## Tecnologías utilizadas

- Python 3.12.10
- pygame 2.6.1
- Hypothesis 6.170.17
- PDDL (Planning Domain Definition Language)
- Git
- GitHub

## Estructura del proyecto

```text
tfg-pddl-verificacion-visualizacion/
├── src/
│   └── simulador_pddl/
│       ├── acciones/         Acciones del dominio (Mover, CogerCaja, EntregarCaja, ...)
│       ├── mundo/            Mundo, el punto de entrada de la biblioteca
│       ├── objetivos/        Objetivos del problema
│       ├── objetos/          Objetos del dominio (Localizacion, Dron, Caja, ...)
│       ├── simulacion/       Motor de simulación y veredicto
│       ├── visualizacion/    Ventana de pygame: dibujo de la simulación, panel de control y panel lateral
│       ├── __init__.py
│       └── tipos_basicos.py  Comprobaciones de los tipos básicos (int, float, str), comunes a todo el paquete
├── tests/
│   ├── bateria/              Batería de pruebas, por capas
│   ├── capturas/             Script que genera capturas de la ventana
│   └── ...                   Ejemplos de uso
├── README.md
├── pyproject.toml
└── LICENSE
```

## Licencia

Este proyecto ha sido desarrollado como parte de un Trabajo Fin de Grado (TFG) en Ingeniería Informática.

Se distribuye bajo la licencia MIT: el texto completo está en `LICENSE`.
