"""Paso 2: horas inamovibles (prácticas, deporte, almuerzo...).

Versión provisional con casillas; en la Fase 3 se reemplaza por la grilla para pintar.
"""
import pandas as pd
import streamlit as st

from ..modelos import DIAS_LARGOS, HORA_MAX, HORA_MIN
from . import estilo
from .estado import datos, k

FRANJAS = [f"{h}-{h + 1}" for h in range(HORA_MIN, HORA_MAX)]


def _grilla(horas: set[tuple[int, int]]) -> pd.DataFrame:
    g = pd.DataFrame(False, index=FRANJAS, columns=DIAS_LARGOS)
    for d, h in horas:
        g.iloc[h - HORA_MIN, d] = True
    return g


def _guardar_activas():
    datos()["inamovibles"]["activas"] = st.session_state[k("ina_activas")].startswith("Configurar")
    consolidar()  # al ocultar/mostrar la grilla, que vuelva con las horas ya guardadas


def _clave_grilla() -> str:
    return k(f"ina_grilla_v{datos()['inamovibles']['version']}")


def leer_ediciones():
    """Aplica las casillas cambiadas en pantalla a las horas guardadas.

    Se llama en cada ejecución mientras la grilla está visible, así las horas guardadas
    siempre están al día aunque luego se cambie de paso.
    """
    ina = datos()["inamovibles"]
    cambios = st.session_state.get(_clave_grilla())
    if not cambios:
        return
    g = _grilla(ina["base"])
    for fila, valores in cambios.get("edited_rows", {}).items():
        for col, valor in valores.items():
            g.loc[g.index[int(fila)], col] = bool(valor)
    ina["horas"] = {(d, HORA_MIN + i) for i in range(len(FRANJAS))
                    for d in range(len(DIAS_LARGOS)) if g.iat[i, d]}


def consolidar():
    """Al salir del paso: las horas actuales pasan a ser la base y el editor se renueva."""
    ina = datos()["inamovibles"]
    ina["base"] = set(ina["horas"])
    ina["version"] += 1


def mostrar():
    ina = datos()["inamovibles"]
    estilo.titulo_paso(2, "lock", "Horas inamovibles",
                       "Marca las horas que <b>ya tienes ocupadas</b> (prácticas, trabajo, deporte, almuerzo…). "
                       "Ningún curso se pondrá en esas horas.")
    opciones = ["No configurar horarios inamovibles", "Configurar horarios inamovibles"]
    st.radio("¿Quieres configurarlas?", opciones, index=int(ina["activas"]), key=k("ina_activas"),
             on_change=_guardar_activas)
    if not ina["activas"]:
        if ina["horas"]:
            st.caption(f"Tienes {len(ina['horas'])} hora(s) marcada(s) guardadas, pero no se aplicarán.")
        return

    # El editor parte de la base; las ediciones se leen con leer_ediciones()
    st.data_editor(_grilla(ina["base"]), key=_clave_grilla(), width="stretch",
                   height=36 * (len(FRANJAS) + 1) + 3,
                   column_config={d: st.column_config.CheckboxColumn(d, width="small") for d in DIAS_LARGOS})
    leer_ediciones()
    n = len(ina["horas"])
    st.caption(f"{n} hora(s) marcada(s)." if n else "Aún no has marcado ninguna hora.")
