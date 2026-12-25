# Publicar la app en Streamlit Community Cloud (gratis)

Streamlit Community Cloud toma el código de GitHub y lo pone en internet con un enlace para compartir.
Cada vez que hagas `git push`, la app se actualiza sola.

## Antes de empezar

- El repositorio está en GitHub: `BrunoLicetti/simulador-de-horarios` (público).
- Archivos que Streamlit Cloud necesita (ya están en el repositorio):
  - `app.py` – la app.
  - `requirements.txt` – librerías de Python.
  - `packages.txt` – programas del sistema: Tesseract y su idioma español.
  - `.streamlit/config.toml` – el tema claro (colores y bordes). Se sube con el repositorio.
- No hace falta ninguna clave ni "Secret": la app no usa servicios de pago.

## Paso a paso

1. Entra a **https://share.streamlit.io** y pulsa **Continue with GitHub**.
   La primera vez, GitHub te pedirá autorizar a Streamlit: revisa los permisos y acepta si estás de acuerdo.
2. Pulsa **Create app** y elige **Deploy a public app from GitHub** (o "Yup, I have an app").
3. Completa:
   - **Repository:** `BrunoLicetti/simulador-de-horarios`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL** (opcional): un nombre corto, p. ej. `simulador-horarios`.
4. Abre **Advanced settings** y en **Python version** elige **3.13** (la misma que usas en tu PC).
   Si no aparece, elige 3.12. No hace falta configurar "Secrets".
5. Pulsa **Deploy**.

## Qué esperar

- La primera vez tarda **varios minutos**: instala Tesseract (`packages.txt`) y las librerías.
  Verás el registro de la instalación en la parte derecha.
- Cuando termine, se abre la app. Prueba subir una captura para confirmar que el OCR funciona.
- Si la app no se usa en varios días, Streamlit la "duerme". Quien entre verá un botón para
  despertarla y tardará un minuto en abrir. Es normal en el plan gratuito.
- En el servidor gratuito el OCR puede tardar algo más que en tu PC.

## Si algo falla

- En la app, abajo a la derecha, abre **Manage app** para ver los **registros** (logs).
- Errores típicos:
  - `TesseractNotFoundError` → revisa que `packages.txt` exista en la raíz y tenga
    `tesseract-ocr` y `tesseract-ocr-spa`. Luego en *Manage app* → **Reboot app**.
  - `ModuleNotFoundError` → falta una librería en `requirements.txt`; añádela, haz commit y push.
- Para reiniciar después de cambiar configuraciones: *Manage app* → **Reboot app**.

## Probar una rama antes de fusionarla

Para ver un rediseño (por ejemplo la rama `diseno-v3`) sin tocar la app principal, crea una
**segunda app** en share.streamlit.io con el mismo repositorio, pero en **Branch** elige `diseno-v3`
y ponle otra URL (p. ej. `simulador-horarios-v3`). Cuando fusiones la rama en `main`, puedes borrarla
desde *Manage app* → **Delete app**.

## Actualizar la app

```powershell
git add -A
git commit -m "Describe el cambio"
git push
```

Streamlit Cloud detecta el push y vuelve a desplegar en uno o dos minutos.

## Compartir

Copia el enlace de la app (p. ej. `https://simulador-horarios.streamlit.app`) y envíalo a tus compañeros.
Diles que lean primero la sección **"Cómo tomar la captura"** del README.
