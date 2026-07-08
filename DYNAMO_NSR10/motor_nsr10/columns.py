"""Reglas de diseno de columnas de concreto reforzado segun NSR-10
Titulo C. Cubre cuantia minima/maxima y confinamiento sismico para
columnas de porticos DES.

Referencias principales:
- C.10.9.1 (cuantia minima y maxima de refuerzo longitudinal)
- C.21.6.4 (longitud y espaciamiento de la zona de confinamiento, lo)
"""

from dataclasses import dataclass, field
from typing import List, Optional

from .constants import DES, DMI, DMO

RHO_MIN_COLUMNA = 0.01
RHO_MAX_COLUMNA = 0.04
RHO_MAX_COLUMNA_EMPALME = 0.06


@dataclass
class VerificacionCuantiaColumna:
    as_requerido_cm2: float
    as_minimo_cm2: float
    as_maximo_cm2: float
    as_diseno_cm2: float
    advertencias: List[str] = field(default_factory=list)


def verificar_cuantia_columna(
    as_requerido_cm2: float,
    b_cm: float,
    h_cm: float,
) -> VerificacionCuantiaColumna:
    """Ajusta el As total requerido (de ETABS) a los limites de cuantia
    de columna (C.10.9.1) sobre el area bruta de la seccion."""
    area_bruta = b_cm * h_cm
    as_min = RHO_MIN_COLUMNA * area_bruta
    as_max = RHO_MAX_COLUMNA * area_bruta

    advertencias: List[str] = []
    as_diseno = as_requerido_cm2

    if as_requerido_cm2 < as_min:
        as_diseno = as_min
        advertencias.append(
            f"As requerido ({as_requerido_cm2:.2f} cm2) < As_min 1% Ag "
            f"({as_min:.2f} cm2); se disena con As_min por C.10.9.1."
        )
    if as_requerido_cm2 > as_max:
        advertencias.append(
            f"As requerido ({as_requerido_cm2:.2f} cm2) > As_max 4% Ag "
            f"({as_max:.2f} cm2); revisar seccion, esta cuantia es "
            "constructivamente dificil y puede requerir aumentar la seccion."
        )

    return VerificacionCuantiaColumna(
        as_requerido_cm2=as_requerido_cm2,
        as_minimo_cm2=as_min,
        as_maximo_cm2=as_max,
        as_diseno_cm2=as_diseno,
        advertencias=advertencias,
    )


def longitud_confinamiento_columna_cm(h_mayor_cm: float, altura_libre_cm: float) -> float:
    """Longitud lo de la zona de confinamiento en cada extremo de la
    columna (C.21.6.4.1): el mayor entre h/6, la mayor dimension de la
    seccion, y 45 cm (450 mm)."""
    return max(altura_libre_cm / 6.0, h_mayor_cm, 45.0)


def espaciamiento_confinamiento_columna_cm(
    db_long_min_cm: float,
    dimension_min_nucleo_cm: Optional[float] = None,
    hx_cm: Optional[float] = None,
    nivel_disipacion: str = DES,
) -> float:
    """Espaciamiento maximo de estribos/zunchos en la zona de
    confinamiento de columnas DES (C.21.6.4.3): el menor entre
    6*db_long, 1/4 de la menor dimension del nucleo, y
    so = 100 + (350 - hx)/3 mm (equivalente en cm: 10 + (35-hx_cm)/3),
    limitado entre 10 y 15 cm.

    Para DMO/DMI se aplica un criterio simplificado y mas laxo; se
    recomienda validar contra el capitulo especifico del proyecto.
    """
    if nivel_disipacion != DES:
        # DMO/DMI: criterio simplificado, sin exigencia estricta de so.
        candidatos = [6 * db_long_min_cm]
        if dimension_min_nucleo_cm:
            candidatos.append(dimension_min_nucleo_cm / 4)
        candidatos.append(15.0)
        return min(candidatos)

    candidatos = [6 * db_long_min_cm]
    if dimension_min_nucleo_cm:
        candidatos.append(dimension_min_nucleo_cm / 4)
    if hx_cm is not None:
        so = 10.0 + (35.0 - hx_cm) / 3.0
        so_limitado = min(max(so, 10.0), 15.0)
        candidatos.append(so_limitado)

    return min(candidatos)
