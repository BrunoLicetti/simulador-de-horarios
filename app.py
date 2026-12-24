"""Punto de entrada de la app. Ejecutar con:  streamlit run app.py"""
import streamlit as st

from src.ui import cursos, estado, inamovibles, navegacion, preferencias, prioridades, resultados

st.set_page_config(page_title="Simulador de Horarios", page_icon="📅", layout="wide")
estado.iniciar()

# --- Encabezado ---
izq, der = st.columns([5, 1])
izq.title("📅 Simulador de Horarios de Matrícula")
izq.caption("Sube tus cursos, marca tus horas ocupadas, elige tus preferencias y obtén propuestas sin cruces. "
            "Nada se guarda: al cerrar la página se borra todo.")
if der.button("↺ Reiniciar", key="reiniciar", width="stretch"):
    navegacion.confirmar_reinicio()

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
