"""Modelos de datos del simulador.

Convenciones:
- Los días se guardan como números: 0 = LUN, 1 = MAR, ... 5 = SAB.
- Las horas son enteras en formato 24 h. Un bloque 11-13 ocupa las franjas 11-12 y 12-13.
- La semana va de 7:00 a 22:00; la última franja posible es 21-22.
"""
from dataclasses import dataclass, field

# --- Constantes generales ---------------------------------------------------
DIAS = ["LUN", "MAR", "MIE", "JUE", "VIE", "SAB"]
DIAS_LARGOS = ["LUNES", "MARTES", "MIÉRCOLES", "JUEVES", "VIERNES", "SÁBADO"]
HORA_MIN = 7    # primera hora de clase
HORA_MAX = 22   # ninguna clase termina después de las 22

# Turnos: (hora de inicio, hora de fin)
TURNOS = {
    "manana": (7, 11),
    "tarde": (11, 18),
    "noche": (18, 22),
}

NIVELES_ORDEN = ("ordenado", "regular", "flexible")
OPCIONES_VIRTUALIDAD = ("menos", "regular")


def primer_apellido(nombre_completo: str) -> str:
    """Devuelve la primera palabra del nombre, con mayúscula inicial.

    Ejemplo: "PEREZ LOPEZ JUAN" -> "Perez"
    """
    palabras = nombre_completo.split()
    if not palabras:
        return ""
    return palabras[0].capitalize()


# --- Clases de datos --------------------------------------------------------
@dataclass(frozen=True)
class Bloque:
    """Un bloque de clase continuo en un día. Ej.: MAR 11-13 -> Bloque(1, 11, 13)."""
    dia: int      # 0 = LUN ... 5 = SAB
    inicio: int   # hora de inicio (incluida)
    fin: int      # hora de fin (no incluida)

    def __post_init__(self):
        # Validamos para detectar a tiempo errores del OCR o de la edición manual
        if not 0 <= self.dia < len(DIAS):
            raise ValueError(f"Día inválido: {self.dia} (debe ser 0-5)")
        if not HORA_MIN <= self.inicio < self.fin <= HORA_MAX:
            raise ValueError(
                f"Horas inválidas: {self.inicio}-{self.fin} "
                f"(deben estar entre {HORA_MIN} y {HORA_MAX} e inicio < fin)"
            )

    def horas(self) -> set[tuple[int, int]]:
        """Franjas de una hora que ocupa: {(dia, hora_inicio_franja), ...}."""
        return {(self.dia, h) for h in range(self.inicio, self.fin)}

    def duracion(self) -> int:
        return self.fin - self.inicio

    def se_cruza_con(self, otro: "Bloque") -> bool:
        """True si ambos bloques comparten al menos una hora el mismo día."""
        return self.dia == otro.dia and self.inicio < otro.fin and otro.inicio < self.fin

    def __str__(self) -> str:
        return f"{DIAS[self.dia]} {self.inicio}-{self.fin}"


@dataclass
class Seccion:
    """Una fila elegible de un curso: (sección, grupo), con su profesor y bloques.

    Casi siempre el grupo está vacío y la fila se identifica solo por la sección.
    Algunos cursos repiten la sección con varios grupos (501-1, 501-2...), cada uno con
    horario distinto: cada grupo es una opción aparte. Se elige UNA fila por curso.
    Teoría y práctica van en la misma fila.
    """
    codigo: str                # sección, p. ej. "307"
    profesor: str              # solo el primer apellido, p. ej. "Perez"
    bloques: list[Bloque] = field(default_factory=list)
    grupo: str = ""            # columna GR.; "" si está vacía

    @property
    def clave(self) -> tuple[str, str]:
        """Identificador único de la fila dentro del curso: (sección, grupo)."""
        return (self.codigo, self.grupo)

    @property
    def etiqueta(self) -> str:
        """Texto para mostrar: "307" o, si hay grupo, "501-2"."""
        return f"{self.codigo}-{self.grupo}" if self.grupo else self.codigo

    def horas(self) -> set[tuple[int, int]]:
        """Todas las franjas (dia, hora) que ocupa la fila."""
        resultado = set()
        for b in self.bloques:
            resultado |= b.horas()
        return resultado

    def dias(self) -> set[int]:
        return {b.dia for b in self.bloques}

    def __str__(self) -> str:
        bloques = ", ".join(str(b) for b in self.bloques)
        return f"{self.etiqueta} ({self.profesor}): {bloques}"


@dataclass
class Curso:
    """Un curso leído de una captura (una captura = un curso)."""
    codigo: str                # texto, para admitir 4 o 6 dígitos sin perder ceros
    nombre: str
    creditos: float
    nivel: int
    secciones: list[Seccion] = field(default_factory=list)  # filas (sección, grupo)

    def seccion(self, codigo_seccion: str, grupo: str = "") -> Seccion | None:
        """Busca una fila por sección y grupo; None si no existe."""
        for s in self.secciones:
            if s.clave == (codigo_seccion, grupo):
                return s
        return None


@dataclass
class Preferencias:
    """Todo lo que el usuario configura antes de generar propuestas."""
    # Restricción dura: horas ocupadas por actividades externas. Vacío = "No configurar".
    inamovibles: set[tuple[int, int]] = field(default_factory=set)

    # Preferencias blandas
    profesores_preferidos: dict[str, list[str]] = field(default_factory=dict)  # código curso -> apellidos
    orden: str = "regular"             # "ordenado" | "regular" | "flexible"
    virtualidad: str = "regular"       # "menos" | "regular"
    dia_virtual: int | None = None     # 0-4 (L-V), solo si virtualidad == "menos"
    turnos: set[str] = field(default_factory=set)  # subconjunto de TURNOS; vacío = sin preferencia

    # Orden de importancia elegido arrastrando (el primero pesa más)
    prioridad: list[str] = field(default_factory=list)

    def __post_init__(self):
        if self.orden not in NIVELES_ORDEN:
            raise ValueError(f"Nivel de orden inválido: {self.orden}")
        if self.virtualidad not in OPCIONES_VIRTUALIDAD:
            raise ValueError(f"Opción de virtualidad inválida: {self.virtualidad}")
        if self.virtualidad == "menos" and self.dia_virtual not in range(5):
            raise ValueError("Con 'menos virtualidad' hay que elegir un día virtual de LUN a VIE")
        desconocidos = self.turnos - TURNOS.keys()
        if desconocidos:
            raise ValueError(f"Turnos desconocidos: {desconocidos}")
