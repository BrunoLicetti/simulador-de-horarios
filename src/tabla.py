"""Conversión entre un Curso y la tabla editable de revisión (pandas DataFrame).

En la tabla cada día se escribe como texto: "7-10" o "7-10, 11-14" (varios bloques).
"""
from __future__ import annotations

import re

import pandas as pd

from .modelos import DIAS, HORA_MAX, HORA_MIN, Bloque, Curso, Seccion

COLUMNAS = ["SEC", "GR", "Profesor", *DIAS]

_RANGO = re.compile(r"^\s*(\d{1,2})\s*-\s*(\d{1,2})\s*$")


def texto_a_rangos(texto) -> list[tuple[int, int]]:
    """Convierte "7-10, 11-14" en [(7, 10), (11, 14)].

    Acepta comas, punto y coma, barras o saltos de línea como separadores.
    Lanza ValueError con un mensaje claro si algo no es válido.
    """
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return []
    rangos = []
    for parte in re.split(r"[,;/\n]+", str(texto)):
        if not parte.strip():
            continue
        m = _RANGO.match(parte)
        if not m:
            raise ValueError(f"'{parte.strip()}' no tiene el formato H-H (p. ej. 7-10)")
        ini, fin = int(m.group(1)), int(m.group(2))
        if not HORA_MIN <= ini < fin <= HORA_MAX:
            raise ValueError(f"'{ini}-{fin}' debe estar entre {HORA_MIN} y {HORA_MAX} y empezar antes de terminar")
        rangos.append((ini, fin))
    return rangos


def curso_a_tabla(curso: Curso) -> pd.DataFrame:
    """Una fila por (sección, grupo), con los bloques de cada día como texto."""
    filas = []
    for s in curso.secciones:
        fila = {"SEC": s.codigo, "GR": s.grupo, "Profesor": s.profesor}
        for d, dia in enumerate(DIAS):
            fila[dia] = ", ".join(f"{b.inicio}-{b.fin}" for b in s.bloques if b.dia == d)
        filas.append(fila)
    return pd.DataFrame(filas, columns=COLUMNAS).astype(str)


def _texto(valor) -> str:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return ""
    return str(valor).strip()


def tabla_a_secciones(tabla: pd.DataFrame) -> tuple[list[Seccion], list[str]]:
    """Convierte la tabla editada en filas (Seccion). Devuelve (secciones, errores).

    Las filas totalmente vacías se ignoran. Cualquier error se describe en `errores`.
    """
    secciones: list[Seccion] = []
    errores: list[str] = []
    vistas: set[tuple[str, str]] = set()
    for n, fila in enumerate(tabla.to_dict("records"), start=1):
        valores = {c: _texto(fila.get(c)) for c in COLUMNAS}
        if not any(valores.values()):
            continue  # fila vacía (p. ej. recién añadida)
        sec, grupo = valores["SEC"], valores["GR"]
        nombre = f"Fila {n}" + (f" (sección {sec}{'-' + grupo if grupo else ''})" if sec else "")
        if not sec:
            errores.append(f"{nombre}: falta la sección.")
            continue
        if (sec, grupo) in vistas:
            errores.append(f"{nombre}: la sección {sec}{'-' + grupo if grupo else ''} está repetida.")
            continue
        vistas.add((sec, grupo))

        bloques = []
        for d, dia in enumerate(DIAS):
            try:
                bloques += [Bloque(d, i, f) for i, f in texto_a_rangos(valores[dia])]
            except ValueError as e:
                errores.append(f"{nombre}, {dia}: {e}.")
        if not bloques:
            errores.append(f"{nombre}: no tiene ningún horario.")
            continue
        secciones.append(Seccion(sec, valores["Profesor"].capitalize() if valores["Profesor"].isupper()
                                 else valores["Profesor"], bloques, grupo))
    return secciones, errores
