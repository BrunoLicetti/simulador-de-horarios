"""Pruebas de los modelos de datos (datos inventados)."""
import pytest

from src.modelos import Bloque, Curso, Preferencias, Seccion, primer_apellido


def test_primer_apellido():
    assert primer_apellido("PEREZ LOPEZ JUAN") == "Perez"
    assert primer_apellido("  ROJAS  ") == "Rojas"
    assert primer_apellido("") == ""


def test_bloque_horas_y_texto():
    b = Bloque(1, 11, 13)  # MAR 11-13
    assert b.horas() == {(1, 11), (1, 12)}
    assert b.duracion() == 2
    assert str(b) == "MAR 11-13"


def test_cruces():
    a = Bloque(0, 7, 10)
    assert a.se_cruza_con(Bloque(0, 9, 11))       # se solapan 9-10
    assert not a.se_cruza_con(Bloque(0, 10, 12))  # uno empieza cuando el otro acaba
    assert not a.se_cruza_con(Bloque(1, 7, 10))   # otro día


@pytest.mark.parametrize("dia,inicio,fin", [(6, 7, 9), (0, 6, 8), (0, 21, 23), (0, 10, 10)])
def test_bloque_invalido(dia, inicio, fin):
    with pytest.raises(ValueError):
        Bloque(dia, inicio, fin)


def test_ultima_franja_es_21_22():
    assert Bloque(5, 21, 22).horas() == {(5, 21)}


def test_curso_con_secciones():
    s1 = Seccion("101", "Perez", [Bloque(0, 7, 10), Bloque(0, 11, 14)])  # dos bloques el mismo día
    s2 = Seccion("102", "Rojas", [Bloque(2, 15, 18)])
    curso = Curso("560070", "CURSO DE PRUEBA", 4.0, 3, [s1, s2])
    assert curso.seccion("101").dias() == {0}
    assert len(s1.horas()) == 6
    assert curso.seccion("999") is None


def test_preferencias():
    p = Preferencias()
    assert p.orden == "regular" and p.turnos == set()
    with pytest.raises(ValueError):
        Preferencias(virtualidad="menos")            # falta el día virtual
    with pytest.raises(ValueError):
        Preferencias(virtualidad="menos", dia_virtual=5)  # sábado no vale
    with pytest.raises(ValueError):
        Preferencias(turnos={"madrugada"})


def test_filas_con_grupo():
    # Misma sección con dos grupos y horarios distintos: son dos filas elegibles
    g1 = Seccion("501", "Perez", [Bloque(0, 10, 13)], grupo="1")
    g2 = Seccion("501", "Perez", [Bloque(0, 15, 18)], grupo="2")
    sin_grupo = Seccion("502", "Rojas", [Bloque(1, 7, 10)])
    curso = Curso("550000", "CURSO CON GRUPOS", 4.0, 5, [g1, g2, sin_grupo])
    assert g1.clave != g2.clave
    assert g2.etiqueta == "501-2" and sin_grupo.etiqueta == "502"
    assert curso.seccion("501", "2") is g2
    assert curso.seccion("502") is sin_grupo
    assert curso.seccion("501") is None  # la 501 siempre lleva grupo
