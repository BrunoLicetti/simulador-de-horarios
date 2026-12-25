"""Estilo visual: CSS propio y piezas reutilizables (tarjeta de título del paso).

Regla: el CSS solo apunta a clases `st-key-…` (contenedores y botones con `key=`)
y a atributos `data-testid`, nunca a clases internas `st-emotion-cache-…`, que cambian
con cada versión de Streamlit.
"""
from html import escape

import streamlit as st

INDIGO = "#4F46E5"

CSS = """
<style>
/* --- Tarjetas generales --- */
.st-key-encabezado, .st-key-barra_pasos, .st-key-titulo_paso {
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 1rem;
  padding: 1rem 1.25rem; box-shadow: 0 1px 2px rgba(15,23,42,.04);
}
.block-container { padding-top: 2rem; max-width: 1200px; }

/* --- Encabezado --- */
.enc-titulo { font-weight: 800; font-size: 1.05rem; letter-spacing: .02em; color: #0F172A;
  text-transform: uppercase; margin: 0; line-height: 1.3; }
.enc-sub { color: #64748B; font-size: .85rem; margin: 0; }
.icono-cuadro { display: inline-flex; align-items: center; justify-content: center;
  width: 2.75rem; height: 2.75rem; border-radius: .75rem; background: #4F46E5; color: #FFF; }
.icono { font-family: "Material Symbols Rounded"; font-weight: normal; font-style: normal;
  font-size: 1.5rem; line-height: 1; letter-spacing: normal; white-space: nowrap;
  font-feature-settings: "liga"; -webkit-font-smoothing: antialiased; color: #FFF; }

/* --- Barra de pasos --- */
.st-key-barra_pasos button { border: none; background: transparent; justify-content: flex-start;
  min-height: 3rem; font-weight: 600; color: #334155; }
.st-key-barra_pasos button[data-testid="stBaseButton-primary"] { background: #EEF2FF; color: #4338CA; }
.st-key-barra_pasos button[data-testid="stBaseButton-secondary"]:not(:disabled) { color: #059669; }
.st-key-barra_pasos button[data-testid="stBaseButton-secondary"]:not(:disabled):hover { background: #F1F5F9; }
.st-key-barra_pasos button:disabled { color: #94A3B8; background: transparent; }

/* --- Tarjeta de título del paso --- */
.tp-etiqueta { color: #64748B; font-size: .72rem; font-weight: 700; letter-spacing: .08em;
  text-transform: uppercase; margin: 0; }
.tp-titulo { font-size: 1.35rem; font-weight: 700; color: #0F172A; margin: .1rem 0 .2rem 0; }
.tp-desc { color: #475569; font-size: .9rem; margin: 0; }

/* --- Paso 1: zona de carga --- */
.st-key-zona_carga [data-testid="stFileUploaderDropzone"] {
  border: 2px dashed #CBD5E1; background: #FFFFFF; border-radius: 1rem; padding: 2.25rem 1rem;
}
.st-key-zona_carga [data-testid="stFileUploaderDropzone"]:hover { border-color: #4F46E5; background: #F5F7FF; }

/* --- Paso 1: tarjetas de curso --- */
.curso-cod { display: inline-block; background: #F1F5F9; color: #0F172A; font-weight: 700;
  font-size: .8rem; padding: .1rem .5rem; border-radius: .4rem; margin-right: .4rem; }
.curso-crd { color: #64748B; font-size: .8rem; }
.curso-nom { font-weight: 700; font-size: 1.05rem; color: #0F172A; margin: .25rem 0 .5rem 0; }
.secc-titulo { color: #64748B; font-size: .72rem; font-weight: 700; letter-spacing: .06em;
  text-transform: uppercase; margin: .25rem 0 .35rem 0; }
.secc-grilla { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: .5rem; }
.secc { background: #F8FAFC; border: 1px solid #EEF2F7; border-radius: .6rem; padding: .45rem .65rem;
  margin-bottom: 0; }
.secc-cab { display: flex; justify-content: space-between; font-size: .85rem; }
.secc-cab b { color: #0F172A; } .secc-cab span { color: #4F46E5; }
.pastilla { display: inline-block; font-family: ui-monospace, monospace; font-size: .75rem;
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: .4rem; padding: .05rem .4rem;
  margin: .25rem .25rem 0 0; color: #334155; }
.lista-titulo { border-left: 4px solid #4F46E5; padding-left: .6rem; font-weight: 700;
  text-transform: uppercase; font-size: .85rem; letter-spacing: .04em; color: #0F172A; margin: 0; }
.lista-sub { color: #64748B; font-size: .85rem; margin: 0 0 0 .85rem; }

/* --- Celular: barra de pasos en una fila, solo íconos --- */
@media (max-width: 640px) {
  .st-key-barra_pasos { padding: .4rem; }
  .st-key-barra_pasos [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .25rem !important; }
  .st-key-barra_pasos [data-testid="stColumn"] { min-width: 0 !important; width: auto !important; flex: 1 1 0 !important; }
  .st-key-barra_pasos button { justify-content: center; min-height: 2.5rem; padding: 0; }
  .st-key-barra_pasos button [data-testid="stMarkdownContainer"] { display: none; }
}

/* --- Paso 2 --- */
.st-key-atajo, .st-key-barra_grilla { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:1rem;
  padding:.75rem 1rem; }
.contador { color:#BE123C; font-weight:700; font-size:.85rem; text-align:right; }
.st-key-limpiar button { color:#BE123C; border-color:#FECDD3; }

/* --- Paso 3: tarjetas de preferencias --- */
.pref-titulo { font-weight:700; font-size:1.05rem; color:#0F172A; display:flex; align-items:center; gap:.4rem; }
.pref-titulo .icono { color:#4F46E5; font-size:1.35rem; }
.pref-ayuda { color:#64748B; font-size:.85rem; margin:.15rem 0 .6rem 0; }
.st-key-pref_turno button, [class*="st-key-orden_btn_"] button { justify-content:flex-start; min-height:3rem;
  background:#FFFFFF; color:#334155; border:1px solid #E2E8F0; }
.st-key-pref_turno button[data-testid="stBaseButton-primary"],
[class*="st-key-orden_btn_"] button[data-testid="stBaseButton-primary"] {
  background:#EEF2FF; color:#3730A3; border:1.5px solid #4F46E5; }
.st-key-pref_turno button > div, [class*="st-key-orden_btn_"] button > div { justify-content:flex-start; }
.st-key-pref_turno button p, [class*="st-key-orden_btn_"] button p { text-align:left; }
[class*="st-key-orden_btn_"] button { padding:.6rem .9rem; }
[class*="st-key-orden_btn_"] button p { line-height:1.35; }

/* --- Paso 5: propuestas --- */
.prop-insignia { background:#D1FAE5; color:#065F46; border:1px solid #A7F3D0; border-radius:999px;
  font-weight:700; font-size:.75rem; padding:.1rem .6rem; margin-right:.5rem; }
.prop-creditos { font-family:ui-monospace, monospace; color:#475569; font-size:.8rem; }
.prop-titulo { font-weight:700; font-size:1.25rem; color:#0F172A; margin-top:.3rem; }
.prop-puntaje { text-align:right; line-height:1.1; }
.prop-puntaje small { display:block; color:#64748B; font-size:.75rem; }
.prop-puntaje b { font-size:2rem; color:#4F46E5; } .prop-puntaje span { color:#94A3B8; margin-left:.2rem; }
.pref-chips { display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:.5rem; margin:.6rem 0 .8rem 0; }
.pref-chip { border:1px solid #E2E8F0; border-radius:.75rem; padding:.55rem .7rem; background:#F8FAFC; }
.pref-chip.cumple { background:#F0FDF4; border-color:#BBF7D0; }
.pref-chip.parcial { background:#FFFBEB; border-color:#FDE68A; }
.pref-chip.sacrifica { background:#FEF2F2; border-color:#FECACA; }
.pc-cab { font-size:.82rem; color:#334155; font-weight:600; }
.pc-estado { font-weight:700; font-size:1rem; color:#0F172A; }
.pc-det { font-size:.75rem; color:#64748B; }
[data-testid="stTabs"] button[role="tab"] { font-weight:600; }
[class*="st-key-propuesta_"] { background:#FFFFFF; }
</style>
"""


def icono_html(nombre: str) -> str:
    """Ícono Material (la fuente ya la carga Streamlit) para usar dentro de HTML propio."""
    return f'<span class="icono">{nombre}</span>'


def aplicar():
    """Inyecta el CSS de la app (una vez por ejecución)."""
    st.html(CSS)


def encabezado(on_reiniciar):
    with st.container(key="encabezado"):
        c_ic, c_tx, c_bt = st.columns([0.6, 8, 1.6], vertical_alignment="center")
        c_ic.markdown(f'<div class="icono-cuadro">{icono_html("calendar_month")}</div>', unsafe_allow_html=True)
        c_tx.markdown('<div class="enc-titulo">Simulador de Horarios de Matrícula</div>'
                      '<div class="enc-sub">Arma tu horario sin cruces a partir de las capturas del '
                      'Generador de Horarios. Nada se guarda: al cerrar la página se borra todo.</div>',
                      unsafe_allow_html=True)
        if c_bt.button("Reiniciar", icon=":material/refresh:", key="reiniciar", width="stretch"):
            on_reiniciar()


def titulo_paso(n: int, icono: str, titulo: str, descripcion: str, extra=None):
    """Tarjeta blanca con ícono, «Paso n de 5», título y una frase de ayuda.

    `extra`: función opcional que dibuja algo a la derecha (p. ej. un interruptor).
    """
    with st.container(key="titulo_paso"):
        if extra:
            c_ic, c_tx, c_ex = st.columns([0.6, 6.9, 2.5], vertical_alignment="center")
            with c_ex:
                extra()
        else:
            c_ic, c_tx = st.columns([0.6, 9.4], vertical_alignment="center")
        c_ic.markdown(f'<div class="icono-cuadro">{icono_html(icono)}</div>', unsafe_allow_html=True)
        c_tx.markdown(f'<div class="tp-etiqueta">Paso {n} de 5</div><div class="tp-titulo">{escape(titulo)}</div>'
                      f'<div class="tp-desc">{descripcion}</div>', unsafe_allow_html=True)
