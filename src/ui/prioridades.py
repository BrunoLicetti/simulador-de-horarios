"""Paso 4: ordenar las preferencias configuradas (arriba = más importante)."""
import streamlit as st

from ..modelos import Curso
from ..motor import PREFERENCIAS, preferencias_activas
from . import estado, estilo
from .estado import datos
from .lista_prioridades import lista_prioridades

# Descripción, ícono Material y color de cada preferencia
DETALLE = {
    "profesores": ("Que te toquen los profesores que elegiste en cada curso.", "person_check", "#6366F1"),
    "orden": ("Pocas horas libres entre clases de un mismo día.", "layers", "#A855F7"),
    "virtualidad": ("No llevar cursos el día que tienes clases virtuales.", "laptop", "#0EA5E9"),
    "turno": ("Que tus clases caigan en el turno que prefieres.", "light_mode", "#F59E0B"),
}


def orden_vigente(cursos: list[Curso]) -> list[str]:
    """Preferencias activas en el orden guardado (las nuevas van al final)."""
    activas = preferencias_activas(cursos, estado.preferencias(cursos))
    guardado = [p for p in datos()["prioridad"] if p in activas]
    return guardado + [p for p in activas if p not in guardado]


def mostrar(cursos: list[Curso]):
    estilo.titulo_paso(4, "low_priority", "Prioridades",
                       "Arrastra las tarjetas o usa las flechas: la de arriba pesa más al elegir entre horarios.")
    orden = orden_vigente(cursos)
    datos()["prioridad"] = orden
    if not orden:
        st.info("No configuraste preferencias: las propuestas se ordenarán por menos huecos.")
        return
    if len(orden) == 1:
        st.info(f"Solo configuraste una preferencia: **{PREFERENCIAS[orden[0]]}**. No hay nada que ordenar.")
        return

    items = [{"id": p, "nombre": PREFERENCIAS[p], "desc": DETALLE[p][0], "icono": DETALLE[p][1],
              "color": DETALLE[p][2]} for p in orden]
    # La clave depende del conjunto de preferencias (no del orden): si cambian, la lista se renueva
    clave = f"prio_{'_'.join(sorted(orden))}_{datos()['sesion']}"
    datos()["prioridad"] = lista_prioridades(items, orden, key=clave)
