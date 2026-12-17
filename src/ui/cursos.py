"""Pestaña 1: subir capturas, revisar lo que leyó el OCR y corregirlo."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from ..modelos import Curso
from ..ocr import leer_captura
from ..tabla import COLUMNAS, curso_a_tabla, tabla_a_secciones
from .estado import nuevo_id

# Cada curso en la sesión es un diccionario:
#   "curso":  Curso leído (datos iniciales del encabezado)
#   "tabla":  tabla inicial para el editor (no se modifica: así el editor no se reinicia)
#   "avisos": avisos del OCR
#   "origen": nombre del archivo o "a mano"
# Lo que el usuario edita lo guarda Streamlit en las claves de los widgets.


def _agregar(curso: Curso, avisos: list[str], origen: str) -> int:
    cid = nuevo_id()
    st.session_state.cursos[cid] = {"curso": curso, "tabla": curso_a_tabla(curso),
                                    "avisos": avisos, "origen": origen}
    return cid


def _quitar(cid: int):
    st.session_state.cursos.pop(cid, None)
    st.session_state.resultado = None


def _codigo_actual(cid: int) -> str:
    datos = st.session_state.cursos[cid]
    return st.session_state.get(f"cod_{cid}", datos["curso"].codigo).strip()


def _procesar_subidas(archivos):
    """Pasa por el OCR las capturas nuevas (las ya leídas se saltan)."""
    for archivo in archivos:
        if archivo.file_id in st.session_state.archivos_leidos:
            continue
        st.session_state.archivos_leidos.add(archivo.file_id)
        with st.spinner(f"Leyendo {archivo.name}… (puede tardar unos segundos)"):
            try:
                curso, avisos = leer_captura(archivo.getvalue())
            except Exception as error:  # imagen que no es una captura válida, etc.
                st.error(f"No se pudo leer **{archivo.name}**: {error} Puedes añadir el curso a mano.")
                continue
        repetido = [cid for cid in st.session_state.cursos if _codigo_actual(cid) == curso.codigo]
        if repetido:
            st.session_state.duplicados.append((curso, avisos, archivo.name, repetido[0]))
        else:
            _agregar(curso, avisos, archivo.name)
        st.session_state.resultado = None


def _mostrar_duplicados():
    """Pregunta qué hacer con capturas de un curso que ya estaba cargado."""
    for n, (curso, avisos, origen, cid_viejo) in enumerate(list(st.session_state.duplicados)):
        with st.container(border=True):
            st.warning(f"El curso **{curso.codigo} {curso.nombre}** ya estaba cargado. ¿Qué hago con la nueva captura?")
            c1, c2 = st.columns(2)
            if c1.button("Reemplazar el anterior", key=f"dup_r_{n}_{curso.codigo}"):
                _quitar(cid_viejo)
                _agregar(curso, avisos, origen)
                st.session_state.duplicados.pop(n)
                st.rerun()
            if c2.button("Descartar la nueva", key=f"dup_d_{n}_{curso.codigo}"):
                st.session_state.duplicados.pop(n)
                st.rerun()


def _editor_curso(cid: int, datos: dict):
    """Panel de un curso: encabezado editable, tabla de revisión y avisos."""
    curso: Curso = datos["curso"]
    titulo = f"{st.session_state.get(f'cod_{cid}', curso.codigo)} · {st.session_state.get(f'nom_{cid}', curso.nombre)}"
    with st.expander(titulo or "Curso nuevo", expanded=True):
        c1, c2, c3, c4 = st.columns([1.2, 4, 1, 1])
        c1.text_input("Código", value=curso.codigo, key=f"cod_{cid}")
        c2.text_input("Nombre del curso", value=curso.nombre, key=f"nom_{cid}")
        c3.number_input("Créditos", value=float(curso.creditos), min_value=0.0, step=0.5, key=f"crd_{cid}")
        c4.number_input("Nivel", value=int(curso.nivel), min_value=0, step=1, key=f"nv_{cid}")

        for aviso in datos["avisos"]:
            st.warning(aviso, icon="⚠️")

        st.caption("Escribe cada día como `7-10`; si hay dos bloques el mismo día: `7-10, 11-14`. "
                   "Añade filas con el **+** de abajo y bórralas seleccionándolas.")
        st.data_editor(
            datos["tabla"],
            key=f"tabla_{cid}",
            num_rows="dynamic",
            hide_index=True,
            use_container_width=True,
            column_config={c: st.column_config.TextColumn(c) for c in COLUMNAS}
            | {"GR": st.column_config.TextColumn("GR", help="Grupo: déjalo vacío si no hay"),
               "Profesor": st.column_config.TextColumn("Profesor", help="Solo el primer apellido", width="medium")},
        )
        _, errores = curso_desde_editor(cid)
        for error in errores:
            st.error(error, icon="❌")

        st.button("🗑️ Quitar curso", key=f"quitar_{cid}", on_click=_quitar, args=(cid,))
        st.caption(f"Origen: {datos['origen']}")


def _tabla_editada(cid: int) -> pd.DataFrame:
    """Aplica los cambios del editor (guardados por Streamlit) a la tabla inicial."""
    tabla = st.session_state.cursos[cid]["tabla"].copy()
    cambios = st.session_state.get(f"tabla_{cid}")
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
    return tabla


def curso_desde_editor(cid: int) -> tuple[Curso | None, list[str]]:
    """Construye el Curso con lo que el usuario dejó en pantalla. (Curso o None, errores)."""
    datos = st.session_state.cursos[cid]
    base: Curso = datos["curso"]
    codigo = st.session_state.get(f"cod_{cid}", base.codigo).strip()
    nombre = st.session_state.get(f"nom_{cid}", base.nombre).strip()
    secciones, errores = tabla_a_secciones(_tabla_editada(cid))
    if not codigo:
        errores.insert(0, "Falta el código del curso.")
    if not secciones and not errores:
        errores.append("El curso no tiene ninguna sección con horario.")
    if errores:
        return None, errores
    return Curso(codigo, nombre, float(st.session_state.get(f"crd_{cid}", base.creditos)),
                 int(st.session_state.get(f"nv_{cid}", base.nivel)), secciones), []


def cursos_listos() -> tuple[list[Curso], list[str]]:
    """Cursos sin errores para el motor, y nombres de los que tienen errores."""
    listos, con_error = [], []
    codigos = set()
    for cid in st.session_state.cursos:
        curso, errores = curso_desde_editor(cid)
        if curso is None:
            con_error.append(_codigo_actual(cid) or f"curso #{cid}")
        elif curso.codigo in codigos:
            con_error.append(f"{curso.codigo} (código repetido)")
        else:
            codigos.add(curso.codigo)
            listos.append(curso)
    return listos, con_error


def mostrar():
    st.subheader("1. Tus cursos")
    st.write("Sube **una captura por curso** del Generador de Horarios, sin ninguna sección marcada.")

    archivos = st.file_uploader("Añadir curso (captura)", type=["png", "jpg", "jpeg"],
                                accept_multiple_files=True)
    if archivos:
        _procesar_subidas(archivos)
    _mostrar_duplicados()

    if st.button("➕ Añadir curso a mano"):
        _agregar(Curso("", "", 0.0, 0, []), [], "a mano")
        st.rerun()

    if not st.session_state.cursos:
        st.info("Todavía no hay cursos. Sube una captura o añade uno a mano.")
        return
    for cid, datos in list(st.session_state.cursos.items()):
        _editor_curso(cid, datos)
