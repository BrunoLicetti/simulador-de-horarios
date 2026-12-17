# 📅 Simulador de Horarios de Matrícula

Sube las capturas de los cursos que quieres llevar y la app te propone **horarios sin cruces**,
ordenados según lo que más te importa: tus profesores favoritos, pocos huecos, menos virtualidad
o tu turno preferido. Puedes descargar las propuestas en PDF.

**Nada se guarda:** todo se borra al cerrar la página.

---

## 1. Cómo tomar la captura (¡importante!)

La app "lee" la imagen, así que una buena captura evita errores.

- **Una captura por curso**, desde el Generador de Horarios de la universidad.
- **Sin ninguna sección marcada** (ninguna casilla ☑ activada).
- Que se vea **toda la tabla**:
  - arriba, la fila con **COD. · CRD. · Nv. · NOMBRE ASIGNATURA**;
  - abajo, **todas las filas** de secciones, con las columnas **SEC.**, **GR.**, **PROFESOR TITULAR**
    y los días **LUN a SAB** (si SAB sale un poco cortado, no pasa nada).
- Usa el zoom normal del navegador (100 %) y guarda la imagen en **PNG** si puedes.
- En Windows: tecla **Windows + Shift + S**, selecciona la tabla y pégala/guárdala.

## 2. Cómo usar la app

1. **Cursos:** pulsa *Añadir curso (captura)* y sube tus capturas (puedes subir varias).
   - Cada curso aparece con una **tabla de revisión**. Compárala con tu captura.
   - Los **avisos amarillos** ⚠️ marcan lo que conviene revisar.
   - Para corregir una celda: **doble clic**, escribe y **Enter**. Los días se escriben como `7-10`;
     si hay dos bloques el mismo día: `7-10, 11-14`.
   - Puedes añadir filas, borrarlas o crear un curso **a mano** si la captura falla.
2. **Horas inamovibles** (opcional): marca las horas que ya tienes ocupadas (prácticas, trabajo,
   deporte, almuerzo…). Ningún curso caerá ahí.
3. **Preferencias** (opcionales): profesores preferidos, nivel de orden, virtualidad y turno.
   Al final, **arrastra** las preferencias para ordenarlas: la de arriba pesa más.
4. **Propuestas:** pulsa **Generar propuestas**. Verás hasta 4 opciones distintas con su puntaje,
   qué preferencias cumplen ✅, cuáles a medias ⚠️ y cuáles sacrifican ❌.
   Elige qué mostrar en cada celda (hasta 2 datos) y descarga el **PDF**.

## 3. Preguntas frecuentes

**La app leyó mal un número o un nombre.**
Corrígelo en la tabla de revisión (pestaña 1). Lo que dejes ahí es lo que se usa.

**Dice que no hay ninguna combinación sin cruces.**
Te explica qué cursos chocan, qué día, a qué hora y con qué profesor. Puedes quitar un curso,
cambiar tus horas inamovibles o revisar si la captura se leyó bien. La decisión es tuya.

**¿Por qué dos propuestas tienen el mismo puntaje?**
Porque cumplen tus preferencias igual de bien; la app te las muestra para que elijas.

**¿Se guardan mis datos o mis capturas?**
No. Todo vive solo mientras tienes la página abierta.

**La app tarda en leer una captura.**
Es normal: cada captura tarda unos segundos (más si el servidor está ocupado).

---

## Para desarrolladores

App en **Python + Streamlit**. El OCR usa **OpenCV** (detecta la tabla) y **Tesseract** (lee cada celda).

### Ejecutar en local (Windows)

Requisitos: Python 3.12+ y [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) con el idioma español.

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\streamlit run app.py
```

### Pruebas

```powershell
.\.venv\Scripts\python -m pytest
```

Para probar el OCR sin abrir la app:

```powershell
.\.venv\Scripts\python scripts\probar_ocr.py ruta\a\captura.png
```

Las pruebas con capturas reales leen `referencia/esperado_*.json`; esa carpeta no se sube al
repositorio (tiene nombres reales), así que esas pruebas se saltan si no existe.

### Estructura

- `app.py` – arma las 4 pestañas de la app
- `src/modelos.py` – clases de datos: Bloque, Seccion (fila sección + grupo), Curso, Preferencias
- `src/ocr.py` – lee una captura y devuelve un Curso
- `src/motor.py` – combinaciones sin cruces, puntaje, propuestas variadas y diagnóstico
- `src/tabla.py` – conversión entre un Curso y la tabla editable
- `src/render.py` – grilla con colores, etiquetas y leyenda
- `src/pdf.py` – exportación a PDF (fpdf2)
- `src/ui/` – una pantalla por pestaña
- `tests/` – pruebas con pytest
- `requirements.txt` / `packages.txt` – dependencias de Python y del sistema (Tesseract) para Streamlit Cloud

Guía de publicación: [DESPLIEGUE.md](DESPLIEGUE.md).
