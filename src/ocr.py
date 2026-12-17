"""Fase 2: lectura de capturas del Generador de Horarios.

Idea general:
1. OpenCV detecta las líneas oscuras de la tabla y así obtenemos filas y columnas.
2. Leemos la fila de títulos (COD., SEC., LUN...) para saber qué columna es cada una.
   Así el día se deduce por la columna, no por el texto.
3. Cada celda se recorta, se agranda y se limpia antes de pasarla a Tesseract.
4. El texto se interpreta (rangos "H-H", apellido, etc.) y lo dudoso va a una lista de avisos.

Función principal:  leer_captura(imagen) -> (Curso, avisos)
"""
from __future__ import annotations

import os
import re
import shutil
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import pytesseract
from PIL import Image

from .modelos import DIAS, HORA_MAX, HORA_MIN, Bloque, Curso, Seccion, primer_apellido

# --- Configuración de Tesseract ---------------------------------------------
# En Windows Tesseract no suele estar en el PATH; probamos la ruta de instalación típica.
# En Streamlit Cloud se instala con packages.txt y ya queda en el PATH.
_RUTAS_WINDOWS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]
if shutil.which("tesseract") is None:
    for _ruta in _RUTAS_WINDOWS:
        if os.path.exists(_ruta):
            pytesseract.pytesseract.tesseract_cmd = _ruta
            break

# Umbral para considerar "oscuro" un píxel de línea de la tabla (0 = negro, 255 = blanco)
UMBRAL_LINEA = 110


# =============================================================================
# 1. Detección de la cuadrícula
# =============================================================================
def _agrupar(indices: list[int], separacion: int = 3) -> list[int]:
    """Junta índices consecutivos (una línea de 2-3 px) y devuelve el centro de cada grupo."""
    grupos: list[list[int]] = []
    for i in indices:
        if grupos and i - grupos[-1][-1] <= separacion:
            grupos[-1].append(i)
        else:
            grupos.append([i])
    return [round(sum(g) / len(g)) for g in grupos]


def _lineas_horizontales(gris: np.ndarray) -> list[int]:
    """Posiciones y de los separadores de filas.

    Hay dos tipos de separador:
    - Líneas oscuras: filas de píxeles con más de la mitad de píxeles oscuros.
    - Cambios bruscos de color de fondo sin línea, p. ej. de la fila gris de títulos a la
      fila azul del curso (pasa en algunas capturas).
    """
    oscuro = gris < UMBRAL_LINEA
    fraccion = oscuro.sum(axis=1) / gris.shape[1]
    lineas = _agrupar([i for i, v in enumerate(fraccion) if v > 0.5])

    # Color "típico" de cada fila de píxeles (la mediana ignora el texto)
    fondo = np.median(gris, axis=1).astype(int)
    saltos = [y for y in range(2, len(fondo) - 2) if abs(fondo[y + 2] - fondo[y - 2]) > 30]
    for y in _agrupar(saltos):
        # Solo si no hay ya una línea cerca y si el color se mantiene estable a ambos lados
        lejos = all(abs(y - l) > 10 for l in lineas)
        arriba, abajo = fondo[max(0, y - 10) : y - 3], fondo[y + 3 : y + 10]
        estable = len(arriba) and len(abajo) and np.ptp(arriba) < 15 and np.ptp(abajo) < 15
        if lejos and estable:
            lineas.append(y)
    return sorted(lineas)


def _lineas_verticales(franja: np.ndarray) -> list[int]:
    """Posiciones x de las líneas verticales dentro de una franja horizontal."""
    oscuro = franja < UMBRAL_LINEA
    fraccion = oscuro.sum(axis=0) / franja.shape[0]
    return _agrupar([i for i, v in enumerate(fraccion) if v > 0.7])


def _franjas(gris: np.ndarray) -> list[tuple[int, int]]:
    """Divide la imagen en franjas (filas de tabla) entre líneas horizontales.

    Se descartan franjas muy delgadas (separadores). Si la última fila está cortada por el
    borde inferior de la captura, se incluye igual si es lo bastante alta.
    """
    alto = gris.shape[0]
    ys = _lineas_horizontales(gris)
    if not ys or ys[0] > 5:
        ys = [0] + ys
    if alto - ys[-1] > 15:
        ys = ys + [alto]
    return [(a, b) for a, b in zip(ys, ys[1:]) if b - a >= 12]


def _columnas(gris: np.ndarray, y0: int, y1: int) -> list[tuple[int, int]]:
    """Columnas (x0, x1) de una franja, usando sus líneas verticales."""
    xs = _lineas_verticales(gris[y0 + 2 : y1 - 1, :])
    ancho = gris.shape[1]
    if not xs or xs[0] > 5:
        xs = [0] + xs
    if ancho - xs[-1] > 15:
        xs = xs + [ancho]  # columna cortada por el borde derecho (p. ej. SAB)
    return [(a, b) for a, b in zip(xs, xs[1:]) if b - a >= 8]


# =============================================================================
# 2. Lectura de una celda
# =============================================================================
def _texto_claro(celda: np.ndarray) -> bool:
    """True si el texto es más claro que el fondo (p. ej. letras blancas sobre azul).

    Comparamos cuántos píxeles se alejan del fondo (la mediana) hacia lo claro y hacia lo oscuro.
    """
    fondo = np.median(celda)
    return int((celda > fondo + 30).sum()) > int((celda < fondo - 30).sum())


def _celda_vacia(celda: np.ndarray) -> bool:
    """True si la celda no tiene texto.

    Contamos los píxeles que se distinguen claramente del fondo. Con el texto gris claro
    de la captura, una celda con texto tiene decenas; una vacía, casi ninguno.
    """
    if celda.size == 0:
        return True
    fondo = np.median(celda)
    distintos = int((celda > fondo + 30).sum()) + int((celda < fondo - 30).sum())
    return distintos < 10


# Variantes de limpieza que se prueban en orden: (escala, engrosar el texto).
# - Texto tenue (gris claro): conviene agrandar mucho y engrosar el trazo fino.
# - Texto nítido (negro): engrosar lo deforma (un "1" se lee "4"), así que no se engrosa.
# Las variantes siguientes a la primera son el "plan B" si la lectura no es válida.
_VARIANTES_TENUE = [(4, True), (3, False), (2, False)]
_VARIANTES_NITIDO = [(3, False), (4, False), (2, False)]


def _texto_tenue(celda: np.ndarray) -> bool:
    """True si el texto tiene poco contraste con el fondo (p. ej. gris claro sobre gris)."""
    fondo = float(np.median(celda))
    if _texto_claro(celda):
        contraste = float(np.percentile(celda, 99)) - fondo
    else:
        contraste = fondo - float(np.percentile(celda, 1))
    return contraste < 110


def _preparar_celda(celda: np.ndarray, escala: int = 4, engrosar: bool = True) -> np.ndarray:
    """Limpia una celda para el OCR (probado con texto gris claro sobre gris)."""
    # Si el texto es más claro que el fondo, invertimos para tener texto oscuro sobre claro
    if _texto_claro(celda):
        celda = 255 - celda
    # Agrandar: Tesseract lee mucho mejor la letra pequeña
    img = cv2.resize(celda, None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
    # Estirar el contraste: el gris más claro pasa a blanco y el más oscuro a negro
    img = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX)
    # Umbral automático de Otsu: separa texto y fondo en blanco/negro
    _, img = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # "Engordar" el texto (erosionar el blanco): el gris claro queda con trazo muy fino
    if engrosar:
        img = cv2.erode(img, np.ones((2, 2), np.uint8))
    # Margen blanco alrededor (Tesseract lee mejor con aire)
    return cv2.copyMakeBorder(img, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)


def _ocr(img: np.ndarray, permitidos: str | None = None, varias_lineas: bool = False) -> str:
    """Pasa una celda ya preparada por Tesseract y devuelve el texto."""
    psm = 6 if varias_lineas else 7  # 6 = bloque de texto, 7 = una sola línea
    config = f"--psm {psm}"
    if permitidos:
        config += f" -c tessedit_char_whitelist={permitidos}"
    texto = pytesseract.image_to_string(Image.fromarray(img), lang="spa", config=config)
    return texto.strip()


def _leer_celda(gris, x0, x1, y0, y1, permitidos=None, varias_lineas=False, valida=None) -> str:
    """Recorta la celda (sin los bordes de la tabla) y la lee. Devuelve "" si está vacía.

    valida: función opcional texto -> bool. Si la lectura no es válida, se reintenta con
    otra variante de limpieza. Si ninguna sirve, se devuelve la primera lectura no vacía.
    """
    # Margen para no incluir las líneas ni el relieve de los bordes (unos 6 px)
    m = max(3, min(6, (y1 - y0) // 6))
    celda = gris[y0 + m : y1 - m + 1, x0 + m : x1 - m + 1]
    if _celda_vacia(celda):
        return ""
    valida = valida or bool  # por defecto basta con que no esté vacío
    primera = ""
    variantes = _VARIANTES_TENUE if _texto_tenue(celda) else _VARIANTES_NITIDO
    for escala, engrosar in variantes:
        texto = _ocr(_preparar_celda(celda, escala, engrosar), permitidos, varias_lineas)
        if valida(texto):
            return texto
        primera = primera or texto
    return primera


def _leer_digito_votando(gris, x0, x1, y0, y1) -> str:
    """Lee una celda con un número corto (nivel, grupo) por "votación".

    Tesseract se equivoca mucho con un dígito suelto (un "5" puede salir 5, S o 9 según
    el tamaño). Por eso lo leemos con varias escalas y configuraciones y nos quedamos
    con la respuesta más repetida. Devuelve "" si la celda está vacía.
    """
    m = max(3, min(6, (y1 - y0) // 6))
    celda = gris[y0 + m : y1 - m + 1, x0 + m : x1 - m + 1]
    if _celda_vacia(celda):
        return ""
    engrosar = _texto_tenue(celda)
    votos = Counter()
    for escala in (2, 3, 4):
        img = _preparar_celda(celda, escala, engrosar)
        for idioma, psm in (("spa", 7), ("eng", 8)):
            texto = pytesseract.image_to_string(Image.fromarray(img), lang=idioma,
                                                config=f"--psm {psm}").strip()
            digitos = _solo_digitos(texto)
            if digitos:
                votos[digitos] += 1
    return votos.most_common(1)[0][0] if votos else ""


# =============================================================================
# 3. Interpretación del texto
# =============================================================================
def _normalizar(texto: str) -> str:
    """Mayúsculas y sin tildes ni signos, para comparar títulos de columna."""
    sin_tildes = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z]", "", sin_tildes.upper())


# Títulos de columna que nos interesan -> nombre interno
_TITULOS = {
    "COD": "cod", "CRD": "crd", "NV": "nv", "NOMBREASIGNATURA": "nombre",
    "SEC": "sec", "GR": "gr", "PROFESORTITULAR": "profesor",
    "LUN": "LUN", "MAR": "MAR", "MIE": "MIE", "JUE": "JUE", "VIE": "VIE", "SAB": "SAB",
}


def _identificar_titulo(texto: str) -> str | None:
    t = _normalizar(texto)
    if t in _TITULOS:
        return _TITULOS[t]
    # Tolerancia a errores pequeños del OCR ("PROFESOR TITULAF", "NOMBRE ASIGNATUR"...)
    if t.startswith("PROFESOR"):
        return "profesor"
    if t.startswith("NOMBRE"):
        return "nombre"
    if t in ("SA", "SAE", "SAI", "SAL", "SAR"):  # "SAB" cortado por el borde derecho
        return "SAB"
    return None


# Confusiones típicas del OCR al leer números
_CORRECCION_DIGITOS = str.maketrans({"O": "0", "o": "0", "D": "0", "l": "1", "I": "1",
                                     "|": "1", "S": "5", "B": "8", "—": "-", "–": "-",
                                     "_": "-", "~": "-", ".": "-"})

_RANGO = re.compile(r"(\d{1,2})\s*-\s*(\d{1,2})")


def _partir_sin_guion(numero: str) -> tuple[int, int] | None:
    """Recupera un rango al que el OCR le comió el guion: "1517" -> (15, 17), "710" -> (7, 10).

    Solo se acepta si hay exactamente una forma válida de partir el número.
    """
    opciones = []
    for corte in range(1, len(numero)):
        ini, fin = int(numero[:corte]), int(numero[corte:])
        if numero[corte] != "0" and HORA_MIN <= ini < fin <= HORA_MAX:
            opciones.append((ini, fin))
    return opciones[0] if len(opciones) == 1 else None


def interpretar_rangos(texto: str) -> tuple[list[tuple[int, int]], bool]:
    """Extrae rangos "H-H" de una celda de día.

    Devuelve (rangos, dudoso). dudoso es True si sobró texto que no se pudo interpretar,
    si algún rango no es válido (fuera de 7-22) o si hubo que adivinar un guion perdido.
    """
    limpio = texto.translate(_CORRECCION_DIGITOS)
    rangos = []
    dudoso = False
    for ini, fin in _RANGO.findall(limpio):
        ini, fin = int(ini), int(fin)
        if HORA_MIN <= ini < fin <= HORA_MAX:
            rangos.append((ini, fin))
        else:
            dudoso = True
    # Números sueltos que no formaron un rango: ¿es un rango sin guion?
    for numero in re.findall(r"\d+", _RANGO.sub(" ", limpio)):
        rango = _partir_sin_guion(numero) if 3 <= len(numero) <= 4 else None
        if rango:
            rangos.append(rango)
        dudoso = True
    return rangos, dudoso


def _corregir_nombre(texto: str) -> str:
    """Limpia el nombre del curso y arregla números romanos mal leídos ("Il" -> "II")."""
    palabras = texto.upper().split()
    # Una palabra hecha solo de I, L, 1 o | al final suele ser un romano (II, III...)
    if palabras and re.fullmatch(r"[IL1|]{1,4}", palabras[-1]):
        palabras[-1] = "I" * len(palabras[-1])
    return " ".join(palabras)


def _es_rango_valido(texto: str) -> bool:
    rangos, problema = interpretar_rangos(texto)
    return bool(rangos) and not problema


def _solo_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto.translate(_CORRECCION_DIGITOS))


# =============================================================================
# 4. Función principal
# =============================================================================
def _a_gris(imagen) -> np.ndarray:
    """Acepta ruta, bytes, imagen PIL o arreglo de numpy y devuelve escala de grises."""
    if isinstance(imagen, (str, os.PathLike)):
        gris = cv2.imread(str(imagen), cv2.IMREAD_GRAYSCALE)
        if gris is None:
            raise ValueError(f"No se pudo abrir la imagen: {imagen}")
        return gris
    if isinstance(imagen, (bytes, bytearray)):
        datos = np.frombuffer(imagen, np.uint8)
        return cv2.imdecode(datos, cv2.IMREAD_GRAYSCALE)
    if isinstance(imagen, Image.Image):
        return np.array(imagen.convert("L"))
    arr = np.asarray(imagen)
    if arr.ndim == 3:
        return cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
    return arr


def leer_captura(imagen) -> tuple[Curso, list[str]]:
    """Lee una captura (un curso) y devuelve el Curso y una lista de avisos para revisar.

    Los avisos describen celdas dudosas; la app las mostrará en la tabla de revisión.
    """
    gris = _a_gris(imagen)
    avisos: list[str] = []
    franjas = _franjas(gris)

    # --- Buscar las dos filas de títulos: la del curso y la de las secciones ---
    titulos_curso = titulos_secc = None
    i_curso = i_secc = None
    for i, (y0, y1) in enumerate(franjas):
        columnas = _columnas(gris, y0, y1)
        # Leemos todas las celdas de la franja a la vez (en paralelo)
        with ThreadPoolExecutor(max_workers=4) as hilos:
            textos = list(hilos.map(lambda c, y0=y0, y1=y1: _leer_celda(gris, c[0], c[1], y0, y1), columnas))
        nombres = {}
        for (x0, x1), texto in zip(columnas, textos):
            nombre = _identificar_titulo(texto)
            if nombre:
                nombres[nombre] = (x0, x1)
        if titulos_curso is None and "cod" in nombres:
            titulos_curso, i_curso = nombres, i
        elif titulos_secc is None and "sec" in nombres:
            titulos_secc, i_secc = nombres, i
            break

    if titulos_curso is None or i_curso + 1 >= len(franjas):
        raise ValueError("No se encontró el encabezado del curso (COD., CRD., Nv., NOMBRE ASIGNATURA).")
    if titulos_secc is None:
        raise ValueError("No se encontró la tabla de secciones (SEC., PROFESOR TITULAR, LUN...).")

    # --- Datos del curso: la fila justo debajo de los títulos ---
    y0, y1 = franjas[i_curso + 1]

    def valor(campo, **kw):
        if campo not in titulos_curso:
            return ""
        x0, x1 = titulos_curso[campo]
        return _leer_celda(gris, x0, x1, y0, y1, **kw)

    codigo = _solo_digitos(valor("cod", permitidos="0123456789",
                                valida=lambda t: len(_solo_digitos(t)) in (4, 6)))
    if len(codigo) not in (4, 6):
        avisos.append(f"Código de curso dudoso: '{codigo}' (debería tener 4 o 6 dígitos).")
    crd_txt = valor("crd", permitidos="0123456789.",
                    valida=lambda t: re.fullmatch(r"\d+\.\d", t) is not None).replace(",", ".")
    if re.fullmatch(r"\d{2}", crd_txt):  # el OCR perdió el punto: "40" -> "4.0"
        crd_txt = crd_txt[0] + "." + crd_txt[1]
    try:
        creditos = float(crd_txt)
    except ValueError:
        creditos = 0.0
        avisos.append(f"No se pudieron leer los créditos ('{crd_txt}').")
    nv_txt = _leer_digito_votando(gris, *titulos_curso["nv"], y0, y1) if "nv" in titulos_curso else ""
    nivel = int(nv_txt) if nv_txt else 0
    if not nv_txt:
        avisos.append("No se pudo leer el nivel.")
    nombre = _corregir_nombre(valor("nombre"))
    if not nombre:
        avisos.append("No se pudo leer el nombre del curso.")

    # --- Secciones: cada franja debajo de los títulos de sección ---
    # Tesseract es un programa aparte, así que podemos leer varias filas a la vez (hilos).
    def leer_fila(franja):
        y0, y1 = franja
        x0, x1 = titulos_secc["sec"]
        sec = _solo_digitos(_leer_celda(gris, x0, x1, y0, y1, permitidos="0123456789",
                                        valida=lambda t: len(_solo_digitos(t)) == 3))
        if not sec:
            return None  # fila vacía o que no es sección
        grupo = ""
        if "gr" in titulos_secc:  # casi siempre vacía
            x0, x1 = titulos_secc["gr"]
            grupo = _leer_digito_votando(gris, x0, x1, y0, y1)
        prof_txt = ""
        if "profesor" in titulos_secc:
            x0, x1 = titulos_secc["profesor"]
            prof_txt = _leer_celda(gris, x0, x1, y0, y1)
        dias = {}
        for dia in DIAS:
            if dia in titulos_secc:
                x0, x1 = titulos_secc[dia]
                dias[dia] = _leer_celda(gris, x0, x1, y0, y1, permitidos="0123456789-",
                                        varias_lineas=True, valida=_es_rango_valido)
        return sec, grupo, prof_txt, dias

    with ThreadPoolExecutor(max_workers=4) as hilos:
        filas = list(hilos.map(leer_fila, franjas[i_secc + 1 :]))

    secciones: list[Seccion] = []
    for fila in filas:
        if fila is None:
            continue
        sec, grupo, prof_txt, dias = fila
        sec_txt = f"{sec}-{grupo}" if grupo else sec  # para los avisos
        profesor = primer_apellido(re.sub(r"[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]", " ", prof_txt))
        if not profesor:
            avisos.append(f"Sección {sec_txt}: no se pudo leer el profesor.")

        bloques: list[Bloque] = []
        for dia, texto in dias.items():
            if not texto:
                continue
            rangos, dudoso = interpretar_rangos(texto)
            if dudoso:
                leido = ", ".join(f"{i}-{f}" for i, f in rangos) or "nada"
                avisos.append(f"Sección {sec_txt}, {dia}: se leyó '{texto}' y se tomó como {leido}. Revísalo.")
            bloques.extend(Bloque(DIAS.index(dia), ini, fin) for ini, fin in rangos)

        if not bloques:
            avisos.append(f"Sección {sec_txt}: no se encontró ningún horario.")
        secciones.append(Seccion(sec, profesor, bloques, grupo))

    faltan = [d for d in DIAS if d not in titulos_secc]
    if faltan:
        avisos.append(f"No se encontraron las columnas {', '.join(faltan)} (¿captura cortada?).")
    if not secciones:
        avisos.append("No se encontró ninguna sección.")

    curso = Curso(codigo=codigo, nombre=nombre, creditos=creditos, nivel=nivel, secciones=secciones)
    return curso, avisos
