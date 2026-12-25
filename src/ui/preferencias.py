"""Paso 3: preferencias blandas (profesores, orden, virtualidad y turno)."""
import streamlit as st

from ..modelos import DIAS, Curso
from . import estilo
from .estado import datos, guardar, k

ORDEN = {"Ordenado (sin huecos)": "ordenado", "Regular (algunos huecos)": "regular",
         "Flexible (me da igual)": "flexible"}
TURNOS = {"Mañana (7-11)": "manana", "Tarde (11-18)": "tarde", "Noche (18-22)": "noche"}
VIRTUALIDAD = {"Regular": "regular", "Menos virtualidad": "menos"}


def _inverso(mapa: dict, valor):
    return next(t for t, v in mapa.items() if v == valor)


def _apellidos(texto: str) -> list[str]:
    return [a.strip() for a in (texto or "").split(",") if a.strip()]


def mostrar(cursos: list[Curso]):
    p = datos()["preferencias"]
    estilo.titulo_paso(3, "tune", "Preferencias",
                       "Profesores, orden y turno. Todas son opcionales: solo suman puntos, nunca descartan un horario.")

    # --- Profesores preferidos ---
    with st.container(border=True):
        st.markdown("**👩‍🏫 Profesores preferidos** (por curso, apellidos separados por coma)")
        if not cursos:
            st.info("Primero carga tus cursos (sin errores) en el paso 1.")
        for c in cursos:
            apellidos = sorted({s.profesor for s in c.secciones if s.profesor})
            clave = k(f"pref_prof_{c.codigo}")
            st.text_input(f"{c.codigo} · {c.nombre}", value=", ".join(p["profesores"].get(c.codigo, [])),
                          key=clave, placeholder=("p. ej. " + ", ".join(apellidos[:2])) if apellidos else "",
                          help="Profesores en la captura: " + ", ".join(apellidos),
                          on_change=guardar, args=(p["profesores"], c.codigo, clave, _apellidos))

    # --- Orden ---
    with st.container(border=True):
        st.markdown("**🧩 Nivel de orden** (horas libres entre clases en un mismo día)")
        st.radio("Orden", list(ORDEN), index=list(ORDEN.values()).index(p["orden"]), key=k("pref_orden"),
                 horizontal=True, label_visibility="collapsed",
                 on_change=guardar, args=(p, "orden", k("pref_orden"), ORDEN.get))
        if p["orden"] == "ordenado":
            st.info("Esto puede reducir los días que vas a la universidad.")

    # --- Virtualidad ---
    with st.container(border=True):
        st.markdown("**💻 Virtualidad**")
        st.radio("Virtualidad", list(VIRTUALIDAD), index=list(VIRTUALIDAD.values()).index(p["virtualidad"]),
                 key=k("pref_virt"), horizontal=True, label_visibility="collapsed",
                 on_change=guardar, args=(p, "virtualidad", k("pref_virt"), VIRTUALIDAD.get))
        if p["virtualidad"] == "menos":
            st.selectbox("¿Cuál es tu día virtual?", DIAS[:5], index=p["dia_virtual"], key=k("pref_dia"),
                         help="Un curso con cualquier clase ese día cuenta como virtual.",
                         on_change=guardar, args=(p, "dia_virtual", k("pref_dia"), DIAS.index))

    # --- Turno ---
    with st.container(border=True):
        st.markdown("**🕐 Turno**")
        st.multiselect("Turnos preferidos", list(TURNOS), default=[_inverso(TURNOS, t) for t in p["turnos"]],
                       key=k("pref_turnos"), placeholder="Sin preferencia", label_visibility="collapsed",
                       on_change=guardar,
                       args=(p, "turnos", k("pref_turnos"), lambda v: [TURNOS[t] for t in v]))
