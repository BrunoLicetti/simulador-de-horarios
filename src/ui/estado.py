"""Datos de la sesión (st.session_state). Nada se guarda al cerrar la página."""
import streamlit as st


def iniciar():
    """Crea las claves de la sesión la primera vez."""
    st.session_state.setdefault("cursos", {})          # id -> datos del curso (ver ui/cursos.py)
    st.session_state.setdefault("siguiente_id", 1)     # para dar un id único a cada curso
    st.session_state.setdefault("archivos_leidos", set())  # capturas ya procesadas
    st.session_state.setdefault("duplicados", [])      # cursos nuevos con código repetido
    st.session_state.setdefault("resultado", None)     # último resultado del motor


def nuevo_id() -> int:
    n = st.session_state.siguiente_id
    st.session_state.siguiente_id += 1
    return n
