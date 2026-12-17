"""Pestaña 4: generar propuestas y mostrarlas con la grilla de colores y el PDF."""
import pandas as pd
import streamlit as st

from ..modelos import Curso
from ..motor import generar_propuestas
from ..pdf import generar_pdf
from ..render import (CAMPOS, CAMPOS_POR_DEFECTO, MAX_CAMPOS, campos_validos, colores_por_curso,
                      grilla_html, leyenda_html, matriz)

ICONOS = {"cumple": "✅", "parcial": "⚠️", "sacrifica": "❌"}


def _mostrar_propuesta(n, propuesta, cursos: dict[str, Curso], inamovibles, campos, colores):
    with st.container(border=True):
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"### Propuesta {n} · {propuesta.titulo}")
        c2.metric("Puntaje", f"{propuesta.puntaje:.0f} / 100")
        resumen = propuesta.resumen()
        if resumen:
            for estado, pref, detalle in resumen:
                st.markdown(f"{ICONOS[estado]} **{pref}:** {detalle}")
        else:
            st.caption(f"Sin preferencias configuradas: se ordenó por menos huecos "
                       f"({propuesta.evaluacion.huecos} h de huecos).")

        m = matriz(propuesta.filas, cursos, inamovibles, campos, colores)
        st.markdown(grilla_html(m), unsafe_allow_html=True)
        st.markdown(leyenda_html(propuesta.filas, cursos, colores, bool(inamovibles)), unsafe_allow_html=True)

        with st.expander("Ver detalle de secciones"):
            filas = [{"Código": c, "Curso": cursos[c].nombre, "Sección": f.etiqueta, "Profesor": f.profesor,
                      "Horario": ", ".join(str(b) for b in f.bloques)} for c, f in propuesta.filas.items()]
            st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True)

        st.download_button("📄 Descargar PDF", key=f"pdf_{n}",
                           data=generar_pdf([(n, propuesta)], cursos, inamovibles, campos, colores),
                           file_name=f"propuesta_{n}.pdf", mime="application/pdf")


def mostrar(cursos: list[Curso], con_error: list[str], prefs):
    st.subheader("4. Propuestas")
    if con_error:
        st.warning("Estos cursos tienen errores y **no se incluirán** hasta corregirlos (pestaña 1): "
                   + ", ".join(con_error))
    if not cursos:
        st.info("Carga al menos un curso sin errores en la pestaña 1.")
        return

    st.write(f"Se combinarán **{len(cursos)} curso(s)**: " + ", ".join(f"{c.codigo} {c.nombre}" for c in cursos))
    # "Huella" de los datos de entrada: si cambian, el resultado mostrado queda desactualizado
    huella = repr((cursos, prefs))
    if st.button("🚀 Generar propuestas", type="primary"):
        with st.spinner("Buscando combinaciones…"):
            st.session_state.resultado = (generar_propuestas(cursos, prefs), {c.codigo: c for c in cursos},
                                          set(prefs.inamovibles), huella)

    if st.session_state.resultado is None:
        return
    resultado, por_codigo, inamovibles, huella_resultado = st.session_state.resultado
    if huella_resultado != huella:
        st.warning("Cambiaste cursos, horas inamovibles o preferencias desde la última vez. "
                   "Pulsa **Generar propuestas** para actualizar.", icon="🔄")
    if resultado.diagnostico is not None:
        st.error("**No hay ninguna combinación sin cruces.** Esto es lo que choca:")
        st.markdown("\n".join(f"- {m}" if not m.startswith("   ") else f"    - {m.strip(' ·')}"
                              for m in resultado.diagnostico.mensajes()))
        st.info("Puedes quitar un curso, cambiar tus horas inamovibles o revisar si el OCR leyó bien.")
        return
    st.success(f"Se encontraron **{resultado.total_validas}** combinaciones sin cruces. "
               f"Estas son {len(resultado.propuestas)} propuestas variadas:")

    # Opciones de presentación (se aplican a la grilla y al PDF)
    c1, c2 = st.columns([3, 1])
    campos = campos_validos(c1.multiselect(
        f"¿Qué mostrar en cada celda? (máximo {MAX_CAMPOS})", CAMPOS, default=CAMPOS_POR_DEFECTO,
        max_selections=MAX_CAMPOS, key="campos_etiqueta",
        help="Si no eliges ninguno se muestra código - sección."))
    colores = colores_por_curso(list(por_codigo))  # mismo color por curso en todas las propuestas
    numeradas = list(enumerate(resultado.propuestas, start=1))
    c2.download_button("📄 Descargar todas (PDF)", type="primary",
                       data=generar_pdf(numeradas, por_codigo, inamovibles, campos, colores),
                       file_name="propuestas_horario.pdf", mime="application/pdf")

    for n, propuesta in numeradas:
        _mostrar_propuesta(n, propuesta, por_codigo, inamovibles, campos, colores)
