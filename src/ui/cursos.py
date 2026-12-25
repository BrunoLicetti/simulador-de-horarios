"""Paso 1: subir capturas, revisar lo que leyó el OCR y corregirlo."""
from __future__ import annotations

from html import escape

import streamlit as st

from ..ejemplo import cursos_ejemplo
from ..modelos import DIAS, Curso
from ..ocr import leer_captura
from ..tabla import COLUMNAS
from . import estado, estilo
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


def _cargar_ejemplo():
    """Reemplaza los cursos por los de ejemplo (datos ficticios)."""
    datos()["cursos"].clear()
    for curso in cursos_ejemplo():
        estado.agregar_curso(curso, [], "ejemplo")


@st.dialog("¿Reemplazar tus cursos?")
def _confirmar_ejemplo():
    st.write("Ya tienes cursos cargados. Si cargas el ejemplo, **se quitarán** y se pondrán 3 cursos ficticios.")
    c1, c2 = st.columns(2)
    if c1.button("Sí, cargar ejemplo", type="primary", key="ejemplo_si", width="stretch"):
        _cargar_ejemplo()
        st.rerun()
    if c2.button("Cancelar", key="ejemplo_no", width="stretch"):
        st.rerun()


def _pedir_ejemplo():
    if datos()["cursos"]:
        _confirmar_ejemplo()
    else:
        _cargar_ejemplo()
        st.rerun()


def _resumen_secciones(cid: int) -> str:
    """HTML con cada sección: número, profesor y pastillas de horario (lo que hay en pantalla)."""
    tabla = estado.tabla_actual(cid)
    filas = []
    for _, f in tabla.iterrows():
        sec = str(f.get("SEC") or "").strip()
        if not sec:
            continue
        gr = str(f.get("GR") or "").strip()
        prof = escape(str(f.get("Profesor") or "").strip() or "—")
        pastillas = "".join(f'<span class="pastilla">{d} {escape(str(f[d]).strip())}</span>'
                            for d in DIAS if str(f.get(d) or "").strip())
        etiqueta = escape(f"{sec}-{gr}" if gr else sec)
        filas.append(f'<div class="secc"><div class="secc-cab"><b>Sección {etiqueta}</b>'
                     f'<span>{prof}</span></div>{pastillas}</div>')
    titulo = f'<div class="secc-titulo">Secciones disponibles ({len(filas)})</div>'
    return titulo + '<div class="secc-grilla">' + "".join(filas) + "</div>"


def _tarjeta_curso(cid: int):
    """Tarjeta de un curso: resumen siempre visible, avisos a la vista y edición desplegable."""
    c = datos()["cursos"][cid]
    with st.container(border=True, key=f"curso_{cid}"):
        cod = escape(c["codigo"].strip() or "Sin código")
        crd = f"{float(c['creditos']):g} créditos"
        nombre = escape(c["nombre"].strip() or "Curso nuevo")
        st.markdown(f'<span class="curso-cod">{cod}</span><span class="curso-crd">{crd}</span>'
                    f'<div class="curso-nom">{nombre}</div>', unsafe_allow_html=True)

        # Avisos del OCR y errores: visibles sin abrir la edición
        for aviso in c["avisos"]:
            st.warning(aviso, icon=":material/warning:")
        _, errores = estado.curso_desde_datos(cid)
        for error in errores:
            st.error(error, icon=":material/error:")

        st.markdown(_resumen_secciones(cid), unsafe_allow_html=True)

        # Un curso a mano empieza abierto (está vacío); uno leído del OCR, cerrado
        with st.expander("Editar curso", icon=":material/edit:", expanded=c["origen"] == "a mano"):
            _editor_curso(cid)


def _editor_curso(cid: int):
    """Campos editables y tabla de revisión de un curso."""
    c = datos()["cursos"][cid]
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
    st.button("Quitar curso", icon=":material/delete:", key=f"quitar_{cid}", on_click=_quitar, args=(cid,))
    st.caption(f"Origen: {c['origen']}")


def mostrar():
    estilo.titulo_paso(1, "upload", "Tus cursos",
                       "Sube <b>una captura por curso</b> del Generador de Horarios, sin ninguna sección marcada. "
                       "Revisa lo que se leyó y corrígelo si hace falta.")

    with st.container(key="zona_carga"):
        archivos = st.file_uploader("Arrastra aquí tus capturas (PNG o JPG, una por curso)",
                                    type=["png", "jpg", "jpeg"], accept_multiple_files=True, key=k("subida"))
        _, centro, _ = st.columns([1, 1, 1])
        if centro.button("Cargar ejemplo", icon=":material/auto_awesome:", key="ejemplo", width="stretch",
                         help="Tres cursos con datos ficticios para probar la app"):
            _pedir_ejemplo()
    if archivos:
        _procesar_subidas(archivos)
    _mostrar_duplicados()

    izq, der = st.columns([3, 1], vertical_alignment="bottom")
    n = len(datos()["cursos"])
    izq.markdown(f'<div class="lista-titulo">Tus cursos ({n})</div>'
                 '<div class="lista-sub">Revisa lo que se leyó y edita las secciones antes de seguir.</div>',
                 unsafe_allow_html=True)
    der.button("Añadir curso a mano", icon=":material/add:", key="a_mano", type="primary", width="stretch",
               on_click=lambda: estado.agregar_curso(Curso("", "", 0.0, 0, []), [], "a mano"))

    if not n:
        st.info("Todavía no hay cursos. Sube una captura, añade uno a mano o carga el ejemplo.")
        return
    # Una tarjeta por fila: así la tabla de edición tiene ancho para todos los días
    for cid in list(datos()["cursos"]):
        _tarjeta_curso(cid)
