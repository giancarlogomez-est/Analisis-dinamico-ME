"""Funciones de extraccion de alto nivel: toman filas ya leidas de las
tablas de ETABS (via tablas.leer_tabla_cruda, o cualquier fuente que
entregue List[Dict[str, str]], incluidos datos de prueba) y las convierten
en las estructuras de modelo_datos.py.

Estas funciones NO llaman directamente al OAPI -- reciben las filas ya
leidas, precisamente para poder probarlas sin necesidad de tener ETABS
abierto. La unica dependencia de ETABS es indirecta, a traves del
contenido y nombres de columna de esas filas (ver mapeo.py).
"""

from collections import defaultdict
from typing import Dict, List, Sequence

from . import mapeo
from .modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga, EstacionViga


def _num(valor) -> float:
    """Convierte a float el valor de una celda de tabla ETABS, que llega
    como texto y a veces vacio."""
    if valor in (None, ""):
        return 0.0
    return float(str(valor).replace(",", ""))


def extraer_vigas(
    filas: Sequence[Dict[str, str]],
    geometria_por_elemento: Dict[str, Dict[str, float]],
    factor_area_a_cm2: float = 1.0,
    mapeo_viga: Dict[str, str] = mapeo.MAPEO_VIGA,
) -> List[DatoViga]:
    """Agrupa filas de la tabla de diseno de vigas (una fila por estacion)
    en un DatoViga por elemento.

    geometria_por_elemento: {unique_name: {"b_cm", "h_cm", "fc_mpa",
    "fy_mpa"}}, obtenido de otra tabla/consulta (seccion asignada +
    material), ya que ETABS reporta eso en tablas distintas a las de
    resultados de diseno.
    factor_area_a_cm2: factor de conversion si la tabla no viene en cm2
    (p. ej. 0.01 si ETABS esta reportando en mm2).
    """
    for fila in filas:
        mapeo.validar_columnas(fila, mapeo_viga, "Concrete Beam Design")

    por_elemento: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for fila in filas:
        por_elemento[fila[mapeo_viga["unique_name"]]].append(fila)

    vigas: List[DatoViga] = []
    for unique_name, filas_elemento in por_elemento.items():
        primera = filas_elemento[0]
        geom = geometria_por_elemento.get(unique_name, {})
        estaciones = [
            EstacionViga(
                ubicacion_m=_num(f[mapeo_viga["ubicacion_m"]]),
                as_top_cm2=_num(f[mapeo_viga["as_top_cm2"]]) * factor_area_a_cm2,
                as_bottom_cm2=_num(f[mapeo_viga["as_bottom_cm2"]]) * factor_area_a_cm2,
            )
            for f in filas_elemento
        ]
        vigas.append(
            DatoViga(
                story=primera[mapeo_viga["story"]],
                label=primera[mapeo_viga["label"]],
                unique_name=unique_name,
                b_cm=geom.get("b_cm", 0.0),
                h_cm=geom.get("h_cm", 0.0),
                fc_mpa=geom.get("fc_mpa", 0.0),
                fy_mpa=geom.get("fy_mpa", 0.0),
                estaciones=sorted(estaciones, key=lambda e: e.ubicacion_m),
            )
        )
    return vigas


def extraer_columnas(
    filas: Sequence[Dict[str, str]],
    geometria_por_elemento: Dict[str, Dict[str, float]],
    factor_area_a_cm2: float = 1.0,
    mapeo_columna: Dict[str, str] = mapeo.MAPEO_COLUMNA,
) -> List[DatoColumna]:
    """Una fila por columna (ETABS reporta el As total de diseno de la
    estacion critica, no por estacion como en vigas)."""
    for fila in filas:
        mapeo.validar_columnas(fila, mapeo_columna, "Concrete Column Design")

    columnas: List[DatoColumna] = []
    for fila in filas:
        unique_name = fila[mapeo_columna["unique_name"]]
        geom = geometria_por_elemento.get(unique_name, {})
        columnas.append(
            DatoColumna(
                story=fila[mapeo_columna["story"]],
                label=fila[mapeo_columna["label"]],
                unique_name=unique_name,
                b_cm=geom.get("b_cm", 0.0),
                h_cm=geom.get("h_cm", 0.0),
                fc_mpa=geom.get("fc_mpa", 0.0),
                fy_mpa=geom.get("fy_mpa", 0.0),
                altura_libre_cm=geom.get("altura_libre_cm", 0.0),
                as_total_cm2=_num(fila[mapeo_columna["as_total_cm2"]]) * factor_area_a_cm2,
            )
        )
    return columnas


def extraer_muros(
    filas: Sequence[Dict[str, str]],
    geometria_por_elemento: Dict[str, Dict[str, float]],
    factor_area_a_cm2: float = 1.0,
    mapeo_muro: Dict[str, str] = mapeo.MAPEO_MURO,
) -> List[DatoMuro]:
    """Una fila por Pier/story (ETABS ya entrega el As vertical y
    horizontal requerido por metro para ese Pier en ese nivel)."""
    for fila in filas:
        mapeo.validar_columnas(fila, mapeo_muro, "Pier Design")

    muros: List[DatoMuro] = []
    for fila in filas:
        unique_name = fila[mapeo_muro["unique_name"]]
        geom = geometria_por_elemento.get(unique_name, {})
        muros.append(
            DatoMuro(
                story=fila[mapeo_muro["story"]],
                pier=fila[mapeo_muro["pier"]],
                unique_name=unique_name,
                espesor_cm=geom.get("espesor_cm", 0.0),
                longitud_cm=geom.get("longitud_cm", 0.0),
                fc_mpa=geom.get("fc_mpa", 0.0),
                fy_mpa=geom.get("fy_mpa", 0.0),
                as_vertical_cm2_m=_num(fila[mapeo_muro["as_vertical_cm2_m"]]) * factor_area_a_cm2,
                as_horizontal_cm2_m=_num(fila[mapeo_muro["as_horizontal_cm2_m"]]) * factor_area_a_cm2,
            )
        )
    return muros


def extraer_losas(
    filas: Sequence[Dict[str, str]],
    geometria_por_elemento: Dict[str, Dict[str, float]],
    factor_area_a_cm2: float = 1.0,
    mapeo_losa: Dict[str, str] = mapeo.MAPEO_LOSA,
) -> List[DatoLosa]:
    """Una fila por elemento shell/punto de diseno de losa."""
    for fila in filas:
        mapeo.validar_columnas(fila, mapeo_losa, "Shell Design")

    losas: List[DatoLosa] = []
    for fila in filas:
        unique_name = fila[mapeo_losa["unique_name"]]
        geom = geometria_por_elemento.get(unique_name, {})
        losas.append(
            DatoLosa(
                story=fila[mapeo_losa["story"]],
                unique_name=unique_name,
                h_cm=geom.get("h_cm", 0.0),
                fc_mpa=geom.get("fc_mpa", 0.0),
                fy_mpa=geom.get("fy_mpa", 0.0),
                as_top_x_cm2_m=_num(fila[mapeo_losa["as_top_x_cm2_m"]]) * factor_area_a_cm2,
                as_top_y_cm2_m=_num(fila[mapeo_losa["as_top_y_cm2_m"]]) * factor_area_a_cm2,
                as_bottom_x_cm2_m=_num(fila[mapeo_losa["as_bottom_x_cm2_m"]]) * factor_area_a_cm2,
                as_bottom_y_cm2_m=_num(fila[mapeo_losa["as_bottom_y_cm2_m"]]) * factor_area_a_cm2,
            )
        )
    return losas
