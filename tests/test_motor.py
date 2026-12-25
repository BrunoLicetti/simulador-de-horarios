"""Pruebas del motor con datos inventados.

Días: 0 = LUN, 1 = MAR, 2 = MIE, 3 = JUE, 4 = VIE, 5 = SAB.
"""
import itertools

import pytest

from src.modelos import Bloque, Curso, Preferencias, Seccion
from src.motor import (
    contar_huecos,
    diagnosticar,
    elegir_variadas,
    fraccion_en_turno,
    generar_combinaciones,
    generar_propuestas,
    pesos_por_posicion,
    preferencias_activas,
)


def fila(sec, prof, *bloques, grupo=""):
    """Atajo: fila("101", "Perez", (0, 7, 10), (2, 7, 10))."""
    return Seccion(sec, prof, [Bloque(*b) for b in bloques], grupo)


def curso(codigo, *filas):
    return Curso(codigo, f"CURSO {codigo}", 3.0, 1, list(filas))


# --- Datos de ejemplo --------------------------------------------------------
MATE = curso("1001",
             fila("101", "Perez", (0, 7, 10)),      # LUN 7-10
             fila("102", "Rojas", (0, 15, 18)))     # LUN 15-18
FISI = curso("1002",
             fila("201", "Diaz", (0, 8, 11)),       # LUN 8-11 (choca con 101)
             fila("202", "Soto", (1, 7, 10)))       # MAR 7-10
QUIM = curso("1003",
             fila("301", "Vega", (0, 11, 13)),      # LUN 11-13
             fila("302", "Luna", (4, 18, 21)))      # VIE 18-21


# --- Generación ---------------------------------------------------------------
def test_sin_cruces_entre_cursos():
    combos = generar_combinaciones([MATE, FISI])
    claves = {tuple(f.codigo for f in c) for c in combos}
    assert ("101", "201") not in claves  # se cruzan el LUN 8-10
    assert claves == {("101", "202"), ("102", "201"), ("102", "202")}


def test_igual_que_itertools_product():
    """La búsqueda con poda debe dar exactamente lo mismo que product + filtro."""
    cursos = [MATE, FISI, QUIM]
    esperado = set()
    for combo in itertools.product(*(c.secciones for c in cursos)):
        horas = [f.horas() for f in combo]
        if sum(len(h) for h in horas) == len(set().union(*horas)):
            esperado.add(tuple(f.clave for f in combo))
    obtenido = {tuple(f.clave for f in c) for c in generar_combinaciones(cursos)}
    assert obtenido == esperado


def test_respeta_inamovibles():
    # Ocupado el LUN de 7 a 10: la 101 queda fuera
    inamovibles = {(0, 7), (0, 8), (0, 9)}
    combos = generar_combinaciones([MATE], inamovibles)
    assert [c[0].codigo for c in combos] == ["102"]


def test_filas_con_grupo_son_opciones_distintas():
    taller = curso("2000",
                   fila("501", "Guz", (0, 10, 13), grupo="1"),
                   fila("501", "Guz", (0, 15, 18), grupo="2"))
    combos = generar_combinaciones([taller, MATE])
    claves = {(c[0].clave, c[1].codigo) for c in combos}
    # 501-2 (LUN 15-18) choca con 102 (LUN 15-18); 501-1 es compatible con ambas
    assert claves == {(("501", "1"), "101"), (("501", "1"), "102"), (("501", "2"), "101")}


# --- Métricas -----------------------------------------------------------------
def test_contar_huecos():
    combo = (fila("1", "A", (0, 7, 9)), fila("2", "B", (0, 12, 14)), fila("3", "C", (1, 7, 9)))
    assert contar_huecos(combo) == {0: 3, 1: 0}  # LUN libre 9-12


def test_fraccion_en_turno():
    combo = (fila("1", "A", (0, 9, 13)),)  # 9, 10 en mañana; 11, 12 en tarde
    assert fraccion_en_turno(combo, {"manana"}) == 0.5
    assert fraccion_en_turno(combo, {"manana", "tarde"}) == 1.0


def test_pesos_por_posicion():
    assert pesos_por_posicion(["turno", "orden", "virtualidad"]) == {"turno": 3, "orden": 2, "virtualidad": 1}


def test_preferencias_activas_respeta_prioridad():
    prefs = Preferencias(orden="ordenado", turnos={"tarde"}, prioridad=["turno", "orden"])
    assert preferencias_activas([MATE], prefs) == ["turno", "orden"]
    # Flexible no cuenta como preferencia; profesores solo si hay alguno para estos cursos
    prefs = Preferencias(orden="flexible", profesores_preferidos={"9999": ["X"]})
    assert preferencias_activas([MATE], prefs) == []


def test_profesor_preferido_gana():
    prefs = Preferencias(orden="flexible", profesores_preferidos={"1001": ["rojas"]})
    res = generar_propuestas([MATE], prefs)
    assert res.propuestas[0].filas["1001"].profesor == "Rojas"
    assert res.propuestas[0].evaluacion.metricas["profesores"] == 1.0


def test_menos_virtualidad():
    # Día virtual = LUN: conviene la 202 (MAR) en Física
    prefs = Preferencias(orden="flexible", virtualidad="menos", dia_virtual=0)
    res = generar_propuestas([FISI], prefs)
    mejor = res.propuestas[0]
    assert mejor.filas["1002"].codigo == "202"
    assert mejor.evaluacion.metricas["virtualidad"] == 1.0
    # La otra opción tiene 1 curso virtual -> 0.7 (aceptable)
    otra = [p for p in res.propuestas if p.filas["1002"].codigo == "201"]
    assert otra and otra[0].evaluacion.metricas["virtualidad"] == 0.7


def test_ordenado_prefiere_sin_huecos():
    # 101 (LUN 7-10) + 301 (LUN 11-13) deja 1 h de hueco; 102 (LUN 15-18) + 301 deja 2 h
    prefs = Preferencias(orden="ordenado")
    res = generar_propuestas([MATE, curso("1003", QUIM.secciones[0])], prefs)
    mejor = res.propuestas[0]
    assert mejor.filas["1001"].codigo == "101"
    assert mejor.evaluacion.huecos == 1


def test_regular_tolera_dos_horas():
    prefs = Preferencias(orden="regular")
    res = generar_propuestas([MATE, curso("1003", QUIM.secciones[0])], prefs)
    # Ambas opciones tienen <= 2 h de hueco: ninguna se castiga
    assert all(p.evaluacion.metricas["orden"] == 1.0 for p in res.propuestas)


def test_resumen_cumple_y_sacrifica():
    prefs = Preferencias(orden="flexible", turnos={"noche"})
    res = generar_propuestas([MATE], prefs)
    estados = {p.filas["1001"].codigo: p.resumen()[0][0] for p in res.propuestas}
    assert estados["101"] == "sacrifica"  # LUN 7-10: nada en la noche


# --- Propuestas variadas -------------------------------------------------------
def test_propuestas_variadas_no_casi_identicas():
    # 4 cursos con 3 filas cada uno, sin cruces posibles (cada curso en su día)
    cursos = [curso(str(3000 + d), *[fila(str(s), f"P{s}", (d, 7 + 3 * s, 10 + 3 * s)) for s in range(3)])
              for d in range(4)]
    prefs = Preferencias(orden="ordenado", turnos={"manana"}, prioridad=["turno", "orden"])
    res = generar_propuestas(cursos, prefs)
    assert res.total_validas == 81
    assert 1 <= len(res.propuestas) <= 4
    filas = [tuple(p.filas[c.codigo].clave for c in cursos) for p in res.propuestas]
    for a, b in itertools.combinations(filas, 2):
        assert sum(x != y for x, y in zip(a, b)) >= 2
    assert res.propuestas[0].titulo == "Mejor puntaje global"


def test_destaca_solo_si_supera_a_la_global():
    # Prioridad: profesores (Rojas, LUN 15-18) por encima de turno mañana (101, LUN 7-10)
    prefs = Preferencias(orden="flexible", turnos={"manana"}, profesores_preferidos={"1001": ["Rojas"]},
                         prioridad=["profesores", "turno"])
    res = generar_propuestas([MATE], prefs)
    titulos = [p.titulo for p in res.propuestas]
    assert titulos[0] == "Mejor puntaje global" and res.propuestas[0].filas["1001"].codigo == "102"
    assert "Destaca en: Turno" in titulos
    assert "Destaca en: Profesores preferidos" not in titulos  # no supera a la global


def test_curso_fijo_no_cuenta_para_la_variedad():
    # El curso 7000 tiene una sola fila: la variedad se mide en los otros dos
    fijo = curso("7000", fila("1", "F", (5, 7, 9)))
    a = curso("7001", *[fila(str(s), "A", (0, 7 + 2 * s, 9 + 2 * s)) for s in range(3)])
    b = curso("7002", *[fila(str(s), "B", (1, 7 + 2 * s, 9 + 2 * s)) for s in range(3)])
    res = generar_propuestas([fijo, a, b], Preferencias(orden="flexible"))
    assert len(res.propuestas) == 4  # con 2 cursos variables basta 1 curso distinto


def test_mismo_horario_otro_profesor_no_es_variedad():
    gemelas = curso("8001", fila("1", "A", (0, 7, 10)), fila("2", "B", (0, 7, 10)))  # mismo horario
    res = generar_propuestas([gemelas], Preferencias(orden="flexible"))
    assert res.total_validas == 2 and len(res.propuestas) == 1


def test_elegir_variadas_vacio():
    assert elegir_variadas([], [], []) == []


# --- Diagnóstico ----------------------------------------------------------------
def test_diagnostico_par_incompatible():
    a = curso("4001", fila("1", "Alfa", (2, 9, 12)))
    b = curso("4002", fila("2", "Beta", (2, 11, 13)), fila("3", "Gama", (2, 8, 10)))
    res = generar_propuestas([a, b], Preferencias())
    assert res.propuestas == [] and res.total_validas == 0
    diag = res.diagnostico
    assert len(diag.pares_incompatibles) == 1
    texto = "\n".join(diag.mensajes())
    assert "4001-1 (Alfa) y 4002-2 (Beta) chocan el MIE 11-12" in texto
    assert "4001-1 (Alfa) y 4002-3 (Gama) chocan el MIE 9-10" in texto


def test_diagnostico_inamovibles():
    a = curso("5001", fila("1", "Alfa", (0, 7, 9)), fila("2", "Beta", (0, 8, 10)))
    inamovibles = {(0, h) for h in range(7, 10)}
    diag = diagnosticar([a], inamovibles)
    assert diag.bloqueados_por_inamovibles
    texto = "\n".join(diag.mensajes())
    assert "5001-1 (Alfa): LUN 7-9" in texto and "5001-2 (Beta): LUN 8-10" in texto


def test_diagnostico_choque_de_tres():
    # Cada par es compatible, pero los tres juntos no (clásico "triángulo")
    a = curso("6001", fila("1", "A", (0, 7, 8)), fila("2", "A", (1, 7, 8)))
    b = curso("6002", fila("1", "B", (1, 7, 8)), fila("2", "B", (2, 7, 8)))
    c = curso("6003", fila("1", "C", (2, 7, 8)), fila("2", "C", (0, 7, 8)))
    d = curso("6004", fila("1", "D", (0, 7, 8)), fila("2", "D", (1, 7, 8)), fila("3", "D", (2, 7, 8)))
    res = generar_propuestas([a, b, c, d], Preferencias())
    assert res.total_validas == 0
    diag = res.diagnostico
    assert not diag.pares_incompatibles and diag.sugerencias
    assert "3 o más" in "\n".join(diag.mensajes())



# --- Estado del orden según horas de hueco castigadas (V3, Fase 5) ---------------
def _estado_orden(castigo: int, metrica: float = 1.0) -> str:
    from src.motor import Evaluacion, Propuesta
    ev = Evaluacion({"orden": metrica}, {"orden": "x"}, 100.0, castigo, castigo)
    return Propuesta("t", {}, ev).resumen()[0][0]


@pytest.mark.parametrize("horas, esperado", [(0, "cumple"), (1, "parcial"), (3, "parcial"),
                                              (4, "sacrifica"), (9, "sacrifica")])
def test_estado_orden_por_horas(horas, esperado):
    assert _estado_orden(horas) == esperado


def test_orden_con_huecos_ya_no_dice_cumple():
    # Antes: si todas tenían huecos, la mejor salía con métrica 1.0 -> "cumple"
    assert _estado_orden(2, metrica=1.0) == "parcial"
    assert _estado_orden(0, metrica=0.0) == "cumple"


def test_puntajes_y_orden_iguales_a_main():
    """Los puntajes y el orden de las propuestas no cambian con la corrección del resumen."""
    from src.ejemplo import cursos_ejemplo
    cursos = cursos_ejemplo()
    casos = [
        (Preferencias(inamovibles={(0, 13), (1, 13)}, profesores_preferidos={"9001": ["Quispe"]},
                      orden="ordenado", turnos={"tarde"}, prioridad=["turno", "orden", "profesores"]),
         [(88.9, ("102", "202", "301-2")), (68.1, ("102", "201", "302")),
          (50.0, ("103", "202", "301-1")), (33.3, ("101", "201", "301-1"))]),
        (Preferencias(orden="regular", virtualidad="menos", dia_virtual=4, prioridad=["virtualidad", "orden"]),
         [(100.0, ("101", "201", "301-1")), (100.0, ("102", "202", "302")),
          (80.0, ("103", "201", "302")), (80.0, ("103", "202", "301-1"))]),
    ]
    for prefs, esperado in casos:
        r = generar_propuestas(cursos, prefs)
        obtenido = [(p.puntaje, tuple(f.etiqueta for f in p.filas.values())) for p in r.propuestas]
        assert obtenido == esperado
