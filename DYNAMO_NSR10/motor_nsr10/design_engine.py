"""Orquestador del motor NSR-10: integra la seleccion de barras
(bar_selection.py) con las reglas por tipo de elemento (beams.py,
columns.py, slabs.py, walls.py) y entrega un resultado unico por
elemento, con la barra recomendada y la lista de advertencias.

Este modulo recibe datos ya extraidos de ETABS (As requerido, geometria,
materiales) -- no se conecta a ETABS ni a Revit. Esa integracion
corresponde a los Modulos 1, 2, 4 y 5 del plan general (ver
PLAN_SCRIPT_DYNAMO_ETABS_NSR10.md).
"""

from dataclasses import dataclass, field
from typing import List, Optional

from . import bar_selection, beams, columns, slabs, walls
from .constants import DES

CATALOGO_LOSAS_MUROS = ["#3", "#4", "#5", "#6"]


@dataclass
class ResultadoViga:
    verificacion_top: beams.VerificacionCuantiaViga
    verificacion_bottom: beams.VerificacionCuantiaViga
    barras_top: bar_selection.OpcionBarras
    barras_bottom: bar_selection.OpcionBarras
    espaciamiento_estribos_confinamiento_cm: float
    espaciamiento_estribos_central_cm: float
    advertencias: List[str] = field(default_factory=list)


def disenar_viga(
    as_req_top_cm2: float,
    as_req_bottom_cm2: float,
    b_cm: float,
    d_cm: float,
    h_cm: float,
    fc_mpa: float,
    fy_mpa: float,
    recubrimiento_cm: float = 4.0,
    diametro_estribo_cm: float = 0.95,
    nivel_disipacion: str = DES,
) -> ResultadoViga:
    verificacion_top = beams.verificar_cuantia_viga(as_req_top_cm2, b_cm, d_cm, fc_mpa, fy_mpa)
    verificacion_bottom = beams.verificar_cuantia_viga(as_req_bottom_cm2, b_cm, d_cm, fc_mpa, fy_mpa)

    barras_top = bar_selection.seleccionar_barras(
        verificacion_top.as_diseno_cm2, b_cm, recubrimiento_cm, diametro_estribo_cm
    )[0]
    barras_bottom = bar_selection.seleccionar_barras(
        verificacion_bottom.as_diseno_cm2, b_cm, recubrimiento_cm, diametro_estribo_cm
    )[0]

    db_long_min_cm = min(
        _diametro_de(barras_top.designacion),
        _diametro_de(barras_bottom.designacion),
    )

    espaciamiento_confinamiento = beams.espaciamiento_max_estribos_viga_cm(
        d_cm,
        nivel_disipacion=nivel_disipacion,
        en_zona_confinamiento=True,
        db_long_min_cm=db_long_min_cm,
        db_estribo_cm=diametro_estribo_cm,
    )
    espaciamiento_central = beams.espaciamiento_max_estribos_viga_cm(
        d_cm, nivel_disipacion=nivel_disipacion, en_zona_confinamiento=False
    )

    advertencias = list(verificacion_top.advertencias) + list(verificacion_bottom.advertencias)

    return ResultadoViga(
        verificacion_top=verificacion_top,
        verificacion_bottom=verificacion_bottom,
        barras_top=barras_top,
        barras_bottom=barras_bottom,
        espaciamiento_estribos_confinamiento_cm=espaciamiento_confinamiento,
        espaciamiento_estribos_central_cm=espaciamiento_central,
        advertencias=advertencias,
    )


@dataclass
class ResultadoColumna:
    verificacion: columns.VerificacionCuantiaColumna
    barras: bar_selection.OpcionBarras
    longitud_confinamiento_cm: float
    espaciamiento_confinamiento_cm: float
    advertencias: List[str] = field(default_factory=list)
    notas: List[str] = field(default_factory=list)


def disenar_columna(
    as_req_total_cm2: float,
    b_cm: float,
    h_cm: float,
    altura_libre_cm: float,
    fc_mpa: float,
    fy_mpa: float,
    recubrimiento_cm: float = 4.0,
    diametro_estribo_cm: float = 0.95,
    nivel_disipacion: str = DES,
) -> ResultadoColumna:
    verificacion = columns.verificar_cuantia_columna(as_req_total_cm2, b_cm, h_cm)

    ancho_disponible_cm = min(b_cm, h_cm)
    barras = bar_selection.seleccionar_barras(
        verificacion.as_diseno_cm2,
        ancho_disponible_cm,
        recubrimiento_cm,
        diametro_estribo_cm,
        numero_minimo_barras=4,
    )[0]
    # Nota informativa permanente (no es una advertencia de diseno: aplica
    # siempre, incluso cuando la cuantia esta perfectamente en rango, por
    # lo que se guarda aparte para no ensuciar Estado_Diseno en el Modulo 4).
    notas = [
        "La distribucion perimetral de las barras (numero por cara) no se "
        "calcula automaticamente; verificar en Revit que la cantidad total "
        f"({barras.numero_barras} x {barras.designacion}) se reparta simetricamente."
    ]
    advertencias = list(verificacion.advertencias)

    db_long_cm = _diametro_de(barras.designacion)
    dimension_min_nucleo_cm = ancho_disponible_cm - 2 * recubrimiento_cm

    longitud_confinamiento = columns.longitud_confinamiento_columna_cm(
        max(b_cm, h_cm), altura_libre_cm
    )
    espaciamiento_confinamiento = columns.espaciamiento_confinamiento_columna_cm(
        db_long_cm,
        dimension_min_nucleo_cm=dimension_min_nucleo_cm,
        nivel_disipacion=nivel_disipacion,
    )

    return ResultadoColumna(
        verificacion=verificacion,
        barras=barras,
        longitud_confinamiento_cm=longitud_confinamiento,
        espaciamiento_confinamiento_cm=espaciamiento_confinamiento,
        advertencias=advertencias,
        notas=notas,
    )


@dataclass
class ResultadoLosa:
    verificacion: slabs.VerificacionCuantiaLosa
    barras_por_metro: bar_selection.OpcionBarras
    espaciamiento_max_cm: float
    advertencias: List[str] = field(default_factory=list)


def disenar_losa(
    as_req_cm2_m: float,
    h_cm: float,
    fy_mpa: float = 420.0,
    recubrimiento_cm: float = 2.5,
) -> ResultadoLosa:
    verificacion = slabs.verificar_cuantia_losa(as_req_cm2_m, h_cm, fy_mpa)
    barras = bar_selection.seleccionar_barras(
        verificacion.as_diseno_cm2_m,
        ancho_disponible_cm=100.0,
        recubrimiento_cm=recubrimiento_cm,
        diametro_estribo_cm=0.0,
        catalogo_orden=CATALOGO_LOSAS_MUROS,
    )[0]
    espaciamiento_max = slabs.espaciamiento_max_losa_cm(h_cm)

    return ResultadoLosa(
        verificacion=verificacion,
        barras_por_metro=barras,
        espaciamiento_max_cm=espaciamiento_max,
        advertencias=list(verificacion.advertencias),
    )


@dataclass
class ResultadoMuro:
    verificacion_vertical: walls.VerificacionCuantiaMuro
    verificacion_horizontal: walls.VerificacionCuantiaMuro
    barras_vertical_por_metro: bar_selection.OpcionBarras
    barras_horizontal_por_metro: bar_selection.OpcionBarras
    dos_capas: bool
    nota_elemento_borde: str
    advertencias: List[str] = field(default_factory=list)


def disenar_muro(
    as_req_vertical_cm2_m: float,
    as_req_horizontal_cm2_m: float,
    espesor_cm: float,
    recubrimiento_cm: float = 2.5,
    profundidad_eje_neutro_cm: Optional[float] = None,
) -> ResultadoMuro:
    verificacion_vertical = walls.verificar_cuantia_muro(as_req_vertical_cm2_m, espesor_cm, "vertical")
    verificacion_horizontal = walls.verificar_cuantia_muro(as_req_horizontal_cm2_m, espesor_cm, "horizontal")

    barras_vertical = bar_selection.seleccionar_barras(
        verificacion_vertical.as_diseno_cm2_m,
        ancho_disponible_cm=100.0,
        recubrimiento_cm=recubrimiento_cm,
        diametro_estribo_cm=0.0,
        catalogo_orden=CATALOGO_LOSAS_MUROS,
    )[0]
    barras_horizontal = bar_selection.seleccionar_barras(
        verificacion_horizontal.as_diseno_cm2_m,
        ancho_disponible_cm=100.0,
        recubrimiento_cm=recubrimiento_cm,
        diametro_estribo_cm=0.0,
        catalogo_orden=CATALOGO_LOSAS_MUROS,
    )[0]

    # nota_borde es informativa permanente (siempre pide revision manual,
    # ver walls.necesita_elemento_borde_revision_manual), por eso queda
    # solo en nota_elemento_borde y no dentro de advertencias.
    nota_borde = walls.necesita_elemento_borde_revision_manual(profundidad_eje_neutro_cm)
    advertencias = list(verificacion_vertical.advertencias) + list(verificacion_horizontal.advertencias)

    return ResultadoMuro(
        verificacion_vertical=verificacion_vertical,
        verificacion_horizontal=verificacion_horizontal,
        barras_vertical_por_metro=barras_vertical,
        barras_horizontal_por_metro=barras_horizontal,
        dos_capas=walls.requiere_dos_capas(espesor_cm),
        nota_elemento_borde=nota_borde,
        advertencias=advertencias,
    )


def _diametro_de(designacion: str) -> float:
    from .constants import CATALOGO_BARRAS

    return CATALOGO_BARRAS[designacion].diametro_cm
