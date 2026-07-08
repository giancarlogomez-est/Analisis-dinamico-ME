"""Reglas de diseno de muros estructurales (muros de corte) segun NSR-10
Titulo C, para muros especiales (DES).

Referencias principales:
- C.21.9.2 (cuantia minima distribuida horizontal/vertical y criterio
  de doble capa)
- C.21.9.6 (elementos de borde) -- NO se calcula en este modulo: la
  necesidad de elemento de borde depende de la profundidad del eje
  neutro bajo la combinacion sismica, dato que debe traerse de ETABS
  (Pier Design). Este modulo solo deja la bandera para revision manual.

Advertencia de alcance: el refuerzo de muros es el punto del motor con
mayor simplificacion. Se recomienda validar cada resultado contra el
diseno detallado antes de usarlo en produccion.
"""

from dataclasses import dataclass, field
from typing import List, Optional

RHO_MIN_MURO_ESPECIAL = 0.0025
ESPACIAMIENTO_MAX_MURO_CM = 45.0
ESPESOR_LIMITE_DOS_CAPAS_CM = 25.0


def requiere_dos_capas(espesor_cm: float) -> bool:
    """Criterio simplificado de doble capa de refuerzo (C.21.9.2.2):
    se exigen dos capas cuando el espesor del muro supera 25 cm (250 mm).
    ETABS tambien puede exigir doble capa por cortante (Vu > limite);
    ese chequeo adicional no esta cubierto aqui y debe revisarse aparte.
    """
    return espesor_cm > ESPESOR_LIMITE_DOS_CAPAS_CM


@dataclass
class VerificacionCuantiaMuro:
    as_requerido_cm2_m: float
    as_minimo_cm2_m: float
    as_diseno_cm2_m: float
    dos_capas: bool
    advertencias: List[str] = field(default_factory=list)


def verificar_cuantia_muro(
    as_requerido_cm2_m: float,
    espesor_cm: float,
    direccion: str = "vertical",
) -> VerificacionCuantiaMuro:
    """Ajusta el As requerido por metro (vertical u horizontal, de
    ETABS Pier Design) a la cuantia minima de muros especiales
    (C.21.9.2.1: 0.0025 en ambas direcciones)."""
    as_min = RHO_MIN_MURO_ESPECIAL * espesor_cm * 100.0  # cm2 por metro

    advertencias: List[str] = []
    as_diseno = as_requerido_cm2_m

    if as_requerido_cm2_m < as_min:
        as_diseno = as_min
        advertencias.append(
            f"As {direccion} requerido ({as_requerido_cm2_m:.2f} cm2/m) < As_min "
            f"0.25% ({as_min:.2f} cm2/m); se disena con As_min por C.21.9.2.1."
        )

    return VerificacionCuantiaMuro(
        as_requerido_cm2_m=as_requerido_cm2_m,
        as_minimo_cm2_m=as_min,
        as_diseno_cm2_m=as_diseno,
        dos_capas=requiere_dos_capas(espesor_cm),
        advertencias=advertencias,
    )


def necesita_elemento_borde_revision_manual(
    profundidad_eje_neutro_cm: Optional[float] = None,
) -> str:
    """No calcula la necesidad de elemento de borde (C.21.9.6): siempre
    devuelve una bandera de revision manual, salvo que se provea la
    profundidad del eje neutro (dato de ETABS Pier Design) en cuyo caso
    igual se recomienda verificacion manual del detallado."""
    if profundidad_eje_neutro_cm is None:
        return (
            "Revision manual requerida: no se recibio profundidad del eje "
            "neutro; no es posible evaluar C.21.9.6 automaticamente."
        )
    return (
        f"Revision manual requerida: c={profundidad_eje_neutro_cm:.1f} cm recibido, "
        "pero el detallado de elementos de borde (C.21.9.6) no esta automatizado "
        "en este motor."
    )
