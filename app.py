"""Punto de entrada de la app. Ejecutar con:  streamlit run app.py"""
import streamlit as st

from src.ui import cursos, estado, estilo, inamovibles, navegacion, preferencias, prioridades, resultados

st.set_page_config(page_title="Simulador de Horarios", page_icon="📅", layout="wide")
estado.iniciar()
estilo.aplicar()

estilo.encabezado(navegacion.confirmar_reinicio)

navegacion.barra()

# --- Paso actual ---
paso = estado.datos()["paso"]
listos, con_error = estado.cursos_listos()
if paso == 1:
    cursos.mostrar()
elif paso == 2:
    inamovibles.mostrar()
elif paso == 3:
    preferencias.mostrar(listos)
elif paso == 4:
    prioridades.mostrar(listos)
else:
    resultados.mostrar(listos, con_error)

navegacion.botones()
