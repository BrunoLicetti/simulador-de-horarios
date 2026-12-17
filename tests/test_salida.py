"""Pruebas de la grilla (render) y del PDF, con datos inventados."""
import re

from src.modelos import Bloque, Curso, Preferencias, Seccion
from src.motor import generar_propuestas
from src.pdf import generar_pdf
from src.render import (COLOR_INAMOVIBLE, PALETA, TEXTO_INAMOVIBLE, campos_validos,
                        colores_por_curso, etiqueta, grilla_html, matriz)

CURSO_A = Curso("1001", "INTRODUCCIÓN A LA PROGRAMACIÓN AVANZADA", 3.0, 1,
                [Seccion("101", "Peña", [Bloque(0, 7, 9)])])
CURSO_B = Curso("1002", "FÍSICA I", 4.0, 2, [Seccion("201", "Rojas", [Bloque(5, 10, 12)], grupo="2")])
CURSOS = {c.codigo: c for c in (CURSO_A, CURSO_B)}
FILAS = {"1001": CURSO_A.secciones[0], "1002": CURSO_B.secciones[0]}


def test_etiqueta_por_defecto_y_maximo_dos():
    fila = CURSO_B.secciones[0]
    assert etiqueta(CURSO_B, fila) == "1002 - 201-2"
    assert etiqueta(CURSO_B, fila, ["Profesor"]) == "Rojas"
    # Se ignora el tercer campo
    assert campos_validos(["Código", "Profesor", "Sección"]) == ["Código", "Profesor"]
    assert campos_validos([]) == ["Código", "Sección"]


def test_nombre_largo_se_acorta():
    texto = etiqueta(CURSO_A, CURSO_A.secciones[0], ["Nombre del curso"])
    assert texto.endswith("…") and len(texto) <= 18


def test_matriz_colores_e_inamovibles():
    colores = colores_por_curso(["1001", "1002"])
    m = matriz(FILAS, CURSOS, {(2, 13)}, None, colores)  # MIE 13-14 ocupado
    assert m[0][0].texto == "1001 - 101" and m[1][0].color == PALETA[0]  # LUN 7-9
    assert m[3][5].texto == "1002 - 201-2" and m[3][5].color == PALETA[1]  # SAB 10-11
    assert m[6][2].texto == TEXTO_INAMOVIBLE and m[6][2].color == COLOR_INAMOVIBLE
    assert m[10][3].texto == "" and m[10][3].color is None
    html = grilla_html(m)
    assert "MIÉRCOLES" in html and "21-22" in html and COLOR_INAMOVIBLE in html


def test_pdf_una_pagina_por_propuesta():
    res = generar_propuestas([CURSO_A, CURSO_B], Preferencias(orden="flexible"))
    colores = colores_por_curso(list(CURSOS))
    propuestas = list(enumerate(res.propuestas, start=1)) * 3  # 3 páginas
    datos = generar_pdf(propuestas, CURSOS, {(2, 13)}, ["Nombre del curso", "Profesor"], colores)
    assert datos.startswith(b"%PDF")
    # Cada página es un objeto "/Type /Page" (sin contar "/Type /Pages")
    assert len(re.findall(rb"/Type\s*/Page(?!s)", datos)) == 3
