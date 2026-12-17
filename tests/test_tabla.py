"""Pruebas de la conversión tabla <-> curso (datos inventados)."""
import pandas as pd
import pytest

from src.modelos import Bloque, Curso, Seccion
from src.tabla import COLUMNAS, curso_a_tabla, tabla_a_secciones, texto_a_rangos


def test_texto_a_rangos():
    assert texto_a_rangos("7-10") == [(7, 10)]
    assert texto_a_rangos("7-10, 11-14") == [(7, 10), (11, 14)]
    assert texto_a_rangos("7 - 10\n11-14") == [(7, 10), (11, 14)]
    assert texto_a_rangos("") == [] and texto_a_rangos(None) == []


@pytest.mark.parametrize("malo", ["abc", "25-27", "10-8", "7-10 11-14", "7"])
def test_texto_a_rangos_invalido(malo):
    with pytest.raises(ValueError):
        texto_a_rangos(malo)


def test_ida_y_vuelta():
    curso = Curso("1001", "PRUEBA", 3.0, 1, [
        Seccion("501", "Perez", [Bloque(1, 7, 10), Bloque(1, 11, 14)], grupo="3"),
        Seccion("502", "Rojas", [Bloque(5, 7, 9)]),
    ])
    tabla = curso_a_tabla(curso)
    assert list(tabla.columns) == COLUMNAS
    assert tabla.loc[0, "MAR"] == "7-10, 11-14"
    secciones, errores = tabla_a_secciones(tabla)
    assert errores == []
    assert [s.clave for s in secciones] == [("501", "3"), ("502", "")]
    assert secciones[0].bloques == curso.secciones[0].bloques


def test_errores_y_filas_vacias():
    tabla = pd.DataFrame([
        {"SEC": "101", "GR": "", "Profesor": "PEREZ", "LUN": "7-10"},
        {"SEC": "", "GR": "", "Profesor": "", "LUN": ""},          # vacía: se ignora
        {"SEC": "102", "GR": "", "Profesor": "Rojas", "MAR": "25-27"},
        {"SEC": "101", "GR": "", "Profesor": "Otro", "MIE": "7-9"},  # repetida
        {"SEC": "", "GR": "", "Profesor": "Sin sec", "JUE": "7-9"},
    ], columns=COLUMNAS)
    secciones, errores = tabla_a_secciones(tabla)
    assert [s.codigo for s in secciones] == ["101"]
    assert secciones[0].profesor == "Perez"  # MAYÚSCULAS -> "Perez"
    assert len(errores) == 4  # 25-27, sin horario válido en 102, repetida, falta sección
