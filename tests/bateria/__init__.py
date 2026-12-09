"""bateria: La batería de pruebas de ``simulador_pddl``.

Se ejecuta desde la raíz del repositorio después de cada cambio en la
biblioteca, para comprobar que todo sigue funcionando como se espera:

    python -m unittest discover -s tests/bateria -t tests -p "test_*.py"

Las pruebas están repartidas por capas, con un directorio por cada paquete de la
biblioteca y dos más:

    - ``objetos/``, ``acciones/`` y ``objetivos/``: la construcción de cada
      clase, los errores con argumentos incorrectos y sus textos; en las
      acciones, además, cada efecto en su fase ``at start`` o ``at end``;
    - ``simulacion/``: lo que se rechaza al construir el problema, el avance
      del tiempo, el orden de los sucesos, las acciones que se solapan, el
      reinicio y el informe con su veredicto;
    - ``mundo/``: lo que hace ``Mundo`` por sí mismo;
    - ``visualizacion/``: la ventana de pygame, sin pantalla;
    - ``sistema/``: planes completos por la API pública, entre ellos los de
      planificadores reales y los generados al azar;
    - ``documentacion/``: los ejemplos y los valores que se enseñan al usuario.

``apoyo/`` no tiene pruebas: reúne lo que comparten varias capas.
"""
