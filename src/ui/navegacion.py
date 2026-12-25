"""Navegación por pasos: barra de progreso, botones Atrás/Continuar y Reiniciar."""
import streamlit as st

from . import estado, inamovibles, resultados
from .estado import datos

# (título, descripción, ícono Material)
PASOS = [
    ("Cursos", "Capturas y secciones", "upload"),
    ("Horas inamovibles", "Lo que ya tienes ocupado", "lock"),
    ("Preferencias", "Profesores, orden y turno", "tune"),
    ("Prioridades", "Qué importa más", "low_priority"),
    ("Propuestas", "Tus horarios", "calendar_month"),
]


def motivo_bloqueo_paso1() -> str | None:
    """Por qué no se puede salir del paso 1, o None si se puede."""
    if not datos()["cursos"]:
        return "Sube al menos una captura o añade un curso a mano para continuar."
    listos, con_error = estado.cursos_listos()
    if not listos:
        return ("Ningún curso está listo: corrige los errores marcados en rojo en "
                + ", ".join(con_error) + ".")
    return None


def ir_a(paso: int):
    """Cambia de paso. Al salir del paso 1, guarda las ediciones de las tablas."""
    d = datos()
    if d["paso"] == 1 and paso != 1:
        estado.consolidar_tablas()
    if d["paso"] == 2 and paso != 2:
        inamovibles.consolidar()
    d["paso"] = paso
    d["max_visitado"] = max(d["max_visitado"], paso)


def generar_y_ver():
    resultados.generar()
    ir_a(5)


def barra():
    """Barra de pasos: activo, completado (✓) o pendiente. Solo se puede ir a pasos visitados."""
    d = datos()
    bloqueo = motivo_bloqueo_paso1()
    with st.container(key="barra_pasos"):
        columnas = st.columns(len(PASOS))
    for n, ((titulo, _desc, icono), col) in enumerate(zip(PASOS, columnas), start=1):
        # Actual: su ícono resaltado; visitado: check verde; pendiente: gris y deshabilitado
        if n != d["paso"] and n <= d["max_visitado"]:
            icono = "check_circle"
        deshabilitado = n > d["max_visitado"] or (n > 1 and bloqueo is not None)
        col.button(f"{n}. {titulo}", icon=f":material/{icono}:", key=f"barra_{n}", width="stretch",
                   type="primary" if n == d["paso"] else "secondary",
                   disabled=deshabilitado and n != d["paso"], on_click=ir_a, args=(n,))


def botones():
    """Atrás / Continuar al pie del paso."""
    d = datos()
    paso = d["paso"]
    st.divider()
    izq, centro, der = st.columns([1, 2, 1], vertical_alignment="center")
    if paso > 1:
        izq.button("Atrás", icon=":material/arrow_back:", key="atras",
                   on_click=ir_a, args=(paso - 1,), width="stretch")
    if paso == 1:
        bloqueo = motivo_bloqueo_paso1()
        if bloqueo:
            centro.info(bloqueo)
        else:
            n = len(estado.cursos_listos()[0])
            izq.markdown(f"Total: **{n} curso(s)** listos para la simulación.")
        der.button("Continuar →", key="continuar", type="primary", disabled=bloqueo is not None,
                   on_click=ir_a, args=(2,), width="stretch")
    elif paso in (2, 3):
        der.button("Continuar →", key="continuar", type="primary",
                   on_click=ir_a, args=(paso + 1,), width="stretch")
    elif paso == 4:
        der.button("Generar propuestas", icon=":material/auto_awesome:", key="continuar", type="primary",
                   on_click=generar_y_ver, width="stretch")


@st.dialog("¿Reiniciar todo?")
def confirmar_reinicio():
    st.write("Se borrarán **todos** tus cursos, capturas, horas inamovibles, preferencias y propuestas. "
             "No se puede deshacer.")
    c1, c2 = st.columns(2)
    if c1.button("Sí, borrar todo", type="primary", key="reiniciar_si", width="stretch"):
        estado.reiniciar()
        st.rerun()
    if c2.button("Cancelar", key="reiniciar_no", width="stretch"):
        st.rerun()
