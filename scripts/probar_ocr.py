r"""Prueba el OCR sin Streamlit.

Uso:
    .venv\Scripts\python scripts\probar_ocr.py referencia\capturas\captura_calculo2.png
"""
import sys
import time
from pathlib import Path

# Permite importar "src" aunque se ejecute desde otra carpeta
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ocr import leer_captura  # noqa: E402


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    for ruta in sys.argv[1:]:
        inicio = time.time()
        try:
            curso, avisos = leer_captura(ruta)
        except ValueError as error:
            print(f"\n=== {ruta}\nERROR: {error}")
            continue
        print(f"\n=== {ruta}  ({time.time() - inicio:.1f} s)")
        print(f"Curso {curso.codigo} · {curso.creditos} créditos · Nivel {curso.nivel} · {curso.nombre}")
        for s in curso.secciones:
            print(f"  {s.etiqueta:>7} | {s.profesor:<14} | {', '.join(str(b) for b in s.bloques)}")
        if avisos:
            print("Avisos:")
            for a in avisos:
                print("  -", a)
        else:
            print("Sin avisos.")


if __name__ == "__main__":
    main()
