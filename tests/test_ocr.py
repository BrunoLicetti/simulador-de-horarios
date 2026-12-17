"""Pruebas del OCR.

- Las pruebas de interpretación de texto no necesitan Tesseract ni imágenes.
- Las pruebas con capturas reales usan referencia/esperado_*.json (uno por captura), que
  NO se suben a GitHub (tienen nombres reales). Si faltan, o falta Tesseract, se saltan.
"""
import json
import unicodedata
from pathlib import Path

import pytest

from src.ocr import _corregir_nombre, _partir_sin_guion, interpretar_rangos

RAIZ = Path(__file__).resolve().parent.parent
ESPERADOS = sorted((RAIZ / "referencia").glob("esperado_*.json"))


# --- Interpretación de texto (siempre se ejecutan) --------------------------
def test_rango_simple():
    assert interpretar_rangos("15-18") == ([(15, 18)], False)


def test_varios_bloques_mismo_dia():
    assert interpretar_rangos("7-10\n11-14") == ([(7, 10), (11, 14)], False)


def test_confusiones_de_letras():
    # O -> 0 y l -> 1
    assert interpretar_rangos("1O-l3") == ([(10, 13)], False)


def test_rango_fuera_de_horario_es_dudoso():
    rangos, dudoso = interpretar_rangos("20-23")
    assert rangos == [] and dudoso


def test_guion_perdido_se_recupera_pero_avisa():
    assert interpretar_rangos("1517") == ([(15, 17)], True)
    assert _partir_sin_guion("710") == (7, 10)
    assert _partir_sin_guion("2") is None


def test_numero_romano():
    assert _corregir_nombre("CALCULO Il") == "CALCULO II"
    assert _corregir_nombre("FISICA 1") == "FISICA I"


# --- Captura real (se salta si no hay datos locales) -------------------------
def _sin_tildes(texto: str) -> str:
    return unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()


@pytest.mark.skipif(not ESPERADOS, reason="Faltan referencia/esperado_*.json (solo local)")
@pytest.mark.parametrize("ruta_esperado", ESPERADOS, ids=lambda r: r.stem)
def test_captura_real(ruta_esperado):
    import pytesseract

    try:
        pytesseract.get_tesseract_version()
    except Exception:
        pytest.skip("Tesseract no está instalado")

    from src.ocr import leer_captura

    esperado = json.loads(ruta_esperado.read_text(encoding="utf-8"))
    imagen = ruta_esperado.parent / esperado["imagen"]
    if not imagen.exists():
        pytest.skip(f"Falta la imagen {imagen}")

    curso, _avisos = leer_captura(imagen)

    assert curso.codigo == esperado["codigo"]
    assert curso.creditos == esperado["creditos"]
    assert curso.nivel == esperado["nivel"]
    # El OCR suele perder las tildes; se comparan sin ellas (se corrigen en la revisión)
    assert _sin_tildes(curso.nombre) == _sin_tildes(esperado["nombre"])

    # Cada fila se identifica por (sección, grupo)
    leidas = {s.clave: (s.profesor, sorted(str(b) for b in s.bloques)) for s in curso.secciones}
    for fila in esperado["secciones"]:
        clave = (fila["sec"], fila.get("gr", ""))
        assert clave in leidas, f"Falta la fila {clave}"
        profesor, bloques = leidas[clave]
        assert profesor == fila["profesor"]
        assert bloques == sorted(fila["bloques"]), f"Fila {clave}"
    assert len(leidas) == len(esperado["secciones"])
