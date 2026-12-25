"""Fase 5: grilla del horario con colores, etiquetas configurables y leyenda.

La grilla se arma una sola vez como "matriz" (texto + color por celda) y se usa tanto
para la pantalla (HTML) como para el PDF, así ambos se ven igual.
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape

from .modelos import DIAS_LARGOS, HORA_MAX, HORA_MIN, Curso, Seccion

# Colores pastel para los cursos (fondo) y su tono oscuro (borde y texto).
# La misma paleta la usan la pantalla y el PDF, así ambos se ven igual.
PALETA = ["#DBEAFE", "#D1FAE5", "#EDE9FE", "#FEF3C7", "#FCE7F3", "#CFFAFE",
          "#E0E7FF", "#ECFCCB", "#F3E8FF", "#E2E8F0"]
TONOS = ["#1E40AF", "#065F46", "#5B21B6", "#92400E", "#9D174D", "#155E75",
         "#3730A3", "#3F6212", "#6B21A8", "#334155"]
COLOR_INAMOVIBLE = "#FDE3CC"   # durazno, como en la referencia
TONO_INAMOVIBLE = "#9A3412"
COLOR_ENCABEZADO = "#F1F5F9"
COLOR_BORDE = "#E2E8F0"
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


def tono(color: str) -> str:
    """Color oscuro (borde/texto) que acompaña a un fondo de la paleta."""
    if color == COLOR_INAMOVIBLE:
        return TONO_INAMOVIBLE
    return TONOS[PALETA.index(color)] if color in PALETA else "#334155"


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
.grilla-marco {overflow-x: auto; border: 1px solid #E2E8F0; border-radius: 14px; background: #FFFFFF;}
.grilla {border-collapse: separate; border-spacing: 0; width: 100%; min-width: 640px; table-layout: fixed;
         font-size: 12px; color: #0F172A;}
.grilla th {background: COLOR_ENC; color: #475569; font-weight: 700; letter-spacing: .04em; font-size: 11px;
            padding: 8px 2px; border-bottom: 1px solid #E2E8F0; text-align: center;}
.grilla th.hora {width: 72px;}
.grilla td {border-bottom: 1px solid #F1F5F9; border-left: 1px solid #F1F5F9; padding: 2px; height: 30px;}
.grilla td.hora {background: #F8FAFC; color: #64748B; text-align: center; border-left: none;
                 font-family: ui-monospace, monospace; font-size: 11px;}
.grilla .bloque {border-radius: 7px; padding: 3px 6px; font-weight: 600; font-size: 11.5px; line-height: 1.25;
                 white-space: nowrap; overflow: hidden; text-overflow: ellipsis; border: 1px solid; text-align: center;}
.grilla .bloque.ocupado {font-weight: 700; font-size: 10.5px; letter-spacing: .04em; text-transform: uppercase;}
.leyenda {display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 10px 0; font-size: 12.5px;}
.leyenda .chip {border: 1px solid; border-radius: 8px; padding: 3px 9px;}
.leyenda .chip small {opacity: .8;}
</style>
""".replace("COLOR_ENC", COLOR_ENCABEZADO)


def grilla_html(m: list[list[Celda]]) -> str:
    """Tabla HTML: bloques redondeados del color de cada curso."""
    partes = [_ESTILO, '<div class="grilla-marco"><table class="grilla"><tr><th class="hora">HORA</th>']
    partes += [f"<th>{d}</th>" for d in DIAS_LARGOS]
    partes.append("</tr>")
    for franja, fila in zip(FRANJAS, m):
        partes.append(f'<tr><td class="hora">{franja}</td>')
        for celda in fila:
            if not celda.color:
                partes.append("<td></td>")
                continue
            clase = "bloque ocupado" if celda.texto == TEXTO_INAMOVIBLE else "bloque"
            texto = ("🔒 " if celda.texto == TEXTO_INAMOVIBLE else "") + escape(celda.texto)
            partes.append(f'<td><div class="{clase}" style="background:{celda.color};color:{tono(celda.color)};'
                          f'border-color:{tono(celda.color)}33" title="{escape(celda.texto)}">{texto}</div></td>')
        partes.append("</tr>")
    partes.append("</table></div>")
    return "".join(partes)


def leyenda_html(filas: dict[str, Seccion], cursos: dict[str, Curso], colores: dict[str, str],
                 hay_inamovibles: bool = False) -> str:
    """Etiquetas del color de cada curso: código (sección): nombre · profesor."""
    chips = []
    for codigo, nombre, seccion, profesor in leyenda(filas, cursos):
        color = colores.get(codigo, PALETA[0])
        chips.append(f'<span class="chip" style="background:{color};color:{tono(color)};border-color:{tono(color)}33">'
                     f"<b>{escape(codigo)}</b> (Sec. {escape(seccion)}): {escape(nombre)} "
                     f"<small>· {escape(profesor or 'sin profesor')}</small></span>")
    if hay_inamovibles:
        chips.append(f'<span class="chip" style="background:{COLOR_INAMOVIBLE};color:{TONO_INAMOVIBLE};'
                     f'border-color:{TONO_INAMOVIBLE}33">🔒 Horas inamovibles</span>')
    return '<div class="leyenda">' + "".join(chips) + "</div>"
