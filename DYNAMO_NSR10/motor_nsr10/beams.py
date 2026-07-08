"""Reglas de diseno de vigas de concreto reforzado segun NSR-10 Titulo C
(equivalente a ACI 318). Cubre cuantias minima/maxima a flexion y
espaciamiento de estribos, incluyendo la zona de confinamiento sismico
para sistemas con capacidad especial de disipacion de energia (DES).

Referencias principales:
- C.10.5.1 (cuantia minima a flexion)
- C.10.3.5 / C.10.2.7.3 (deformacion controlada por traccion y beta1)
- C.11.4.5 (espaciamiento maximo de estribos, zona no sismica)
- C.21.3.4 (zona y espaciamiento de confinamiento en vigas DES)
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional

from .constants import DES, DMI, DMO


def beta1(fc_mpa: float) -> float:
    """Factor beta1 del bloque equivalente de esfuerzos (C.10.2.7.3)."""
    if fc_mpa <= 28:
        return 0.85
    reduccion = 0.05 * ((fc_mpa - 28) / 7.0)
    return max(0.85 - reduccion, 0.65)


def rho_min_viga(fc_mpa: float, fy_mpa: float) -> float:
    """Cuantia minima a flexion (C.10.5.1)."""
    return max(0.25 * math.sqrt(fc_mpa) / fy_mpa, 1.4 / fy_mpa)


def rho_max_viga(
    fc_mpa: float,
    fy_mpa: float,
    epsilon_t_lim: float = 0.004,
    epsilon_cu: float = 0.003,
) -> float:
    """Cuantia maxima asociada al limite de deformacion controlada por
    traccion (epsilon_t >= 0.004, C.10.3.5), obtenida por compatibilidad
    de deformaciones con el bloque rectangular equivalente."""
    b1 = beta1(fc_mpa)
    c_sobre_d = epsilon_cu / (epsilon_cu + epsilon_t_lim)
    return 0.85 * fc_mpa * b1 * c_sobre_d / fy_mpa


@dataclass
class VerificacionCuantiaViga:
    as_requerido_cm2: float
    as_minimo_cm2: float
    as_maximo_cm2: float
    as_diseno_cm2: float
    advertencias: List[str] = field(default_factory=list)


def verificar_cuantia_viga(
    as_requerido_cm2: float,
    b_cm: float,
    d_cm: float,
    fc_mpa: float,
    fy_mpa: float,
) -> VerificacionCuantiaViga:
    """Ajusta el As requerido (de ETABS) a los limites normativos de la
    seccion, y devuelve advertencias si el resultado requiere cambiar la
    seccion (deficit por debajo de As_min o exceso por encima de As_max)."""
    as_min = rho_min_viga(fc_mpa, fy_mpa) * b_cm * d_cm
    as_max = rho_max_viga(fc_mpa, fy_mpa) * b_cm * d_cm

    advertencias: List[str] = []
    as_diseno = as_requerido_cm2

    if as_requerido_cm2 < as_min:
        as_diseno = as_min
        advertencias.append(
            f"As requerido ({as_requerido_cm2:.2f} cm2) < As_min ({as_min:.2f} cm2); "
            "se disena con As_min por cuantia minima C.10.5.1."
        )
    if as_requerido_cm2 > as_max:
        advertencias.append(
            f"As requerido ({as_requerido_cm2:.2f} cm2) > As_max ({as_max:.2f} cm2); "
            "la seccion no cumple el limite de deformacion controlada por traccion, "
            "se requiere aumentar la seccion o usar refuerzo a compresion."
        )

    return VerificacionCuantiaViga(
        as_requerido_cm2=as_requerido_cm2,
        as_minimo_cm2=as_min,
        as_maximo_cm2=as_max,
        as_diseno_cm2=as_diseno,
        advertencias=advertencias,
    )


def longitud_confinamiento_viga_cm(h_cm: float) -> float:
    """Longitud de la zona de confinamiento sismico medida desde la cara
    del apoyo (C.21.3.4.1): 2h."""
    return 2 * h_cm


def espaciamiento_max_estribos_viga_cm(
    d_cm: float,
    nivel_disipacion: str = DES,
    en_zona_confinamiento: bool = False,
    db_long_min_cm: Optional[float] = None,
    db_estribo_cm: Optional[float] = None,
) -> float:
    """Espaciamiento maximo de estribos.

    - Zona central / sistemas sin capacidad especial: min(d/2, 60 cm),
      version simplificada de C.11.4.5 asumiendo Vs <= Vc (no reemplaza el
      chequeo de resistencia a cortante que ya hace ETABS).
    - Zona de confinamiento sismico en vigas DES (C.21.3.4.2):
      min(d/4, 8*db_long_min, 24*db_estribo, 30 cm).
    """
    if en_zona_confinamiento and nivel_disipacion == DES:
        candidatos = [d_cm / 4, 30.0]
        if db_long_min_cm:
            candidatos.append(8 * db_long_min_cm)
        if db_estribo_cm:
            candidatos.append(24 * db_estribo_cm)
        return min(candidatos)

    if en_zona_confinamiento and nivel_disipacion == DMO:
        # DMO: requisito de confinamiento simplificado, mas laxo que DES
        # (referencia C.21.4 para porticos DMO). Se recomienda validar
        # contra el caso especifico del proyecto antes de uso en produccion.
        return min(d_cm / 4, 20.0)

    return min(d_cm / 2, 60.0)
