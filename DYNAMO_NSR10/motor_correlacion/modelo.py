"""Modelo de datos generico del Modulo 2 (correlacion ETABS <-> Revit).

Estas estructuras son deliberadamente agnosticas de como se obtuvieron los
datos: `ElementoOrigen` puede venir de ETABS (via motor_etabs +
etabs_geometria.py) y `ElementoDestino` de Revit (via revit_lookup.py),
pero calibracion.py y emparejamiento.py no conocen ni les importa el
origen -- eso es lo que permite probarlos con datos sinteticos sin ETABS
ni Revit abiertos.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

Punto3D = Tuple[float, float, float]


@dataclass
class ElementoOrigen:
    id: str
    tipo: str  # "viga", "columna", "muro", "losa"
    nivel: str  # Story de ETABS
    punto: Punto3D  # coordenadas en metros; en X,Y ya deben estar en el sistema de Revit tras aplicar la transformacion
    etiqueta: Optional[str] = None  # Label/Pier de ETABS, para desempate


@dataclass
class ElementoDestino:
    id: str  # ElementId de Revit (como texto)
    tipo: str
    nivel: str  # nombre del Level de Revit
    punto: Punto3D  # coordenadas en metros, sistema de Revit
    etiqueta: Optional[str] = None  # parametro Mark de Revit, para desempate


@dataclass
class ResultadoEmparejamiento:
    origen: ElementoOrigen
    destino: Optional[ElementoDestino]
    distancia_m: Optional[float]
    criterio: str  # "geometria" | "geometria+etiqueta" | "ambiguo" | "sin_candidatos"
    candidatos_ambiguos: List[ElementoDestino] = field(default_factory=list)

    @property
    def resuelto(self) -> bool:
        return self.destino is not None
