"""Reglas de diseno de losas macizas segun NSR-10 Titulo C: cuantia
minima por retraccion y temperatura, y espaciamiento maximo del
refuerzo.

Referencias principales:
- C.7.12.2.1 (cuantia minima de retraccion y temperatura)
- C.7.12.2.2 / C.13.3.2 (espaciamiento maximo del refuerzo)
"""

from dataclasses import dataclass, field
from typing import List

RHO_MIN_TEMPERATURA_BASE = 0.0018
RHO_MIN_TEMPERATURA_PISO = 0.0014
FY_REFERENCIA_MPA = 420.0


def rho_min_temperatura(fy_mpa: float = FY_REFERENCIA_MPA) -> float:
    """Cuantia minima de retraccion y temperatura (C.7.12.2.1). Para
    fy > 420 MPa se reduce proporcionalmente, con un piso de 0.0014."""
    if fy_mpa <= FY_REFERENCIA_MPA:
        return RHO_MIN_TEMPERATURA_BASE
    rho = RHO_MIN_TEMPERATURA_BASE * FY_REFERENCIA_MPA / fy_mpa
    return max(rho, RHO_MIN_TEMPERATURA_PISO)


def espaciamiento_max_losa_cm(h_cm: float) -> float:
    """Espaciamiento maximo del refuerzo en losas (C.7.12.2.2): el menor
    entre 3h y 45 cm (450 mm)."""
    return min(3 * h_cm, 45.0)


@dataclass
class VerificacionCuantiaLosa:
    as_requerido_cm2_m: float
    as_minimo_cm2_m: float
    as_diseno_cm2_m: float
    advertencias: List[str] = field(default_factory=list)


def verificar_cuantia_losa(
    as_requerido_cm2_m: float,
    h_cm: float,
    fy_mpa: float = FY_REFERENCIA_MPA,
) -> VerificacionCuantiaLosa:
    """Ajusta el As requerido por metro de ancho (de ETABS, diseno de
    shells) al minimo de retraccion y temperatura."""
    as_min = rho_min_temperatura(fy_mpa) * h_cm * 100.0  # cm2 por metro (100 cm)

    advertencias: List[str] = []
    as_diseno = as_requerido_cm2_m

    if as_requerido_cm2_m < as_min:
        as_diseno = as_min
        advertencias.append(
            f"As requerido ({as_requerido_cm2_m:.2f} cm2/m) < As_min retraccion/"
            f"temperatura ({as_min:.2f} cm2/m); se disena con As_min por C.7.12.2.1."
        )

    return VerificacionCuantiaLosa(
        as_requerido_cm2_m=as_requerido_cm2_m,
        as_minimo_cm2_m=as_min,
        as_diseno_cm2_m=as_diseno,
        advertencias=advertencias,
    )
