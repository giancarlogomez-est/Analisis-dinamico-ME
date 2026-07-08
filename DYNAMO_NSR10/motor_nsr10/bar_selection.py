"""Seleccion practica de combinaciones de barras (numero + diametro) que
cumplen un area de acero requerida, respetando separacion libre minima
(C.7.6.1) y un numero maximo de capas.

Este modulo NO decide cuantias minimas/maximas (eso es responsabilidad de
beams.py / columns.py / slabs.py / walls.py); solo resuelve el problema de
"como distribuyo este As_requerido en barras reales disponibles".
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional

from .constants import (
    CATALOGO_BARRAS,
    ESPACIAMIENTO_LIBRE_MIN_CM,
    ORDEN_BARRAS_LONGITUDINALES,
)


@dataclass(frozen=True)
class OpcionBarras:
    designacion: str
    numero_barras: int
    capas: int
    area_provista_cm2: float
    area_requerida_cm2: float

    @property
    def exceso_cm2(self) -> float:
        return self.area_provista_cm2 - self.area_requerida_cm2

    @property
    def cumple(self) -> bool:
        return self.area_provista_cm2 + 1e-9 >= self.area_requerida_cm2


def barras_por_capa(
    ancho_disponible_cm: float,
    diametro_barra_cm: float,
    recubrimiento_cm: float = 4.0,
    diametro_estribo_cm: float = 0.95,
    espaciamiento_libre_min_cm: float = ESPACIAMIENTO_LIBRE_MIN_CM,
) -> int:
    """Numero maximo de barras de un diametro dado que caben en una capa,
    dado el ancho de la seccion, el recubrimiento y el estribo que las envuelve.

    Verificacion preliminar de constructibilidad para efectos de
    planeacion; no reemplaza el detallado final del plano estructural.
    """
    ancho_util_cm = ancho_disponible_cm - 2 * (recubrimiento_cm + diametro_estribo_cm)
    if ancho_util_cm <= 0:
        return 0
    paso = diametro_barra_cm + espaciamiento_libre_min_cm
    n_max = math.floor((ancho_util_cm + espaciamiento_libre_min_cm) / paso)
    return max(n_max, 0)


def seleccionar_barras(
    area_requerida_cm2: float,
    ancho_disponible_cm: float,
    recubrimiento_cm: float = 4.0,
    diametro_estribo_cm: float = 0.95,
    numero_minimo_barras: int = 2,
    max_capas: int = 2,
    catalogo_orden: Optional[List[str]] = None,
) -> List[OpcionBarras]:
    """Devuelve las combinaciones (designacion, numero de barras) factibles
    que cubren area_requerida_cm2, ordenadas de mejor a peor (menos capas,
    luego menor exceso de acero). La primera opcion de la lista es la
    recomendada.

    Lanza ValueError si ninguna combinacion del catalogo cabe en el ancho
    disponible dentro del limite de capas indicado.
    """
    if area_requerida_cm2 <= 0:
        raise ValueError("area_requerida_cm2 debe ser mayor que cero")

    orden = catalogo_orden or ORDEN_BARRAS_LONGITUDINALES
    opciones: List[OpcionBarras] = []

    for designacion in orden:
        barra = CATALOGO_BARRAS[designacion]
        n_por_capa = barras_por_capa(
            ancho_disponible_cm,
            barra.diametro_cm,
            recubrimiento_cm,
            diametro_estribo_cm,
        )
        if n_por_capa < numero_minimo_barras and n_por_capa < 1:
            continue

        n_min_por_area = math.ceil(area_requerida_cm2 / barra.area_cm2)
        n_total = max(n_min_por_area, numero_minimo_barras)

        capas_necesarias = math.ceil(n_total / n_por_capa) if n_por_capa > 0 else math.inf
        if capas_necesarias > max_capas:
            continue

        area_provista = n_total * barra.area_cm2
        opciones.append(
            OpcionBarras(
                designacion=designacion,
                numero_barras=n_total,
                capas=capas_necesarias,
                area_provista_cm2=area_provista,
                area_requerida_cm2=area_requerida_cm2,
            )
        )

    if not opciones:
        raise ValueError(
            "Ninguna combinacion del catalogo cubre "
            f"{area_requerida_cm2:.2f} cm2 en un ancho de {ancho_disponible_cm} cm "
            f"dentro de {max_capas} capa(s). Revisar dimensiones de la seccion."
        )

    opciones.sort(key=lambda o: (o.capas, o.exceso_cm2))
    return opciones
