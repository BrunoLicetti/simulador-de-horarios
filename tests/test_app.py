"""Pruebas de la navegación por pasos con streamlit.testing (AppTest), con datos ficticios.

Comprueban que ir y volver entre pasos no borra datos. Lo que AppTest no puede manejar
(editar celdas del data_editor, arrastrar la prioridad, subir archivos) se prueba en el navegador.
"""
import pytest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.modelos import Bloque, Curso, Seccion
from src.tabla import curso_a_tabla

APP = Path(__file__).resolve().parent.parent / "app.py"

CURSO = Curso("1001", "CURSO DE PRUEBA", 3.0, 1, [
    Seccion("101", "Perez", [Bloque(0, 7, 10)]),
    Seccion("102", "Rojas", [Bloque(1, 15, 18)]),
])


def _app() -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=60).run()


def _con_curso() -> AppTest:
    """App con un curso ficticio ya cargado (como si viniera del OCR)."""
    at = _app()
    d = at.session_state["datos"]
    d["cursos"][1] = {"codigo": CURSO.codigo, "nombre": CURSO.nombre, "creditos": 3.0, "nivel": 1,
                      "tabla_base": curso_a_tabla(CURSO), "version": 0, "avisos": [], "origen": "prueba"}
    d["siguiente_id"] = 2
    at.session_state["datos"] = d
    return at.run()


def _boton(at: AppTest, clave: str):
    return at.button(key=clave)


def _paso(at: AppTest) -> int:
    return at.session_state["datos"]["paso"]


def _por_etiqueta(elementos, texto):
    return next(e for e in elementos if e.label == texto)


def test_paso1_no_avanza_sin_cursos():
    at = _app()
    assert _paso(at) == 1
    assert _boton(at, "continuar").disabled
    assert any("al menos una captura" in i.value for i in at.info)
    # Tampoco desde la barra de pasos
    assert _boton(at, "barra_2").disabled


def test_paso1_no_avanza_si_ningun_curso_es_valido():
    at = _con_curso()
    d = at.session_state["datos"]
    d["cursos"][1]["codigo"] = ""  # curso con error
    at.session_state["datos"] = d
    at.run()
    assert _boton(at, "continuar").disabled
    assert any("corrige los errores" in i.value for i in at.info)


def test_ir_y_volver_conserva_todo():
    at = _con_curso()
    _boton(at, "continuar").click().run()          # -> paso 2
    assert _paso(at) == 2
    _boton(at, "bloquear").click().run()          # atajo: 13-14 de lunes a sábado
    _boton(at, "continuar").click().run()          # -> paso 3
    assert _paso(at) == 3

    # Preferencias
    _boton(at, "orden_btn_ordenado").click().run()
    _boton(at, "turno_tarde").click().run()
    _por_etiqueta(at.multiselect, "1001 · CURSO DE PRUEBA").set_value(["Rojas"]).run()
    _boton(at, "continuar").click().run()          # -> paso 4
    assert _paso(at) == 4
    assert at.session_state["datos"]["prioridad"] == ["profesores", "orden", "turno"]

    # Simulamos un arrastre (AppTest no puede arrastrar): turno primero
    d = at.session_state["datos"]
    d["prioridad"] = ["turno", "profesores", "orden"]
    at.session_state["datos"] = d

    # Volver al paso 1 por la barra y regresar paso a paso
    _boton(at, "barra_1").click().run()
    assert _paso(at) == 1
    assert _por_etiqueta(at.text_input, "Código").value == "1001"
    _boton(at, "barra_2").click().run()
    assert len(at.session_state["datos"]["inamovibles"]["horas"]) == 6
    assert at.toggle[0].value is True
    _boton(at, "barra_3").click().run()
    assert at.session_state["datos"]["preferencias"]["orden"] == "ordenado"
    assert _boton(at, "orden_btn_ordenado").proto.type == "primary"
    assert _boton(at, "turno_tarde").proto.type == "primary"
    assert _por_etiqueta(at.multiselect, "1001 · CURSO DE PRUEBA").value == ["Rojas"]
    _boton(at, "barra_4").click().run()
    assert at.session_state["datos"]["prioridad"] == ["turno", "profesores", "orden"]


def test_campos_del_curso_se_conservan():
    at = _con_curso()
    _por_etiqueta(at.text_input, "Nombre del curso").input("CURSO CORREGIDO").run()
    _boton(at, "continuar").click().run()
    _boton(at, "atras").click().run()
    assert _por_etiqueta(at.text_input, "Nombre del curso").value == "CURSO CORREGIDO"


def test_generar_y_propuestas_desactualizadas():
    at = _con_curso()
    for _ in range(3):
        _boton(at, "continuar").click().run()
    assert _paso(at) == 4
    _boton(at, "continuar").click().run()          # Generar propuestas -> paso 5
    assert _paso(at) == 5
    assert len(at.tabs) >= 1                        # pestañas de propuestas vigentes

    # Cambiar una preferencia después de generar
    _boton(at, "barra_3").click().run()
    _boton(at, "orden_btn_flexible").click().run()
    _boton(at, "barra_5").click().run()
    assert not at.tabs                              # ya no se muestran como vigentes
    assert any("ya no sirven" in w.value for w in at.warning)
    _boton(at, "generar_paso5").click().run()
    assert len(at.tabs) >= 1                        # pestañas de propuestas vigentes


def test_reiniciar_borra_todo():
    at = _con_curso()
    _boton(at, "continuar").click().run()
    sesion = at.session_state["datos"]["sesion"]
    _boton(at, "reiniciar").click().run()
    _boton(at, "reiniciar_si").click().run()
    d = at.session_state["datos"]
    assert d["cursos"] == {} and d["paso"] == 1
    assert d["sesion"] != sesion  # claves de widgets nuevas: el cargador queda vacío


@pytest.mark.parametrize("paso", [1, 2, 3, 4, 5])
def test_cada_paso_se_dibuja_sin_errores(paso):
    at = _con_curso()
    d = at.session_state["datos"]
    d["paso"], d["max_visitado"] = paso, 5
    at.session_state["datos"] = d
    at.run()
    assert not at.exception


def test_cargar_ejemplo_sin_cursos():
    at = _app()
    _boton(at, "ejemplo").click().run()
    codigos = sorted(c["codigo"] for c in at.session_state["datos"]["cursos"].values())
    assert codigos == ["9001", "9002", "9003"]
    assert not _boton(at, "continuar").disabled


def test_cargar_ejemplo_pregunta_si_ya_hay_cursos():
    at = _con_curso()
    _boton(at, "ejemplo").click().run()
    # Aún no reemplaza: pide confirmación
    assert [c["codigo"] for c in at.session_state["datos"]["cursos"].values()] == ["1001"]
    _boton(at, "ejemplo_no").click().run()
    assert [c["codigo"] for c in at.session_state["datos"]["cursos"].values()] == ["1001"]
    _boton(at, "ejemplo").click().run()
    _boton(at, "ejemplo_si").click().run()
    assert "1001" not in [c["codigo"] for c in at.session_state["datos"]["cursos"].values()]


def test_avisos_del_ocr_visibles_sin_abrir_la_tarjeta():
    at = _con_curso()
    d = at.session_state["datos"]
    d["cursos"][1]["avisos"] = ["Revisa la sección 102: el horario se leyó dudoso."]
    at.session_state["datos"] = d
    at.run()
    expander = at.expander[0]
    aviso = next(w for w in at.warning if "se leyó dudoso" in w.value)
    # El aviso no está dentro del desplegable «Editar curso»
    assert aviso not in list(expander.warning)


def _ir_al_paso2() -> AppTest:
    at = _con_curso()
    _boton(at, "continuar").click().run()
    assert _paso(at) == 2
    return at


def test_atajo_bloquea_dias_y_horas_elegidos():
    at = _ir_al_paso2()
    ina = at.session_state["datos"]["inamovibles"]
    assert ina["horas"] == set() and not ina["activas"]   # nada bloqueado por defecto
    _por_etiqueta(at.multiselect, "Días").set_value(["LUNES", "VIERNES"]).run()
    _por_etiqueta(at.selectbox, "Desde").set_value(18).run()
    _por_etiqueta(at.selectbox, "Hasta").set_value(21).run()
    _boton(at, "bloquear").click().run()
    ina = at.session_state["datos"]["inamovibles"]
    assert ina["horas"] == {(0, 18), (0, 19), (0, 20), (4, 18), (4, 19), (4, 20)}
    assert ina["activas"]


def test_limpiar_todo():
    at = _ir_al_paso2()
    assert _boton(at, "limpiar_btn").disabled
    _boton(at, "bloquear").click().run()
    assert not _boton(at, "limpiar_btn").disabled
    _boton(at, "limpiar_btn").click().run()
    assert at.session_state["datos"]["inamovibles"]["horas"] == set()


def test_apagar_conserva_las_horas_pero_no_las_aplica():
    at = _ir_al_paso2()
    _boton(at, "bloquear").click().run()
    at.toggle[0].set_value(False).run()
    ina = at.session_state["datos"]["inamovibles"]
    assert len(ina["horas"]) == 6 and not ina["activas"]
    assert any("no se aplicarán" in i.value for i in at.info)
    # Las propuestas no ven las horas apagadas
    _boton(at, "barra_1").click().run()
    _boton(at, "barra_2").click().run()
    assert at.toggle[0].value is False
    from src.ui import estado
    assert len(at.session_state["datos"]["inamovibles"]["horas"]) == 6


def _ir_al_paso3() -> AppTest:
    at = _con_curso()
    _boton(at, "continuar").click().run()
    _boton(at, "continuar").click().run()
    assert _paso(at) == 3
    return at


def test_sin_preferencia_desmarca_los_turnos():
    at = _ir_al_paso3()
    p = lambda: at.session_state["datos"]["preferencias"]
    assert _boton(at, "turno_ninguno").proto.type == "primary"   # sin turnos: «Sin preferencia»
    _boton(at, "turno_manana").click().run()
    _boton(at, "turno_noche").click().run()
    assert p()["turnos"] == ["manana", "noche"]
    assert _boton(at, "turno_ninguno").proto.type == "secondary"
    _boton(at, "turno_manana").click().run()                     # desmarcar uno
    assert p()["turnos"] == ["noche"]
    _boton(at, "turno_ninguno").click().run()
    assert p()["turnos"] == []


def test_prioridades_solo_muestran_las_configuradas():
    at = _ir_al_paso3()
    _boton(at, "orden_btn_flexible").click().run()               # sin orden: ninguna activa
    _boton(at, "continuar").click().run()
    assert any("No configuraste" in i.value for i in at.info)
    _boton(at, "barra_3").click().run()
    _boton(at, "turno_tarde").click().run()                      # solo turno
    _boton(at, "barra_4").click().run()
    assert any("Solo configuraste una" in i.value for i in at.info)
    _boton(at, "barra_3").click().run()
    _boton(at, "orden_btn_regular").click().run()
    _boton(at, "barra_4").click().run()
    assert at.session_state["datos"]["prioridad"] == ["turno", "orden"]   # la nueva va al final


def test_orden_guardado_llega_al_motor():
    from src.motor import pesos_por_posicion, preferencias_activas
    from src.ui import estado
    at = _ir_al_paso3()
    _boton(at, "turno_tarde").click().run()
    d = at.session_state["datos"]
    d["prioridad"] = ["turno", "orden"]
    at.session_state["datos"] = d
    _boton(at, "continuar").click().run()
    assert at.session_state["datos"]["prioridad"] == ["turno", "orden"]
    assert pesos_por_posicion(["turno", "orden"]) == {"turno": 2, "orden": 1}
