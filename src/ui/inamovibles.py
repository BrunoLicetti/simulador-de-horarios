"""Pestaña 2: horas inamovibles (prácticas, deporte, almuerzo...)."""
import pandas as pd
import streamlit as st

from ..modelos import DIAS_LARGOS, HORA_MAX, HORA_MIN

FRANJAS = [f"{h}-{h + 1}" for h in range(HORA_MIN, HORA_MAX)]


def _grilla_vacia() -> pd.DataFrame:
    return pd.DataFrame(False, index=FRANJAS, columns=DIAS_LARGOS)


def mostrar():
    st.subheader("2. Horas inamovibles")
    st.write("Marca las horas que **ya tienes ocupadas** (prácticas, trabajo, deporte, almuerzo…). "
             "Ningún curso se pondrá en esas horas.")
    opcion = st.radio("¿Quieres configurarlas?",
                      ["No configurar horarios inamovibles", "Configurar horarios inamovibles"],
                      key="inamovibles_opcion")
    if opcion.startswith("Configurar"):
        st.session_state.setdefault("inamovibles_base", _grilla_vacia())
        st.data_editor(
            st.session_state.inamovibles_base,
            key="inamovibles_grilla",
            use_container_width=True,
            height=36 * (len(FRANJAS) + 1) + 3,
            column_config={d: st.column_config.CheckboxColumn(d, width="small") for d in DIAS_LARGOS},
        )
        n = len(leer())
        st.caption(f"{n} hora(s) marcada(s)." if n else "Aún no has marcado ninguna hora.")


def leer() -> set[tuple[int, int]]:
    """Horas marcadas como {(dia, hora)}; vacío si eligió no configurar."""
    if not st.session_state.get("inamovibles_opcion", "").startswith("Configurar"):
        return set()
    base = st.session_state.get("inamovibles_base")
    if base is None:
        return set()
    grilla = base.copy()
    cambios = st.session_state.get("inamovibles_grilla") or {}
    for fila, valores in cambios.get("edited_rows", {}).items():
        for col, valor in valores.items():
            grilla.loc[grilla.index[int(fila)], col] = bool(valor)
    marcadas = set()
    for i, franja in enumerate(grilla.index):
        for d, dia in enumerate(grilla.columns):
            if grilla.loc[franja, dia]:
                marcadas.add((d, HORA_MIN + i))
    return marcadas
