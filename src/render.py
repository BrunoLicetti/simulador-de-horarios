"""Fase 5: grilla del horario con colores, etiquetas configurables y leyenda.

La grilla se arma una sola vez como "matriz" (texto + color por celda) y se usa tanto
para la pantalla (HTML) como para el PDF, así ambos se ven igual.
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape

from .modelos import DIAS_LARGOS, HORA_MAX, HORA_MIN, Curso, Seccion

# Colores pastel para los cursos (texto oscuro encima se lee bien)
PALETA = ["#AED9F5", "#B8E6B8", "#F7C6D9", "#D9C7F2", "#FFF0A8", "#A8E6E0",
          "#F5D0A9", "#C9D6A3", "#F2B8B5", "#C3CDE6"]
COLOR_INAMOVIBLE = "#FDE3CC"   # durazno, como en la referencia
COLOR_ENCABEZADO = "#D9D9D9"
TEXTO_INAMOVIBLE = "Ocupado"

# Campos que el usuario puede mostrar en cada celda (máximo 2)
CAMPOS = ["Código", "Nombre del curso", "Sección", "Profesor"]
CAMPOS_POR_DEFECTO = ["Código", "Sección"]
MAX_CAMPOS = 2
LARGO_MAX_NOMBRE = 18  # los nombres largos se acortan con "…"

FRANJAS = [f"{h}-{h + 1}" for h in range(HORA_MIN, HORA_MAX)]


@dataclass
class Celda:
    texto: str = ""
    color: str | None = None   # None = sin color (vacía)


def colores_por_curso(codigos: list[str]) -> dict[str, str]:
    """Asigna un color a cada curso según su orden (el mismo en todas las propuestas)."""
    return {c: PALETA[i % len(PALETA)] for i, c in enumerate(codigos)}


def _acortar(texto: str, largo: int = LARGO_MAX_NOMBRE) -> str:
    return texto if len(texto) <= largo else texto[: largo - 1].rstrip() + "…"


def campos_validos(campos: list[str] | None) -> list[str]:
    """Respeta el máximo de 2; si no se eligió ninguno, usa código + sección."""
    elegidos = [c for c in (campos or []) if c in CAMPOS][:MAX_CAMPOS]
    return elegidos or list(CAMPOS_POR_DEFECTO)


def etiqueta(curso: Curso, fila: Seccion, campos: list[str] | None = None) -> str:
    """Texto de la celda, p. ej. '1459 - 301' o 'CÁLCULO II - Perez'."""
    valores = {
        "Código": curso.codigo,
        "Nombre del curso": _acortar(curso.nombre),
        "Sección": fila.etiqueta,
        "Profesor": fila.profesor,
    }
    return " - ".join(valores[c] for c in campos_validos(campos) if valores[c])


def matriz(filas: dict[str, Seccion], cursos: dict[str, Curso], inamovibles: set[tuple[int, int]],
           campos: list[str] | None, colores: dict[str, str]) -> list[list[Celda]]:
    """Matriz [franja][día] de Celdas. filas: código de curso -> fila elegida."""
    m = [[Celda() for _ in DIAS_LARGOS] for _ in FRANJAS]
    for dia, hora in inamovibles:
        m[hora - HORA_MIN][dia] = Celda(TEXTO_INAMOVIBLE, COLOR_INAMOVIBLE)
    for codigo, fila in filas.items():
        texto = etiqueta(cursos[codigo], fila, campos)
        for dia, hora in fila.horas():
            m[hora - HORA_MIN][dia] = Celda(texto, colores.get(codigo, PALETA[0]))
    return m


def leyenda(filas: dict[str, Seccion], cursos: dict[str, Curso]) -> list[tuple[str, str, str, str]]:
    """[(código, nombre, sección, profesor)] de la propuesta."""
    return [(c, cursos[c].nombre, f.etiqueta, f.profesor) for c, f in filas.items()]


# --- HTML para la pantalla -----------------------------------------------------
_ESTILO = """
<style>
.grilla {border-collapse: collapse; width: 100%; font-family: Arial, sans-serif; font-size: 13px;
         table-layout: fixed; background: #FFFFFF; color: #1F1F1F;}
.grilla th, .grilla td {border: 1px solid #9E9E9E; padding: 3px 2px; text-align: center;
                        white-space: nowrap; overflow: hidden; text-overflow: ellipsis; height: 22px;}
.grilla th {background: COLOR_ENC; font-weight: bold;}
.grilla td.hora {font-weight: normal; width: 9%;}
.grilla td.ocupado {color: #8A6A4F; font-style: italic;}
.leyenda {margin: 8px 0 4px 0; font-family: Arial, sans-serif; font-size: 13px;}
.leyenda span.muestra {display: inline-block; width: 14px; height: 14px; border: 1px solid #777;
                       vertical-align: middle; margin-right: 6px;}
</style>
""".replace("COLOR_ENC", COLOR_ENCABEZADO)


def grilla_html(m: list[list[Celda]]) -> str:
    """Tabla HTML con el formato de la salida esperada."""
    partes = [_ESTILO, '<table class="grilla"><tr><th style="width:9%">HORA</th>']
    partes += [f"<th>{d}</th>" for d in DIAS_LARGOS]
    partes.append("</tr>")
    for franja, fila in zip(FRANJAS, m):
        partes.append(f'<tr><td class="hora">{franja}</td>')
        for celda in fila:
            clase = ' class="ocupado"' if celda.texto == TEXTO_INAMOVIBLE else ""
            fondo = f' style="background:{celda.color}"' if celda.color else ""
            partes.append(f'<td{clase}{fondo} title="{escape(celda.texto)}">{escape(celda.texto)}</td>')
        partes.append("</tr>")
    partes.append("</table>")
    return "".join(partes)


def leyenda_html(filas: dict[str, Seccion], cursos: dict[str, Curso], colores: dict[str, str],
                 hay_inamovibles: bool = False) -> str:
    lineas = []
    for codigo, nombre, seccion, profesor in leyenda(filas, cursos):
        lineas.append(f'<div><span class="muestra" style="background:{colores.get(codigo, PALETA[0])}"></span>'
                      f"<b>{escape(codigo)}</b> · {escape(nombre)} · Sección {escape(seccion)} · "
                      f"{escape(profesor or 'sin profesor')}</div>")
    if hay_inamovibles:
        lineas.append(f'<div><span class="muestra" style="background:{COLOR_INAMOVIBLE}"></span>'
                      "Horas inamovibles (ocupadas)</div>")
    return '<div class="leyenda">' + "".join(lineas) + "</div>"
