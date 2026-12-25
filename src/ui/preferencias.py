"""Paso 3: preferencias blandas (profesores, turno, orden y virtualidad), en tarjetas."""
import streamlit as st

from ..modelos import DIAS, Curso
from . import estilo
from .estado import datos, guardar, k

# (clave, nombre, descripción, ícono)
ORDEN = [
    ("ordenado", "Ordenado (sin huecos)", "Clases seguidas en cada día, sin horas libres entre ellas.", "view_agenda"),
    ("regular", "Regular (algunos huecos)", "Acepta alguna hora libre para descansar o almorzar.", "calendar_view_day"),
    ("flexible", "Flexible (me da igual)", "No importan los huecos si así mejoran profesores o turno.", "dashboard"),
]
TURNOS = [
    ("manana", "Mañana", "7:00 – 11:00", "wb_twilight"),
    ("tarde", "Tarde", "11:00 – 18:00", "light_mode"),
    ("noche", "Noche", "18:00 – 22:00", "dark_mode"),
]


def _cabecera(icono: str, titulo: str, ayuda: str):
    st.markdown(f'<div class="pref-titulo">{estilo.icono_html(icono)} {titulo}</div>'
                f'<div class="pref-ayuda">{ayuda}</div>', unsafe_allow_html=True)


# --- Callbacks de las tarjetas ---------------------------------------------------
def _alternar_turno(turno: str | None):
    """Marca/desmarca un turno. None = «Sin preferencia», que desmarca todos."""
    p = datos()["preferencias"]
    if turno is None:
        p["turnos"] = []
    elif turno in p["turnos"]:
        p["turnos"] = [t for t in p["turnos"] if t != turno]
    else:
        p["turnos"] = [t for t, *_ in TURNOS if t in p["turnos"] or t == turno]


def _elegir_orden(orden: str):
    datos()["preferencias"]["orden"] = orden


def _guardar_virtualidad(clave: str):
    datos()["preferencias"]["virtualidad"] = "menos" if st.session_state[clave] else "regular"


# --- Tarjetas ----------------------------------------------------------------------
def _profesores(cursos: list[Curso]):
    p = datos()["preferencias"]
    _cabecera("person_check", "Profesores preferidos",
              "Elige, en cada curso, los profesores con los que prefieres llevarlo.")
    if not cursos:
        st.info("Primero carga tus cursos (sin errores) en el paso 1.")
    for c in cursos:
        apellidos = sorted({s.profesor for s in c.secciones if s.profesor})
        titulo = f"{c.codigo} · {c.nombre}"
        if len(apellidos) <= 1:
            st.caption(f"**{titulo}**: " + (f"solo lo dicta {apellidos[0]}." if apellidos else "sin profesores."))
            continue
        clave = k(f"pref_prof_{c.codigo}")
        elegidos = [a for a in p["profesores"].get(c.codigo, []) if a in apellidos]
        st.multiselect(titulo, apellidos, default=elegidos, key=clave, placeholder="Sin preferencia",
                       on_change=guardar, args=(p["profesores"], c.codigo, clave, list))


def _turno():
    p = datos()["preferencias"]
    _cabecera("schedule", "Turno preferido", "Puedes elegir más de uno. Las horas fuera del turno restan puntos.")
    opciones = TURNOS + [(None, "Sin preferencia", "", "tune")]
    for fila in (opciones[:2], opciones[2:]):
        for col, (clave, nombre, horas, icono) in zip(st.columns(2), fila):
            elegido = (clave in p["turnos"]) if clave else not p["turnos"]
            col.button(f"**{nombre}**" + (f" · {horas}" if horas else ""), icon=f":material/{'check_circle' if elegido else icono}:",
                       key=f"turno_{clave or 'ninguno'}", type="primary" if elegido else "secondary",
                       width="stretch", on_click=_alternar_turno, args=(clave,))


def _orden():
    p = datos()["preferencias"]
    _cabecera("layers", "Nivel de orden", "Cuánto te importan las horas libres entre clases de un mismo día.")
    for clave, nombre, descripcion, icono in ORDEN:
        elegido = p["orden"] == clave
        # Nombre y descripción dentro del mismo botón-tarjeta
        st.button(f"**{nombre}**  \n{descripcion}",
                  icon=f":material/{'radio_button_checked' if elegido else 'radio_button_unchecked'}:",
                  key=f"orden_btn_{clave}", type="primary" if elegido else "secondary", width="stretch",
                  on_click=_elegir_orden, args=(clave,))
    if p["orden"] == "ordenado":
        st.info("«Ordenado» también puede reducir los días que vas a la universidad.", icon=":material/info:")


def _virtualidad():
    p = datos()["preferencias"]
    _cabecera("laptop", "Virtualidad", "Si un día tienes clases virtuales, prefiere no llevar cursos ese día.")
    clave = k("pref_virt")
    st.checkbox("Prefiero menos virtualidad", value=p["virtualidad"] == "menos", key=clave,
                on_change=_guardar_virtualidad, args=(clave,))
    if p["virtualidad"] == "menos":
        st.selectbox("¿Cuál es tu día virtual?", DIAS[:5], index=p["dia_virtual"], key=k("pref_dia"),
                     help="Un curso con cualquier clase ese día cuenta como virtual.",
                     on_change=guardar, args=(p, "dia_virtual", k("pref_dia"), DIAS.index))


def mostrar(cursos: list[Curso]):
    estilo.titulo_paso(3, "tune", "Preferencias",
                       "Todas son opcionales: solo suman puntos, nunca descartan un horario.")
    izq, der = st.columns(2)
    with izq:
        with st.container(border=True, key="pref_profesores"):
            _profesores(cursos)
        with st.container(border=True, key="pref_orden"):
            _orden()
    with der:
        with st.container(border=True, key="pref_turno"):
            _turno()
        with st.container(border=True, key="pref_virtualidad"):
            _virtualidad()
