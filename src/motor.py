"""Fase 3: motor del simulador.

Pasos:
1. Generar todas las combinaciones válidas (una fila (sección, grupo) por curso) sin
   cruces entre cursos ni con las horas inamovibles. Se usa búsqueda con poda
   ("backtracking"): se arma la combinación curso por curso y se abandona una rama apenas
   aparece un cruce. Da el mismo resultado que itertools.product + filtro, pero mucho más rápido.
2. Puntuar cada combinación según las preferencias (cada métrica de 0 a 1).
3. Elegir 3-4 propuestas variadas.
4. Si no hay ninguna combinación válida, explicar qué choca.

Función principal:  generar_propuestas(cursos, preferencias) -> Resultado
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

from .modelos import DIAS, TURNOS, Bloque, Curso, Preferencias, Seccion

# --- Constantes ajustables ----------------------------------------------------
# Virtualidad: puntaje según cuántos cursos caen en el día virtual (0, 1, 2, 3 o más)
PUNTAJE_VIRTUALES = {0: 1.0, 1: 0.7, 2: 0.3}  # 3 o más -> 0
# "Regular": horas de hueco por día que no se castigan
HUECOS_TOLERADOS_REGULAR = 2
# Umbrales para el resumen de cada propuesta
UMBRAL_CUMPLE = 0.8   # >= cumple
UMBRAL_PARCIAL = 0.5  # >= cumple a medias; por debajo, se sacrifica
# El orden se juzga por horas de hueco castigadas (no por la métrica relativa, que puede
# decir "cumple" aunque haya huecos): 0 h cumple, 1-3 h a medias, más de 3 h sacrifica.
ORDEN_MAX_PARCIAL = 3
MAX_PROPUESTAS = 4

# Nombres internos y visibles de las preferencias
PREFERENCIAS = {
    "profesores": "Profesores preferidos",
    "orden": "Orden (pocos huecos)",
    "virtualidad": "Menos virtualidad",
    "turno": "Turno",
}
NOMBRES_TURNO = {"manana": "mañana", "tarde": "tarde", "noche": "noche"}

# Una combinación es una tupla de filas, en el mismo orden que la lista de cursos
Combinacion = tuple[Seccion, ...]


# =============================================================================
# Utilidades
# =============================================================================
def _sin_tildes(texto: str) -> str:
    return unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower().strip()


def _rango_horas(dia: int, inicio: int, fin: int) -> str:
    """Texto como 'MAR 11-13'."""
    return f"{DIAS[dia]} {inicio}-{fin}"


def _solape(a: Bloque, b: Bloque) -> str | None:
    """Texto del tramo en que se cruzan dos bloques, o None si no se cruzan."""
    if not a.se_cruza_con(b):
        return None
    return _rango_horas(a.dia, max(a.inicio, b.inicio), min(a.fin, b.fin))


def _cruce_entre_filas(a: Seccion, b: Seccion) -> str | None:
    """Primer tramo en que se cruzan dos filas, o None si son compatibles."""
    for ba in a.bloques:
        for bb in b.bloques:
            tramo = _solape(ba, bb)
            if tramo:
                return tramo
    return None


def _cruce_con_inamovibles(fila: Seccion, inamovibles: set[tuple[int, int]]) -> str | None:
    """Texto de las horas en que la fila choca con las inamovibles (agrupadas), o None."""
    choques = sorted(fila.horas() & inamovibles)
    if not choques:
        return None
    # Agrupar horas seguidas del mismo día: (1, 11), (1, 12) -> "MAR 11-13"
    tramos = []
    for dia, hora in choques:
        if tramos and tramos[-1][0] == dia and tramos[-1][2] == hora:
            tramos[-1][2] = hora + 1
        else:
            tramos.append([dia, hora, hora + 1])
    return ", ".join(_rango_horas(d, i, f) for d, i, f in tramos)


def _etiqueta(curso: Curso, fila: Seccion) -> str:
    """Texto como '1001-101 (Perez)'."""
    return f"{curso.codigo}-{fila.etiqueta} ({fila.profesor or 'sin profesor'})"


# =============================================================================
# 1. Generación con poda
# =============================================================================
def _filas_posibles(curso: Curso, inamovibles: set[tuple[int, int]]) -> list[Seccion]:
    """Filas del curso que no chocan con las horas inamovibles."""
    return [f for f in curso.secciones if f.bloques and not (f.horas() & inamovibles)]


def generar_combinaciones(cursos: list[Curso], inamovibles: set[tuple[int, int]] = frozenset(),
                          limite: int | None = None) -> list[Combinacion]:
    """Todas las combinaciones válidas (sin cruces), en el orden de la lista de cursos.

    limite: si se indica, se detiene al encontrar esa cantidad (útil para contar rápido).
    """
    if not cursos:
        return []
    opciones = [_filas_posibles(c, inamovibles) for c in cursos]
    if any(not o for o in opciones):
        return []

    # Probar primero los cursos con menos opciones: así la poda corta antes
    orden = sorted(range(len(cursos)), key=lambda i: len(opciones[i]))
    resultados: list[Combinacion] = []
    elegidas: dict[int, Seccion] = {}

    def buscar(paso: int, ocupadas: set[tuple[int, int]]) -> bool:
        """Devuelve True si hay que detenerse (se alcanzó el límite)."""
        if paso == len(orden):
            resultados.append(tuple(elegidas[i] for i in range(len(cursos))))
            return limite is not None and len(resultados) >= limite
        i = orden[paso]
        for fila in opciones[i]:
            horas = fila.horas()
            if horas & ocupadas:
                continue  # poda: esta fila se cruza con lo ya elegido
            elegidas[i] = fila
            if buscar(paso + 1, ocupadas | horas):
                return True
        return False

    buscar(0, set())
    return resultados


# =============================================================================
# 2. Métricas (0 a 1; 1 = cumple del todo)
# =============================================================================
def contar_huecos(combinacion: Combinacion) -> dict[int, int]:
    """Horas libres entre la primera y la última clase de cada día: {dia: horas}."""
    horas_por_dia: dict[int, set[int]] = {}
    for fila in combinacion:
        for dia, hora in fila.horas():
            horas_por_dia.setdefault(dia, set()).add(hora)
    return {d: (max(h) - min(h) + 1) - len(h) for d, h in horas_por_dia.items()}


def castigo_orden(combinacion: Combinacion, nivel: str) -> int:
    """Horas de hueco que se castigan según el nivel de orden."""
    huecos = contar_huecos(combinacion).values()
    if nivel == "ordenado":
        return sum(huecos)
    if nivel == "regular":
        return sum(max(0, h - HUECOS_TOLERADOS_REGULAR) for h in huecos)
    return 0  # flexible


def cursos_virtuales(cursos: list[Curso], combinacion: Combinacion, dia_virtual: int) -> list[str]:
    """Códigos de los cursos con alguna clase el día virtual."""
    return [c.codigo for c, f in zip(cursos, combinacion) if dia_virtual in f.dias()]


def fraccion_en_turno(combinacion: Combinacion, turnos: set[str]) -> float:
    """Proporción de horas de clase dentro de los turnos elegidos."""
    horas_validas = set()
    for t in turnos:
        inicio, fin = TURNOS[t]
        horas_validas |= set(range(inicio, fin))
    total = dentro = 0
    for fila in combinacion:
        for _dia, hora in fila.horas():
            total += 1
            dentro += hora in horas_validas
    return dentro / total if total else 1.0


def _profesor_preferido(fila: Seccion, preferidos: list[str]) -> bool:
    return _sin_tildes(fila.profesor) in {_sin_tildes(p) for p in preferidos}


def preferencias_activas(cursos: list[Curso], prefs: Preferencias) -> list[str]:
    """Preferencias configuradas, en el orden de prioridad del usuario."""
    activas = []
    codigos = {c.codigo for c in cursos}
    if any(prefs.profesores_preferidos.get(c) for c in codigos):
        activas.append("profesores")
    if prefs.orden != "flexible":
        activas.append("orden")
    if prefs.virtualidad == "menos" and prefs.dia_virtual is not None:
        activas.append("virtualidad")
    if prefs.turnos:
        activas.append("turno")
    # Respetar el orden arrastrado por el usuario; lo que no esté, va al final
    ordenadas = [p for p in prefs.prioridad if p in activas]
    return ordenadas + [p for p in activas if p not in ordenadas]


def pesos_por_posicion(activas: list[str]) -> dict[str, int]:
    """1.º pesa n, 2.º pesa n-1, ... último pesa 1."""
    n = len(activas)
    return {p: n - i for i, p in enumerate(activas)}


@dataclass
class Evaluacion:
    """Métricas y textos de detalle de una combinación."""
    metricas: dict[str, float]
    detalles: dict[str, str]
    puntaje: float          # 0 a 100
    huecos: int             # horas de hueco totales en la semana
    castigo_orden: int = 0  # horas de hueco castigadas según el nivel (solo para el resumen)


def evaluar(cursos: list[Curso], combinacion: Combinacion, prefs: Preferencias,
            activas: list[str], peor_castigo: int) -> Evaluacion:
    """Calcula las métricas y el puntaje de una combinación.

    peor_castigo: el mayor castigo de orden entre todas las combinaciones válidas (para
    normalizar: 1.0 = sin huecos castigados, 0 = la más desordenada posible).
    """
    metricas: dict[str, float] = {}
    detalles: dict[str, str] = {}
    huecos = sum(contar_huecos(combinacion).values())
    castigo = castigo_orden(combinacion, prefs.orden)

    if "profesores" in activas:
        con_pref = [(c, f) for c, f in zip(cursos, combinacion) if prefs.profesores_preferidos.get(c.codigo)]
        logrados = [c.codigo for c, f in con_pref if _profesor_preferido(f, prefs.profesores_preferidos[c.codigo])]
        metricas["profesores"] = len(logrados) / len(con_pref)
        detalles["profesores"] = f"{len(logrados)} de {len(con_pref)} cursos con profesor preferido"

    if "orden" in activas:
        metricas["orden"] = 1.0 if peor_castigo == 0 else 1 - castigo / peor_castigo
        detalles["orden"] = "sin huecos" if huecos == 0 else f"{huecos} h de huecos en la semana"

    if "virtualidad" in activas:
        virtuales = cursos_virtuales(cursos, combinacion, prefs.dia_virtual)
        metricas["virtualidad"] = PUNTAJE_VIRTUALES.get(len(virtuales), 0.0)
        dia = DIAS[prefs.dia_virtual]
        detalles["virtualidad"] = (f"ningún curso el {dia}" if not virtuales else
                                   f"{len(virtuales)} curso(s) el {dia}: {', '.join(virtuales)}")

    if "turno" in activas:
        fraccion = fraccion_en_turno(combinacion, prefs.turnos)
        metricas["turno"] = fraccion
        nombres = " y ".join(NOMBRES_TURNO[t] for t in TURNOS if t in prefs.turnos)
        detalles["turno"] = f"{round(fraccion * 100)} % de las horas en turno {nombres}"

    if activas:
        pesos = pesos_por_posicion(activas)
        puntaje = 100 * sum(pesos[p] * metricas[p] for p in activas) / sum(pesos.values())
    else:
        # Sin preferencias: se premia simplemente tener menos huecos
        puntaje = 100 / (1 + huecos)
    return Evaluacion(metricas, detalles, round(puntaje, 1), huecos, castigo)


# =============================================================================
# 3. Propuestas variadas
# =============================================================================
@dataclass
class Propuesta:
    """Una propuesta de horario lista para mostrar."""
    titulo: str                        # p. ej. "Mejor puntaje global"
    filas: dict[str, Seccion]          # código de curso -> fila elegida
    evaluacion: Evaluacion

    @property
    def puntaje(self) -> float:
        return self.evaluacion.puntaje

    def resumen(self) -> list[tuple[str, str, str]]:
        """[(estado, preferencia, detalle)]. estado: 'cumple', 'parcial' o 'sacrifica'."""
        filas = []
        for pref, valor in self.evaluacion.metricas.items():
            if pref == "orden":
                horas = self.evaluacion.castigo_orden
                estado = "cumple" if horas == 0 else "parcial" if horas <= ORDEN_MAX_PARCIAL else "sacrifica"
            elif valor >= UMBRAL_CUMPLE:
                estado = "cumple"
            elif valor >= UMBRAL_PARCIAL:
                estado = "parcial"
            else:
                estado = "sacrifica"
            filas.append((estado, PREFERENCIAS[pref], self.evaluacion.detalles[pref]))
        return filas


def _diferencia(a: Combinacion, b: Combinacion) -> int:
    """En cuántos cursos difiere el HORARIO de dos combinaciones.

    Dos secciones con las mismas horas y distinto profesor cuentan como iguales:
    para el estudiante el horario resultante es el mismo.
    """
    return sum(fa.horas() != fb.horas() for fa, fb in zip(a, b))


def elegir_variadas(combinaciones: list[Combinacion], evaluaciones: list[Evaluacion],
                    activas: list[str], maximo: int = MAX_PROPUESTAS) -> list[tuple[str, int]]:
    """Elige hasta `maximo` propuestas variadas. Devuelve [(título, índice)].

    1.º el mejor puntaje global; luego la mejor en cada preferencia; luego se completa con
    las siguientes mejores globales. Se descartan las casi idénticas a una ya elegida.
    """
    if not combinaciones:
        return []
    # Solo cuentan los cursos que de verdad pueden cambiar entre combinaciones válidas
    # (si un curso siempre queda en la misma fila, no aporta variedad)
    n_variables = sum(len({frozenset(c[k].horas()) for c in combinaciones}) > 1
                      for k in range(len(combinaciones[0])))
    distancia_minima = 2 if n_variables >= 3 else 1
    # Índices ordenados por puntaje (y por menos huecos para desempatar)
    por_puntaje = sorted(range(len(combinaciones)),
                         key=lambda i: (-evaluaciones[i].puntaje, evaluaciones[i].huecos))
    elegidas: list[tuple[str, int]] = []

    def distinta(i: int) -> bool:
        return all(_diferencia(combinaciones[i], combinaciones[j]) >= distancia_minima for _, j in elegidas)

    elegidas.append(("Mejor puntaje global", por_puntaje[0]))

    # La mejor en cada preferencia (desempata el puntaje total)
    if len(activas) > 1:
        for pref in activas:
            if len(elegidas) >= maximo:
                break
            # Solo vale si cumple esta preferencia MEJOR que la mejor global
            referencia = evaluaciones[por_puntaje[0]].metricas[pref]
            candidatos = sorted(por_puntaje, key=lambda i: -evaluaciones[i].metricas[pref])  # sort estable
            for i in candidatos:
                if evaluaciones[i].metricas[pref] <= referencia:
                    break  # ninguna la supera en esta preferencia
                if distinta(i):
                    elegidas.append((f"Destaca en: {PREFERENCIAS[pref]}", i))
                    break

    # Completar con las siguientes mejores
    for i in por_puntaje:
        if len(elegidas) >= maximo:
            break
        if distinta(i):
            elegidas.append(("Alternativa", i))
    return elegidas


# =============================================================================
# 4. Diagnóstico cuando no hay solución
# =============================================================================
@dataclass
class Diagnostico:
    """Explica por qué no hay ninguna combinación sin cruces."""
    # Cursos cuyas filas chocan TODAS con las inamovibles: (curso, [(fila, tramos)])
    bloqueados_por_inamovibles: list[tuple[Curso, list[tuple[Seccion, str]]]] = field(default_factory=list)
    # Pares de cursos que no pueden ir juntos: (curso A, curso B, [(fila A, fila B, tramo)])
    pares_incompatibles: list[tuple[Curso, Curso, list[tuple[Seccion, Seccion, str]]]] = field(default_factory=list)
    # Si el choque es entre 3 o más: (curso a quitar, cuántas combinaciones habría sin él)
    sugerencias: list[tuple[Curso, int]] = field(default_factory=list)

    def mensajes(self) -> list[str]:
        """Explicación en texto, lista para mostrar."""
        textos = []
        for curso, filas in self.bloqueados_por_inamovibles:
            textos.append(f"{curso.codigo} {curso.nombre}: todas sus secciones chocan con tus horas inamovibles.")
            for fila, tramos in filas:
                textos.append(f"   · {_etiqueta(curso, fila)}: {tramos}")
        for a, b, choques in self.pares_incompatibles:
            textos.append(f"{a.codigo} {a.nombre} y {b.codigo} {b.nombre} no pueden ir juntos: "
                          "todas sus secciones se cruzan.")
            for fa, fb, tramo in choques:
                textos.append(f"   · {_etiqueta(a, fa)} y {_etiqueta(b, fb)} chocan el {tramo}")
        if self.sugerencias:
            textos.append("Ningún par de cursos choca por sí solo: el cruce aparece al juntar 3 o más.")
            for curso, n in self.sugerencias:
                textos.append(f"   · Sin {curso.codigo} {curso.nombre} habría {n} combinación(es) posible(s).")
        if not textos:
            textos.append("No se encontró ninguna combinación válida.")
        return textos


def diagnosticar(cursos: list[Curso], inamovibles: set[tuple[int, int]] = frozenset()) -> Diagnostico:
    diag = Diagnostico()

    # a) Cursos sin ninguna fila compatible con las inamovibles
    posibles = {}
    for c in cursos:
        posibles[c.codigo] = _filas_posibles(c, inamovibles)
        if not posibles[c.codigo] and inamovibles:
            filas = [(f, _cruce_con_inamovibles(f, inamovibles)) for f in c.secciones if f.bloques]
            diag.bloqueados_por_inamovibles.append((c, filas))

    # b) Pares de cursos en los que todas las combinaciones de filas se cruzan
    for i, a in enumerate(cursos):
        for b in cursos[i + 1 :]:
            fa_list, fb_list = posibles[a.codigo], posibles[b.codigo]
            if not fa_list or not fb_list:
                continue
            choques = []
            for fa in fa_list:
                for fb in fb_list:
                    tramo = _cruce_entre_filas(fa, fb)
                    if tramo is None:
                        break
                    choques.append((fa, fb, tramo))
                else:
                    continue
                break
            else:
                diag.pares_incompatibles.append((a, b, choques))

    # c) Si nada de lo anterior lo explica, el choque es entre 3 o más cursos
    if not diag.bloqueados_por_inamovibles and not diag.pares_incompatibles:
        for i, c in enumerate(cursos):
            resto = cursos[:i] + cursos[i + 1 :]
            n = len(generar_combinaciones(resto, inamovibles, limite=1000))
            if n:
                diag.sugerencias.append((c, n))
        diag.sugerencias.sort(key=lambda s: -s[1])
    return diag


# =============================================================================
# Función principal
# =============================================================================
@dataclass
class Resultado:
    propuestas: list[Propuesta]
    total_validas: int                    # cuántas combinaciones sin cruces hay
    diagnostico: Diagnostico | None = None  # solo si no hay ninguna


def generar_propuestas(cursos: list[Curso], prefs: Preferencias,
                       maximo: int = MAX_PROPUESTAS) -> Resultado:
    """Genera, puntúa y elige propuestas variadas; si no hay solución, diagnostica."""
    combinaciones = generar_combinaciones(cursos, prefs.inamovibles)
    if not combinaciones:
        return Resultado([], 0, diagnosticar(cursos, prefs.inamovibles))

    activas = preferencias_activas(cursos, prefs)
    peor = max(castigo_orden(c, prefs.orden) for c in combinaciones)
    evaluaciones = [evaluar(cursos, c, prefs, activas, peor) for c in combinaciones]

    propuestas = []
    for titulo, i in elegir_variadas(combinaciones, evaluaciones, activas, maximo):
        filas = {curso.codigo: fila for curso, fila in zip(cursos, combinaciones[i])}
        propuestas.append(Propuesta(titulo, filas, evaluaciones[i]))
    return Resultado(propuestas, len(combinaciones))
