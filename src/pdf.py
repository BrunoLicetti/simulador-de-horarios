"""Fase 5: exporta propuestas a PDF con fpdf2 (A4 horizontal, una página por propuesta).

Se usan las fuentes que trae fpdf2 (Helvetica), que admiten tildes y ñ, así que no hay
que instalar nada en Streamlit Cloud. Los emojis no se pueden usar.
"""
from __future__ import annotations

from fpdf import FPDF

from .modelos import DIAS_LARGOS, Curso
from .render import (COLOR_BORDE, COLOR_ENCABEZADO, COLOR_INAMOVIBLE, FRANJAS, PALETA, TEXTO_INAMOVIBLE,
                     leyenda, matriz, tono)

ESTADOS = {"cumple": "Cumple", "parcial": "A medias", "sacrifica": "Sacrifica"}


def _rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


def _latin1(texto: str) -> str:
    """Las fuentes básicas solo admiten latin-1: cambiamos lo que no entre (p. ej. '…')."""
    return texto.replace("…", "...").replace("·", "-").encode("latin-1", "replace").decode("latin-1")


def _ajustar(pdf: FPDF, texto: str, ancho: float, estilo: str = "") -> str:
    """Hace que el texto quepa en la celda: primero achica la letra (8 a 6 pt) y,
    si aún no cabe, lo recorta con "...". Deja la fuente lista para escribirlo."""
    texto = _latin1(texto)
    for tamano in (8, 7.5, 7, 6.5, 6):
        pdf.set_font("Helvetica", estilo, tamano)
        if pdf.get_string_width(texto) <= ancho - 2:
            return texto
    while texto and pdf.get_string_width(texto + "...") > ancho - 2:
        texto = texto[:-1]
    return texto.rstrip() + "..."


def _pagina(pdf: FPDF, numero: int, propuesta, cursos: dict[str, Curso], inamovibles,
            campos, colores):
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, _latin1(f"Propuesta {numero} - {propuesta.titulo}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _latin1(f"Puntaje: {propuesta.puntaje:.0f} / 100"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    # --- Grilla ---
    ancho_hora = 20
    ancho_dia = (pdf.w - pdf.l_margin - pdf.r_margin - ancho_hora) / len(DIAS_LARGOS)
    alto = 6.5
    pdf.set_draw_color(*_rgb(COLOR_BORDE))
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.set_fill_color(*_rgb(COLOR_ENCABEZADO))
    pdf.cell(ancho_hora, alto, "HORA", border=1, align="C", fill=True)
    for dia in DIAS_LARGOS:
        pdf.cell(ancho_dia, alto, _latin1(dia), border=1, align="C", fill=True)
    pdf.ln(alto)

    m = matriz(propuesta.filas, cursos, inamovibles, campos, colores)
    for franja, fila in zip(FRANJAS, m):
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(100, 116, 139)
        pdf.set_fill_color(248, 250, 252)
        pdf.cell(ancho_hora, alto, franja, border=1, align="C", fill=True)
        for celda in fila:
            if celda.color:
                pdf.set_fill_color(*_rgb(celda.color))
                pdf.set_text_color(*_rgb(tono(celda.color)))   # mismo texto que en pantalla
            estilo = "B" if celda.texto == TEXTO_INAMOVIBLE else ""
            texto = _ajustar(pdf, celda.texto, ancho_dia, estilo)  # también fija el tamaño de letra
            pdf.cell(ancho_dia, alto, texto, border=1, align="C", fill=bool(celda.color))
        pdf.ln(alto)
    pdf.set_text_color(15, 23, 42)

    # --- Leyenda ---
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Leyenda", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    filas_leyenda = [(colores.get(c, PALETA[0]), f"{c} - {n} - Sección {s} - {p or 'sin profesor'}")
                     for c, n, s, p in leyenda(propuesta.filas, cursos)]
    if inamovibles:
        filas_leyenda.append((COLOR_INAMOVIBLE, "Horas inamovibles (ocupadas)"))
    for color, texto in filas_leyenda:
        pdf.set_fill_color(*_rgb(color))
        pdf.cell(4, 4, "", border=1, fill=True)
        pdf.cell(2, 4, "")
        pdf.cell(0, 4.5, _latin1(texto), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(0.8)

    # --- Preferencias ---
    resumen = propuesta.resumen()
    if resumen:
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, "Preferencias", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for estado, pref, detalle in resumen:
            pdf.cell(0, 5, _latin1(f"[{ESTADOS[estado]}] {pref}: {detalle}"), new_x="LMARGIN", new_y="NEXT")


def generar_pdf(propuestas: list[tuple[int, object]], cursos: dict[str, Curso],
                inamovibles: set[tuple[int, int]], campos: list[str] | None,
                colores: dict[str, str]) -> bytes:
    """PDF con una página por propuesta. propuestas: [(número, Propuesta)]."""
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=10)
    pdf.set_margins(10, 10, 10)
    pdf.set_title("Propuestas de horario")
    for numero, propuesta in propuestas:
        _pagina(pdf, numero, propuesta, cursos, inamovibles, campos, colores)
    return bytes(pdf.output())
