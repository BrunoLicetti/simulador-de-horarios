"""Paso 4: ordenar las preferencias configuradas arrastrando (arriba = más importante)."""
import streamlit as st
from streamlit_sortables import sort_items

from ..modelos import Curso
from ..motor import PREFERENCIAS, pesos_por_posicion, preferencias_activas
from . import estado
from . import estilo
from .estado import datos, k


def orden_vigente(cursos: list[Curso]) -> list[str]:
    """Preferencias activas en el orden guardado (las nuevas van al final)."""
    activas = preferencias_activas(cursos, estado.preferencias(cursos))
    guardado = [p for p in datos()["prioridad"] if p in activas]
    return guardado + [p for p in activas if p not in guardado]


def mostrar(cursos: list[Curso]):
    estilo.titulo_paso(4, "low_priority", "Prioridades",
                       "Ordena tus preferencias: la de arriba pesa más al elegir entre horarios.")
    orden = orden_vigente(cursos)
    datos()["prioridad"] = orden
    if not orden:
        st.info("No configuraste preferencias: las propuestas se ordenarán por menos huecos.")
        return
    if len(orden) == 1:
        st.info(f"Solo configuraste una preferencia: **{PREFERENCIAS[orden[0]]}**.")
        return

    st.write("Arrastra para ordenar: la de **arriba** es la más importante.")
    nombres = [PREFERENCIAS[p] for p in orden]
    # La clave depende del conjunto de preferencias (no del orden): si cambian, la lista se reinicia
    ordenados = sort_items(nombres, direction="vertical", key=k("prio_" + "_".join(sorted(orden))))
    inverso = {v: c for c, v in PREFERENCIAS.items()}
    datos()["prioridad"] = [inverso[n] for n in ordenados]
    pesos = pesos_por_posicion(datos()["prioridad"])
    st.caption(" · ".join(f"{i + 1}.º {PREFERENCIAS[p]} (peso {pesos[p]})"
                          for i, p in enumerate(datos()["prioridad"])))
