"""Esquema de datos intermedio que produce el Modulo 1 (extraccion desde
ETABS) y que consumen el Modulo 2 (correlacion con Revit) y el motor
NSR-10 (design_engine). Estas estructuras son independientes de como
ETABS reporta sus tablas -- esa traduccion ocurre en mapeo.py / extraccion.py.

Las coordenadas se guardan en metros (unidades tipicas de geometria en
ETABS); las areas de acero se normalizan a cm2 durante la extraccion.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

Punto = Tuple[float, float, float]  # (x, y, z) en metros, coordenadas globales de ETABS


@dataclass
class EstacionViga:
    ubicacion_m: float
    as_top_cm2: float
    as_bottom_cm2: float


@dataclass
class DatoViga:
    story: str
    label: str
    unique_name: str
    b_cm: float
    h_cm: float
    fc_mpa: float
    fy_mpa: float
    estaciones: List[EstacionViga] = field(default_factory=list)
    punto_medio: Optional[Punto] = None
    # Puntos extremos del Frame en ETABS (metros). Solo se necesitan para el
    # Modulo 0 (creacion de la geometria en Revit) -- el resto del pipeline
    # (correlacion, diseno NSR-10) usa punto_medio. Poblados por
    # motor_creacion/geometria_etabs.py, no por la extraccion del Modulo 1.
    punto_inicial: Optional[Punto] = None
    punto_final: Optional[Punto] = None

    def envolvente_top_cm2(self) -> float:
        return max((e.as_top_cm2 for e in self.estaciones), default=0.0)

    def envolvente_bottom_cm2(self) -> float:
        return max((e.as_bottom_cm2 for e in self.estaciones), default=0.0)


@dataclass
class DatoColumna:
    story: str
    label: str
    unique_name: str
    b_cm: float
    h_cm: float
    fc_mpa: float
    fy_mpa: float
    altura_libre_cm: float
    as_total_cm2: float
    punto_insercion: Optional[Punto] = None
    # Puntos extremos del Frame (base y tope), igual que en DatoViga: solo
    # para el Modulo 0.
    punto_inicial: Optional[Punto] = None
    punto_final: Optional[Punto] = None


@dataclass
class DatoMuro:
    story: str
    pier: str
    unique_name: str
    espesor_cm: float
    longitud_cm: float
    fc_mpa: float
    fy_mpa: float
    as_vertical_cm2_m: float
    as_horizontal_cm2_m: float
    centroide: Optional[Punto] = None
    # Contorno completo del Area/Pier en ETABS (metros), en el orden en que
    # ETABS reporta los vertices. Solo para el Modulo 0 -- el resto del
    # pipeline usa centroide.
    contorno: Optional[List[Punto]] = None


@dataclass
class DatoLosa:
    story: str
    unique_name: str
    h_cm: float
    fc_mpa: float
    fy_mpa: float
    as_top_x_cm2_m: float
    as_top_y_cm2_m: float
    as_bottom_x_cm2_m: float
    as_bottom_y_cm2_m: float
    centroide: Optional[Punto] = None
    # Contorno completo del Shell en ETABS (metros). Solo para el Modulo 0.
    contorno: Optional[List[Punto]] = None
