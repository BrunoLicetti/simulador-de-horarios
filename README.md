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

- `app.py` – interfaz de Streamlit
- `src/modelos.py` – clases de datos: Bloque, Seccion, Curso, Preferencias
- `src/ocr.py`, `src/motor.py`, `src/render.py`, `src/pdf.py` – próximas fases
- `tests/` – pruebas con pytest

Nada se guarda: los datos viven solo mientras la página está abierta.
