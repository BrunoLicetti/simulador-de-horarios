"""Paso 2: horas inamovibles (prácticas, trabajo, deporte, almuerzo...).

Las horas viven en datos()["inamovibles"]["horas"]. La grilla se vuelve a crear (clave con
versión nueva) cuando Python cambia las horas: atajo, «Limpiar todo» o al cambiar de paso.
"""
import streamlit as st

from ..modelos import DIAS_LARGOS, HORA_MAX, HORA_MIN
from . import estilo
from .estado import datos, k
from .grilla_horas import grilla_horas


def _ina() -> dict:
    return datos()["inamovibles"]


def consolidar():
    """Renueva la grilla para que se vuelva a dibujar con las horas guardadas."""
    _ina()["version"] += 1


def _clave_interruptor() -> str:
    # Lleva la versión: cuando Python cambia el valor, se crea un interruptor nuevo
    # (si no, el navegador conservaría y reenviaría el valor viejo).
    return k(f"ina_activas_v{_ina()['version']}")


def _guardar_activas(clave: str):
    _ina()["activas"] = bool(st.session_state[clave])
    consolidar()


def _encender():
    """Activa las horas y renueva el interruptor, para que se vea encendido."""
    _ina()["activas"] = True
    consolidar()


def _bloquear():
    """Atajo: marca los días y el rango de horas elegidos (se suman a los ya marcados)."""
    dias = st.session_state[k("atajo_dias")]
    ini, fin = st.session_state[k("atajo_ini")], st.session_state[k("atajo_fin")]
    ina = _ina()
    ina["horas"] = set(ina["horas"]) | {(DIAS_LARGOS.index(d), h) for d in dias for h in range(ini, fin)}
    _encender()


def _limpiar():
    _ina()["horas"] = set()
    consolidar()


def _interruptor():
    clave = _clave_interruptor()
    st.toggle("Horas activas", value=_ina()["activas"], key=clave, on_change=_guardar_activas, args=(clave,),
              help="Apagado: las horas se guardan, pero no se aplican a las propuestas.")


def _atajo():
    with st.container(key="atajo"):
        st.markdown("**:material/bolt: Atajo:** bloquea un rango de horas en varios días a la vez "
                    "(almuerzo, noches, prácticas…).")
        c1, c2, c3, c4 = st.columns([4, 1.3, 1.3, 1.6], vertical_alignment="bottom")
        c1.multiselect("Días", DIAS_LARGOS, default=DIAS_LARGOS, key=k("atajo_dias"))
        horas = list(range(HORA_MIN, HORA_MAX + 1))
        ini = c2.selectbox("Desde", horas[:-1], index=horas.index(13), key=k("atajo_ini"),
                           format_func=lambda h: f"{h}:00")
        c3.selectbox("Hasta", [h for h in horas if h > ini], index=0, key=k("atajo_fin"),
                     format_func=lambda h: f"{h}:00")
        c4.button("Bloquear", icon=":material/lock:", key="bloquear", type="primary", width="stretch",
                  on_click=_bloquear, disabled=not st.session_state.get(k("atajo_dias")))


def mostrar():
    ina = _ina()
    estilo.titulo_paso(2, "lock", "Horas inamovibles",
                       "Marca las horas que <b>ya tienes ocupadas</b> (prácticas, trabajo, deporte, almuerzo…). "
                       "Ningún curso se pondrá en esas horas.", extra=_interruptor)
    if not ina["activas"] and ina["horas"]:
        st.info(f"Las horas inamovibles están apagadas: tus {len(ina['horas'])} hora(s) marcadas se guardan, "
                "pero **no se aplicarán**. Enciende el interruptor para usarlas.", icon=":material/toggle_off:")

    _atajo()

    n = len(ina["horas"])
    with st.container(key="barra_grilla"):
        c1, c2, c3 = st.columns([5, 2, 1.4], vertical_alignment="center")
        c1.markdown("Haz clic y arrastra para marcar o borrar. En el celular: toca una celda, "
                    "o mantén presionado y arrastra.")
        c2.markdown(f'<div class="contador">{n} hora(s) bloqueada(s)</div>', unsafe_allow_html=True)
        with c3.container(key="limpiar"):
            st.button("Limpiar todo", icon=":material/delete:", key="limpiar_btn", width="stretch",
                      on_click=_limpiar, disabled=not n)

    nuevas = grilla_horas(ina["horas"], key=f"ina_grilla_v{ina['version']}_{datos()['sesion']}",
                          apagada=bool(ina["horas"]) and not ina["activas"])
    if nuevas != ina["horas"]:
        # La primera vez que se marca algo, se encienden solas
        primera_vez = not ina["horas"] and nuevas
        ina["horas"] = nuevas
        if primera_vez:
            _encender()
        st.rerun()  # para actualizar el contador y el interruptor
