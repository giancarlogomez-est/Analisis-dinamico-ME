"""Esquema de datos del Modulo 6 (QA / reporte de validacion), que
combina los resultados de los Modulos 2 (correlacion), 3 (diseno NSR-10)
y 4 (traduccion a parametros) en un unico informe para que el ingeniero
estructural revise antes de aceptar los resultados.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class ResumenTipo:
    total: int = 0
    ok: int = 0
    revisar: int = 0
    sin_emparejar: int = 0
    ambiguos: int = 0


@dataclass
class ElementoConDeficit:
    id: str
    tipo: str
    campo: str  # "Top"/"Bottom" (viga), "Total" (columna), "Vertical"/"Horizontal" (muro), "Losa"
    as_provisto_cm2: float
    as_requerido_cm2: float
    ratio: float


@dataclass
class InformeQA:
    diseno_etabs_actualizado: bool
    resumen_por_tipo: Dict[str, ResumenTipo] = field(default_factory=dict)
    elementos_sin_emparejar: List[str] = field(default_factory=list)
    elementos_ambiguos: List[str] = field(default_factory=list)
    elementos_con_deficit: List[ElementoConDeficit] = field(default_factory=list)
    elementos_a_revisar: List[str] = field(default_factory=list)

    @property
    def total_elementos(self) -> int:
        return sum(r.total for r in self.resumen_por_tipo.values())

    @property
    def hay_alertas_criticas(self) -> bool:
        """True si hay algo que deberia detener la entrega antes de tiempo:
        un deficit real de acero (que no deberia ocurrir nunca, dado que
        bar_selection garantiza cobertura -- si aparece, es senal de un
        error en el motor NSR-10) o un diseno de ETABS desactualizado."""
        return bool(self.elementos_con_deficit) or not self.diseno_etabs_actualizado
