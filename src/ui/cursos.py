"""Paso 1: subir capturas, revisar lo que leyó el OCR y corregirlo."""
from __future__ import annotations

import streamlit as st

from ..modelos import Curso
from ..ocr import leer_captura
from ..tabla import COLUMNAS
from . import estado
from .estado import datos, guardar, k


def _quitar(cid: int):
    datos()["cursos"].pop(cid, None)


def _procesar_subidas(archivos):
    """Pasa por el OCR las capturas nuevas (las ya leídas se saltan)."""
    d = datos()
    for archivo in archivos:
        if archivo.file_id in d["archivos_leidos"]:
            continue
        d["archivos_leidos"].add(archivo.file_id)
        with st.spinner(f"Leyendo {archivo.name}… (puede tardar unos segundos)"):
            try:
                curso, avisos = leer_captura(archivo.getvalue())
            except Exception as error:  # imagen que no es una captura válida, etc.
                st.error(f"No se pudo leer **{archivo.name}**: {error} Puedes añadir el curso a mano.")
                continue
        repetido = [cid for cid, c in d["cursos"].items() if c["codigo"].strip() == curso.codigo]
        if repetido:
            d["duplicados"].append((curso, avisos, archivo.name, repetido[0]))
        else:
            estado.agregar_curso(curso, avisos, archivo.name)


def _resolver_duplicado(n: int, reemplazar: bool):
    curso, avisos, origen, cid_viejo = datos()["duplicados"].pop(n)
    if reemplazar:
        _quitar(cid_viejo)
        estado.agregar_curso(curso, avisos, origen)


def _mostrar_duplicados():
    """Pregunta qué hacer con capturas de un curso que ya estaba cargado."""
    for n, (curso, _avisos, _origen, _cid) in enumerate(list(datos()["duplicados"])):
        with st.container(border=True):
            st.warning(f"El curso **{curso.codigo} {curso.nombre}** ya estaba cargado. ¿Qué hago con la nueva captura?")
            c1, c2 = st.columns(2)
            c1.button("Reemplazar el anterior", key=f"dup_r_{n}", on_click=_resolver_duplicado, args=(n, True))
            c2.button("Descartar la nueva", key=f"dup_d_{n}", on_click=_resolver_duplicado, args=(n, False))


def _editor_curso(cid: int):
    """Panel de un curso: encabezado editable, tabla de revisión y avisos."""
    c = datos()["cursos"][cid]
    titulo = f"{c['codigo']} · {c['nombre']}".strip(" ·") or "Curso nuevo"
    with st.expander(titulo, expanded=True):
        c1, c2, c3, c4 = st.columns([1.2, 4, 1, 1])
        # Cada campo toma su valor de los datos propios y los actualiza al cambiar
        c1.text_input("Código", value=c["codigo"], key=k(f"cod_{cid}"),
                      on_change=guardar, args=(c, "codigo", k(f"cod_{cid}")))
        c2.text_input("Nombre del curso", value=c["nombre"], key=k(f"nom_{cid}"),
                      on_change=guardar, args=(c, "nombre", k(f"nom_{cid}")))
        c3.number_input("Créditos", value=float(c["creditos"]), min_value=0.0, step=0.5, key=k(f"crd_{cid}"),
                        on_change=guardar, args=(c, "creditos", k(f"crd_{cid}")))
        c4.number_input("Nivel", value=int(c["nivel"]), min_value=0, step=1, key=k(f"nv_{cid}"),
                        on_change=guardar, args=(c, "nivel", k(f"nv_{cid}")))

        for aviso in c["avisos"]:
            st.warning(aviso, icon="⚠️")

        st.caption("Escribe cada día como `7-10`; si hay dos bloques el mismo día: `7-10, 11-14`. "
                   "Añade filas con el **+** de abajo y bórralas seleccionándolas.")
        # El editor parte de la tabla base; sus cambios se leen con estado.tabla_actual()
        st.data_editor(
            c["tabla_base"],
            key=estado.clave_tabla(cid),
            num_rows="dynamic",
            hide_index=True,
            width="stretch",
            column_config={col: st.column_config.TextColumn(col) for col in COLUMNAS}
            | {"GR": st.column_config.TextColumn("GR", help="Grupo: déjalo vacío si no hay"),
               "Profesor": st.column_config.TextColumn("Profesor", help="Solo el primer apellido", width="medium")},
        )
        _, errores = estado.curso_desde_datos(cid)
        for error in errores:
            st.error(error, icon="❌")

        st.button("🗑️ Quitar curso", key=f"quitar_{cid}", on_click=_quitar, args=(cid,))
        st.caption(f"Origen: {c['origen']}")


def mostrar():
    st.subheader("1. Tus cursos")
    st.write("Sube **una captura por curso** del Generador de Horarios, sin ninguna sección marcada.")

    archivos = st.file_uploader("Añadir curso (captura)", type=["png", "jpg", "jpeg"],
                                accept_multiple_files=True, key=k("subida"))
    if archivos:
        _procesar_subidas(archivos)
    _mostrar_duplicados()

    st.button("➕ Añadir curso a mano", key="a_mano",
              on_click=lambda: estado.agregar_curso(Curso("", "", 0.0, 0, []), [], "a mano"))

    if not datos()["cursos"]:
        st.info("Todavía no hay cursos. Sube una captura o añade uno a mano.")
        return
    for cid in list(datos()["cursos"]):
        _editor_curso(cid)
