"""Esquema de datos del Modulo 5 (geometria 3D de Rebar, Fase 2 -- ver
seccion 6 del plan).

`SolicitudRebar` es la salida de `construccion.py` (pura, probada): un
conjunto de curvas guia ya calculadas por `geometria_rebar.py` para un rol
especifico de refuerzo (longitudinal top/bottom, estribo, vertical,
horizontal, malla top/bottom en X/Y) dentro de un elemento host de Revit
ya existente (creado por el Modulo 0 o emparejado por el Modulo 2).
`ResultadoRebar`/`ResumenRebar` son el resultado de intentar crearla en
Revit -- misma forma que `ResultadoCreacion`/`ResumenCreacion` del Modulo 0.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

Punto3D = Tuple[float, float, float]


@dataclass
class SolicitudRebar:
    host_element_id: str  # ElementId de Revit del elemento anfitrion (viga/columna/muro/losa)
    id_origen: str  # unique_name de ETABS, para trazabilidad en los avisos
    tipo_elemento: str  # "viga", "columna", "muro", "losa"
    rol: str  # "longitudinal_top", "longitudinal_bottom", "estribo", "vertical", "horizontal", "malla_top_x", ...
    designacion: str  # p.ej. "#6"
    curvas: List[List[Punto3D]] = field(default_factory=list)  # cada barra: 2 puntos (recta) o 4 (estribo cerrado)
    cerrada: bool = False  # True para estribos/zunchos (poligono cerrado), False para barras rectas


@dataclass
class ResultadoRebar:
    host_element_id: Optional[str]
    id_origen: str
    tipo_elemento: str
    rol: str
    creado: bool
    rebar_ids: List[str] = field(default_factory=list)
    aviso: Optional[str] = None


@dataclass
class ResumenRebar:
    resultados: List[ResultadoRebar] = field(default_factory=list)

    @property
    def creados(self) -> List[ResultadoRebar]:
        return [r for r in self.resultados if r.creado]

    @property
    def fallidos(self) -> List[ResultadoRebar]:
        return [r for r in self.resultados if not r.creado]

    @property
    def avisos(self) -> List[str]:
        return [r.aviso for r in self.resultados if r.aviso]

    def conteo_por_rol(self) -> dict:
        conteo: dict = {}
        for r in self.resultados:
            entrada = conteo.setdefault(r.rol, {"creados": 0, "fallidos": 0})
            entrada["creados" if r.creado else "fallidos"] += 1
        return conteo
