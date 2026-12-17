# Simulador de Horarios de Matrícula

App web (Python + Streamlit) que lee capturas del Generador de Horarios de la universidad
y propone horarios de matrícula sin cruces, según tus preferencias.

## Ejecutar en local (Windows)

```powershell
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\streamlit run app.py
```

## Pruebas

```powershell
.\.venv\Scripts\python -m pytest
```

## Estructura

- `app.py` – arma las 4 pestañas de la app
- `src/modelos.py` – clases de datos: Bloque, Seccion (fila sección + grupo), Curso, Preferencias
- `src/ocr.py` – lee una captura y devuelve un Curso (`scripts/probar_ocr.py` lo prueba sin Streamlit)
- `src/motor.py` – combinaciones sin cruces, puntaje, propuestas variadas y diagnóstico
- `src/tabla.py` – conversión entre un Curso y la tabla editable
- `src/ui/` – una pantalla por pestaña: cursos, inamovibles, preferencias, resultados
- `src/render.py`, `src/pdf.py` – próxima fase (grilla con colores y PDF)
- `tests/` – pruebas con pytest

Nada se guarda: los datos viven solo mientras la página está abierta.
