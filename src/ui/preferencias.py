"""Pestaña 3: preferencias blandas y su orden de prioridad (arrastrando)."""
import streamlit as st
from streamlit_sortables import sort_items

from ..modelos import DIAS, Curso, Preferencias
from ..motor import PREFERENCIAS, preferencias_activas

ORDEN = {"Ordenado (sin huecos)": "ordenado", "Regular (algunos huecos)": "regular",
         "Flexible (me da igual)": "flexible"}
TURNOS = {"Mañana (7-11)": "manana", "Tarde (11-18)": "tarde", "Noche (18-22)": "noche"}


def mostrar(cursos: list[Curso]):
    st.subheader("3. Preferencias")
    st.caption("Todas son opcionales: solo suman puntos, nunca descartan un horario.")

    # --- Profesores preferidos ---
    with st.container(border=True):
        st.markdown("**👩‍🏫 Profesores preferidos** (por curso, apellidos separados por coma)")
        if not cursos:
            st.info("Primero carga tus cursos (sin errores) en la pestaña 1.")
        for c in cursos:
            apellidos = sorted({s.profesor for s in c.secciones if s.profesor})
            st.text_input(f"{c.codigo} · {c.nombre}", key=f"pref_prof_{c.codigo}",
                          placeholder="p. ej. " + ", ".join(apellidos[:2]) if apellidos else "",
                          help="Profesores en la captura: " + ", ".join(apellidos))

    # --- Orden ---
    with st.container(border=True):
        st.markdown("**🧩 Nivel de orden** (horas libres entre clases en un mismo día)")
        orden = st.radio("Orden", list(ORDEN), index=1, key="pref_orden", horizontal=True,
                         label_visibility="collapsed")
        if ORDEN[orden] == "ordenado":
            st.info("Esto puede reducir los días que vas a la universidad.")

    # --- Virtualidad ---
    with st.container(border=True):
        st.markdown("**💻 Virtualidad**")
        virt = st.radio("Virtualidad", ["Regular", "Menos virtualidad"], key="pref_virt", horizontal=True,
                        label_visibility="collapsed")
        if virt == "Menos virtualidad":
            st.selectbox("¿Cuál es tu día virtual?", DIAS[:5], key="pref_dia_virtual",
                         help="Un curso con cualquier clase ese día cuenta como virtual.")

    # --- Turno ---
    with st.container(border=True):
        st.markdown("**🕐 Turno**")
        st.multiselect("Turnos preferidos", list(TURNOS), key="pref_turnos",
                       placeholder="Sin preferencia", label_visibility="collapsed")

    # --- Prioridad ---
    prefs = leer(cursos, con_prioridad=False)
    activas = preferencias_activas(cursos, prefs)
    with st.container(border=True):
        st.markdown("**🏆 Prioridad** — arrastra para ordenar (arriba = más importante)")
        if len(activas) < 2:
            st.caption("Configura al menos dos preferencias para ordenarlas." if not activas
                       else f"Solo hay una preferencia configurada: {PREFERENCIAS[activas[0]]}.")
            st.session_state.prioridad = activas
        else:
            nombres = [PREFERENCIAS[p] for p in activas]
            # La clave cambia si cambian las preferencias activas, así la lista se reinicia
            ordenados = sort_items(nombres, direction="vertical", key="prio_" + "_".join(activas))
            inverso = {v: k for k, v in PREFERENCIAS.items()}
            st.session_state.prioridad = [inverso[n] for n in ordenados]
            pesos = len(ordenados)
            st.caption(" · ".join(f"{i + 1}.º {n} (peso {pesos - i})" for i, n in enumerate(ordenados)))


def leer(cursos: list[Curso], inamovibles=frozenset(), con_prioridad: bool = True) -> Preferencias:
    """Arma el objeto Preferencias con lo que hay en pantalla."""
    ss = st.session_state
    profesores = {}
    for c in cursos:
        texto = ss.get(f"pref_prof_{c.codigo}", "")
        apellidos = [a.strip() for a in texto.split(",") if a.strip()]
        if apellidos:
            profesores[c.codigo] = apellidos
    menos = ss.get("pref_virt") == "Menos virtualidad"
    return Preferencias(
        inamovibles=set(inamovibles),
        profesores_preferidos=profesores,
        orden=ORDEN[ss.get("pref_orden", "Regular (algunos huecos)")],
        virtualidad="menos" if menos else "regular",
        dia_virtual=DIAS.index(ss.get("pref_dia_virtual", "LUN")) if menos else None,
        turnos={TURNOS[t] for t in ss.get("pref_turnos", [])},
        prioridad=list(ss.get("prioridad", [])) if con_prioridad else [],
    )
