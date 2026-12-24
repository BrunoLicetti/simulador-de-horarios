"""Datos de la sesión, guardados en claves PROPIAS de st.session_state.

Por qué: cuando un widget deja de mostrarse (al cambiar de paso), Streamlit borra su estado.
Por eso los datos del usuario NO viven en las claves de los widgets, sino en
`st.session_state.datos`, un diccionario que ningún widget usa:
- cada widget toma de aquí su valor inicial, y
- con `on_change` copia aquí su nuevo valor.

Nada se guarda al cerrar la página.
"""
from __future__ import annotations

import uuid

import streamlit as st

from ..modelos import Curso, Preferencias
from ..tabla import COLUMNAS, curso_a_tabla, tabla_a_secciones


def _datos_vacios() -> dict:
    return {
        # Identificador de la sesión: va en las claves de los widgets, así "Reiniciar"
        # crea widgets nuevos (también un cargador de archivos vacío).
        "sesion": uuid.uuid4().hex[:8],
        "paso": 1,
        "max_visitado": 1,
        # Cursos: id -> {"codigo", "nombre", "creditos", "nivel", "tabla_base", "version",
        #                "avisos", "origen"}
        "cursos": {},
        "siguiente_id": 1,
        "archivos_leidos": set(),
        "duplicados": [],          # [(Curso, avisos, origen, id del curso ya cargado)]
        "inamovibles": {"activas": False, "horas": set(), "base": set(), "version": 0},
        "preferencias": {"profesores": {}, "orden": "regular", "virtualidad": "regular",
                         "dia_virtual": 0, "turnos": []},
        "prioridad": [],           # orden arrastrado, p. ej. ["turno", "orden"]
        "campos": None,            # campos de la etiqueta en la grilla (None = por defecto)
        "resultado": None,         # (Resultado, cursos por código, inamovibles, huella)
    }


def iniciar():
    if "datos" not in st.session_state:
        st.session_state.datos = _datos_vacios()


def datos() -> dict:
    return st.session_state.datos


def reiniciar():
    """Borra toda la sesión (cursos, preferencias, archivos subidos...)."""
    st.session_state.clear()
    iniciar()


def k(nombre: str) -> str:
    """Clave de widget ligada a la sesión actual."""
    return f"{nombre}__{datos()['sesion']}"


def guardar(diccionario: dict, campo: str, clave_widget: str, convertir=None):
    """Callback on_change: copia el valor del widget a los datos propios."""
    valor = st.session_state.get(clave_widget)
    diccionario[campo] = convertir(valor) if convertir else valor


# --- Cursos ---------------------------------------------------------------------
def agregar_curso(curso: Curso, avisos: list[str], origen: str) -> int:
    d = datos()
    cid = d["siguiente_id"]
    d["siguiente_id"] += 1
    d["cursos"][cid] = {
        "codigo": curso.codigo, "nombre": curso.nombre, "creditos": float(curso.creditos),
        "nivel": int(curso.nivel), "tabla_base": curso_a_tabla(curso), "version": 0,
        "avisos": avisos, "origen": origen,
    }
    return cid


def clave_tabla(cid: int) -> str:
    """Clave del editor de la tabla; cambia de versión al consolidar."""
    return k(f"tabla_{cid}_v{datos()['cursos'][cid]['version']}")


def tabla_actual(cid: int):
    """Tabla base + ediciones pendientes del editor (si el editor está en pantalla)."""
    import pandas as pd

    c = datos()["cursos"][cid]
    tabla = c["tabla_base"].copy()
    cambios = st.session_state.get(clave_tabla(cid))
    if not cambios:
        return tabla
    for fila, valores in cambios.get("edited_rows", {}).items():
        for col, valor in valores.items():
            tabla.loc[tabla.index[int(fila)], col] = valor
    borradas = [tabla.index[int(i)] for i in cambios.get("deleted_rows", [])]
    tabla = tabla.drop(index=borradas)
    nuevas = [f for f in cambios.get("added_rows", []) if f]
    if nuevas:
        tabla = pd.concat([tabla, pd.DataFrame(nuevas, columns=COLUMNAS)], ignore_index=True)
    return tabla.reset_index(drop=True)


def consolidar_tablas():
    """Guarda las ediciones como nueva base y renueva la clave del editor.

    Se llama al salir del paso de cursos: así, al volver, el editor se crea con los datos
    ya corregidos y ninguna edición se aplica dos veces.
    """
    for cid, c in datos()["cursos"].items():
        if st.session_state.get(clave_tabla(cid)):
            c["tabla_base"] = tabla_actual(cid)
            c["version"] += 1


def curso_desde_datos(cid: int) -> tuple[Curso | None, list[str]]:
    """Curso con lo que el usuario dejó en pantalla: (Curso o None, errores)."""
    c = datos()["cursos"][cid]
    secciones, errores = tabla_a_secciones(tabla_actual(cid))
    if not c["codigo"].strip():
        errores.insert(0, "Falta el código del curso.")
    if not secciones and not errores:
        errores.append("El curso no tiene ninguna sección con horario.")
    if errores:
        return None, errores
    return Curso(c["codigo"].strip(), c["nombre"].strip(), float(c["creditos"]), int(c["nivel"]), secciones), []


def cursos_listos() -> tuple[list[Curso], list[str]]:
    """Cursos sin errores (para el motor) y nombres de los que tienen errores."""
    listos, con_error, codigos = [], [], set()
    for cid, c in datos()["cursos"].items():
        curso, _ = curso_desde_datos(cid)
        if curso is None:
            con_error.append(c["codigo"].strip() or f"curso #{cid}")
        elif curso.codigo in codigos:
            con_error.append(f"{curso.codigo} (código repetido)")
        else:
            codigos.add(curso.codigo)
            listos.append(curso)
    return listos, con_error


# --- Preferencias -----------------------------------------------------------------
def inamovibles_vigentes() -> set[tuple[int, int]]:
    """Horas inamovibles que se aplican (vacío si están desactivadas; no se pierden)."""
    ina = datos()["inamovibles"]
    return set(ina["horas"]) if ina["activas"] else set()


def preferencias(cursos: list[Curso]) -> Preferencias:
    """Objeto Preferencias a partir de los datos guardados."""
    p = datos()["preferencias"]
    codigos = {c.codigo for c in cursos}
    menos = p["virtualidad"] == "menos"
    return Preferencias(
        inamovibles=inamovibles_vigentes(),
        profesores_preferidos={c: v for c, v in p["profesores"].items() if c in codigos and v},
        orden=p["orden"],
        virtualidad=p["virtualidad"],
        dia_virtual=p["dia_virtual"] if menos else None,
        turnos=set(p["turnos"]),
        prioridad=list(datos()["prioridad"]),
    )
