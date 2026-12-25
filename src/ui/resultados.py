"""Paso 5: propuestas con la grilla de colores y el PDF."""
from html import escape

import pandas as pd
import streamlit as st

from ..modelos import Curso
from ..motor import generar_propuestas
from . import estado
from . import estilo
from .estado import datos, guardar, k
from ..pdf import generar_pdf
from ..render import (CAMPOS, CAMPOS_POR_DEFECTO, MAX_CAMPOS, campos_validos, colores_por_curso,
                      grilla_html, leyenda_html, matriz)

ICONOS = {"cumple": "✅", "parcial": "⚠️", "sacrifica": "❌"}
ESTADOS = {"cumple": "Cumple", "parcial": "A medias", "sacrifica": "Sacrifica"}


def _tarjetas_preferencias(propuesta):
    """Tarjetas pequeñas: una por preferencia configurada, con ✅ ⚠️ ❌."""
    resumen = propuesta.resumen()
    if not resumen:
        st.caption(f"Sin preferencias configuradas: se ordenó por menos huecos "
                   f"({propuesta.evaluacion.huecos} h de huecos).")
        return
    tarjetas = "".join(
        f'<div class="pref-chip {e}"><div class="pc-cab">{ICONOS[e]} {escape(pref)}</div>'
        f'<div class="pc-estado">{ESTADOS[e]}</div><div class="pc-det">{escape(det)}</div></div>'
        for e, pref, det in resumen)
    st.markdown(f'<div class="pref-chips">{tarjetas}</div>', unsafe_allow_html=True)


def _mostrar_propuesta(n, propuesta, cursos: dict[str, Curso], inamovibles, campos, colores):
    creditos = sum(cursos[c].creditos for c in propuesta.filas)
    with st.container(border=True, key=f"propuesta_{n}"):
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        c1.markdown(f'<span class="prop-insignia">Propuesta {n}</span>'
                    f'<span class="prop-creditos">{creditos:g} créditos totales</span>'
                    f'<div class="prop-titulo">{escape(propuesta.titulo)}</div>', unsafe_allow_html=True)
        c2.markdown(f'<div class="prop-puntaje"><small>Puntaje</small><b>{propuesta.puntaje:.0f}</b>'
                    f'<span>/ 100</span></div>', unsafe_allow_html=True)
        _tarjetas_preferencias(propuesta)
        st.markdown('<div class="secc-titulo">Cursos en esta propuesta</div>', unsafe_allow_html=True)
        st.markdown(leyenda_html(propuesta.filas, cursos, colores, bool(inamovibles)), unsafe_allow_html=True)

    m = matriz(propuesta.filas, cursos, inamovibles, campos, colores)
    st.markdown(grilla_html(m), unsafe_allow_html=True)

    izq, der = st.columns([3, 1], vertical_alignment="top")
    with izq.expander("Ver detalle de secciones", icon=":material/table_view:"):
        filas = [{"Código": c, "Curso": cursos[c].nombre, "Sección": f.etiqueta, "Profesor": f.profesor,
                  "Horario": ", ".join(str(b) for b in f.bloques)} for c, f in propuesta.filas.items()]
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    der.download_button("Descargar esta (PDF)", icon=":material/download:", key=f"pdf_{n}", width="stretch",
                        data=generar_pdf([(n, propuesta)], cursos, inamovibles, campos, colores),
                        file_name=f"propuesta_{n}.pdf", mime="application/pdf")


def huella(cursos: list[Curso], prefs) -> str:
    """Resumen de los datos de entrada: si cambia, las propuestas quedan desactualizadas."""
    return repr((cursos, prefs))


def generar():
    """Ejecuta el motor con los datos guardados (se usa como callback de un botón)."""
    cursos, _ = estado.cursos_listos()
    prefs = estado.preferencias(cursos)
    datos()["resultado"] = (generar_propuestas(cursos, prefs), {c.codigo: c for c in cursos},
                            set(prefs.inamovibles), huella(cursos, prefs))


def _nueva_simulacion():
    from . import navegacion   # import aquí para evitar un ciclo (navegacion importa este módulo)
    navegacion.confirmar_reinicio()


def _boton_nueva():
    if st.button("Nueva simulación", icon=":material/refresh:", key="nueva_sim", width="stretch"):
        _nueva_simulacion()


def mostrar(cursos: list[Curso], con_error: list[str]):
    guardado = datos()["resultado"]
    vigente = (cursos and guardado is not None
               and guardado[3] == huella(cursos, estado.preferencias(cursos))
               and guardado[0].diagnostico is None)
    if vigente:
        resultado = guardado[0]
        descripcion = (f"Se encontraron <b>{resultado.total_validas}</b> combinaciones sin cruces. "
                       f"Estas son {len(resultado.propuestas)} propuestas variadas, ordenadas por puntaje.")
    else:
        descripcion = "Hasta 4 horarios sin cruces, ordenados por cuánto cumplen tus preferencias."
    estilo.titulo_paso(5, "calendar_month", "Propuestas", descripcion, extra=_boton_nueva)
    if con_error:
        st.warning("Estos cursos tienen errores y **no se incluyeron** (corrígelos en el paso 1): "
                   + ", ".join(con_error), icon=":material/warning:")
    if not cursos:
        st.info("Carga al menos un curso sin errores en el paso 1.")
        return

    if guardado is None or guardado[3] != huella(cursos, estado.preferencias(cursos)):
        # Nunca mostramos como vigentes propuestas calculadas con otros datos
        if guardado is not None:
            st.warning("Cambiaste cursos, horas inamovibles o preferencias. "
                       "Las propuestas anteriores ya no sirven.", icon=":material/sync_problem:")
        st.button("Generar propuestas", icon=":material/auto_awesome:", type="primary", key="generar_paso5",
                  on_click=generar)
        return
    resultado, por_codigo, inamovibles, _ = guardado

    st.caption(f"Se combinaron {len(cursos)} curso(s): " + ", ".join(f"{c.codigo} {c.nombre}" for c in cursos))
    if resultado.diagnostico is not None:
        st.error("**No hay ninguna combinación sin cruces.** Esto es lo que choca:", icon=":material/block:")
        st.markdown("\n".join(f"- {m}" if not m.startswith("   ") else f"    - {m.strip(' ·')}"
                              for m in resultado.diagnostico.mensajes()))
        st.info("Puedes quitar un curso, cambiar tus horas inamovibles o revisar si el OCR leyó bien.")
        return

    # Opciones de presentación (se aplican a la grilla y al PDF)
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    c1.multiselect(f"¿Qué mostrar en cada celda? (máximo {MAX_CAMPOS})", CAMPOS,
                   default=campos_validos(datos()["campos"]), max_selections=MAX_CAMPOS, key=k("campos"),
                   help="Si no eliges ninguno se muestra código - sección.",
                   on_change=guardar, args=(datos(), "campos", k("campos")))
    campos = campos_validos(datos()["campos"])
    colores = colores_por_curso(list(por_codigo))  # mismo color por curso en todas las propuestas
    numeradas = list(enumerate(resultado.propuestas, start=1))
    c2.download_button("Descargar todas (PDF)", icon=":material/picture_as_pdf:", type="primary", width="stretch",
                       data=generar_pdf(numeradas, por_codigo, inamovibles, campos, colores),
                       file_name="propuestas_horario.pdf", mime="application/pdf")

    # Una pestaña por propuesta
    pestanas = st.tabs([f"Propuesta {n} · {p.puntaje:.0f} pts" for n, p in numeradas])
    for pestana, (n, propuesta) in zip(pestanas, numeradas):
        with pestana:
            _mostrar_propuesta(n, propuesta, por_codigo, inamovibles, campos, colores)
