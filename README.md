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

La app tiene **5 pasos**. Arriba verás la barra de pasos: puedes ir y volver cuando quieras,
no se pierde nada. El botón **Reiniciar** borra todo (te pide confirmación).

1. **Cursos:** arrastra tus capturas a la zona punteada (puedes subir varias) o pulsa
   **Cargar ejemplo** para probar la app con cursos inventados.
   - Cada curso aparece en una tarjeta con sus secciones. Los **avisos amarillos** ⚠️ marcan lo que
     conviene revisar.
   - Para corregir, abre **Editar curso**: doble clic en la celda, escribe y **Enter**. Los días se
     escriben como `7-10`; si hay dos bloques el mismo día: `7-10, 11-14`.
   - Si la captura falla, usa **Añadir curso a mano**.
2. **Horas inamovibles** (opcional): **pinta** en la grilla las horas que ya tienes ocupadas
   (prácticas, trabajo, almuerzo…). Con el mouse, haz clic y arrastra; en el celular, **mantén el
   dedo** un momento y luego desliza. También puedes usar el atajo *Bloquear*: eliges días y horas.
   El interruptor de arriba apaga las horas sin borrarlas.
3. **Preferencias** (opcionales), en cuatro tarjetas: profesores preferidos (por curso),
   turno (puedes marcar varios), nivel de orden y virtualidad.
4. **Prioridades:** ordena las preferencias que configuraste: la de arriba pesa más. Arrastra las
   tarjetas o usa las flechas ↑ ↓. En el celular se arrastra desde el asa ⠿.
5. **Propuestas:** pulsa **Generar propuestas**. Verás hasta 4 opciones, **una por pestaña**, con su
   puntaje, sus créditos y qué preferencias cumplen ✅, cuáles a medias ⚠️ y cuáles sacrifican ❌.
   Elige qué mostrar en cada celda (hasta 2 datos) y descarga el **PDF** (una o todas).
   - Para el orden: **0 h** de huecos castigados = cumple, **1 a 3 h** = a medias, **más de 3 h** = sacrifica.

## 3. Preguntas frecuentes

**La app leyó mal un número o un nombre.**
Corrígelo en *Editar curso* (paso 1). Lo que dejes ahí es lo que se usa.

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

- `app.py` – arma la app: encabezado, barra de 5 pasos y el paso actual
- `src/modelos.py` – clases de datos: Bloque, Seccion (fila sección + grupo), Curso, Preferencias
- `src/ocr.py` – lee una captura y devuelve un Curso
- `src/motor.py` – combinaciones sin cruces, puntaje, propuestas variadas y diagnóstico
- `src/tabla.py` – conversión entre un Curso y la tabla editable
- `src/render.py` – grilla con colores, etiquetas y leyenda (la misma paleta que el PDF)
- `src/pdf.py` – exportación a PDF (fpdf2)
- `src/ejemplo.py` – cursos inventados para el botón *Cargar ejemplo*
- `src/ui/estado.py` – datos de la sesión (en claves propias, no en los widgets)
- `src/ui/navegacion.py` – barra de pasos, botones Atrás/Continuar y Reiniciar
- `src/ui/estilo.py` – CSS del tema y tarjetas de título
- `src/ui/grilla_horas.py` / `src/ui/lista_prioridades.py` – componentes propios (pintar horas, ordenar prioridades)
- `src/ui/cursos.py`, `inamovibles.py`, `preferencias.py`, `prioridades.py`, `resultados.py` – un archivo por paso
- `.streamlit/config.toml` – colores del tema claro
- `tests/` – pruebas con pytest
- `requirements.txt` / `packages.txt` – dependencias de Python y del sistema (Tesseract) para Streamlit Cloud

Guía de publicación: [DESPLIEGUE.md](DESPLIEGUE.md).
