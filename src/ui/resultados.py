"""Pestaña 4: generar propuestas y mostrarlas (versión provisional de la grilla)."""
import pandas as pd
import streamlit as st

from ..modelos import DIAS, DIAS_LARGOS, HORA_MAX, HORA_MIN, Curso
from ..motor import generar_propuestas

ICONOS = {"cumple": "✅", "parcial": "⚠️", "sacrifica": "❌"}


def _grilla(propuesta, inamovibles) -> pd.DataFrame:
    """Grilla provisional: filas 7-8 ... 21-22, columnas LUNES ... SÁBADO."""
    franjas = [f"{h}-{h + 1}" for h in range(HORA_MIN, HORA_MAX)]
    grilla = pd.DataFrame("", index=franjas, columns=DIAS_LARGOS)
    for d, h in inamovibles:
        grilla.iloc[h - HORA_MIN, d] = "▒ ocupado"
    for codigo, fila in propuesta.filas.items():
        for d, h in fila.horas():
            grilla.iloc[h - HORA_MIN, d] = f"{codigo} - {fila.etiqueta}"
    return grilla


def _mostrar_propuesta(n, propuesta, cursos: dict[str, Curso], inamovibles):
    with st.container(border=True):
        st.markdown(f"### Propuesta {n} · {propuesta.titulo}")
        st.metric("Puntaje", f"{propuesta.puntaje:.0f} / 100")
        resumen = propuesta.resumen()
        if resumen:
            for estado, pref, detalle in resumen:
                st.markdown(f"{ICONOS[estado]} **{pref}:** {detalle}")
        else:
            st.caption(f"Sin preferencias configuradas: se ordenó por menos huecos "
                       f"({propuesta.evaluacion.huecos} h de huecos).")
        filas = []
        for codigo, fila in propuesta.filas.items():
            filas.append({"Código": codigo, "Curso": cursos[codigo].nombre, "Sección": fila.etiqueta,
                          "Profesor": fila.profesor, "Horario": ", ".join(str(b) for b in fila.bloques)})
        st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True)
        st.dataframe(_grilla(propuesta, inamovibles), use_container_width=True,
                     height=36 * (HORA_MAX - HORA_MIN + 1) + 3)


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
    for n, propuesta in enumerate(resultado.propuestas, start=1):
        _mostrar_propuesta(n, propuesta, por_codigo, inamovibles)
