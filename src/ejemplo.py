"""Cursos de ejemplo con datos FICTICIOS, para probar la app sin capturas."""
from .modelos import Bloque, Curso, Seccion

LUN, MAR, MIE, JUE, VIE, SAB = range(6)


def cursos_ejemplo() -> list[Curso]:
    return [
        Curso("9001", "MATEMATICA DE EJEMPLO", 4.0, 1, [
            Seccion("101", "Paredes", [Bloque(LUN, 7, 9), Bloque(MIE, 7, 9)]),
            Seccion("102", "Quispe", [Bloque(MAR, 11, 13), Bloque(JUE, 11, 13)]),
            Seccion("103", "Salas", [Bloque(LUN, 18, 20), Bloque(VIE, 18, 20)]),
        ]),
        Curso("9002", "FISICA DE EJEMPLO", 3.0, 1, [
            Seccion("201", "Torres", [Bloque(MAR, 7, 10)]),
            Seccion("202", "Vega", [Bloque(MIE, 14, 17)]),
        ]),
        Curso("9003", "LABORATORIO DE EJEMPLO", 2.0, 2, [
            Seccion("301", "Campos", [Bloque(JUE, 8, 10)], grupo="1"),
            Seccion("301", "Campos", [Bloque(VIE, 8, 10)], grupo="2"),
            Seccion("302", "Ibarra", [Bloque(SAB, 9, 11)]),
        ]),
    ]
