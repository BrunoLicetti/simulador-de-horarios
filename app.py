"""Punto de entrada de la app. Ejecutar con:  streamlit run app.py"""
import streamlit as st

from src.ui import cursos, estado, inamovibles, preferencias, resultados

st.set_page_config(page_title="Simulador de Horarios", page_icon="📅", layout="wide")
estado.iniciar()

st.title("📅 Simulador de Horarios de Matrícula")
st.caption("Sube tus cursos, marca tus horas ocupadas, elige tus preferencias y obtén propuestas sin cruces. "
           "Nada se guarda: al cerrar la página se borra todo.")

tab_cursos, tab_inamov, tab_prefs, tab_result = st.tabs(
    ["1. Cursos", "2. Horas inamovibles", "3. Preferencias", "4. Propuestas"])

with tab_cursos:
    cursos.mostrar()

# Cursos sin errores (los que el motor puede usar)
listos, con_error = cursos.cursos_listos()

with tab_inamov:
    inamovibles.mostrar()

with tab_prefs:
    preferencias.mostrar(listos)

with tab_result:
    prefs = preferencias.leer(listos, inamovibles.leer())
    resultados.mostrar(listos, con_error, prefs)
