"""Punto de entrada de alto nivel del Modulo 1: conecta con ETABS, lee las
tablas de diseno y devuelve las estructuras de modelo_datos.py listas
para el Modulo 2 (correlacion con Revit).

Las llaves de tabla (TABLA_*) son un punto de partida basado en nombres
tipicos de ETABS -- CONFIRMAR con
`descubrimiento.listar_tablas_disponibles(sap_model, "Concrete")` (y
"Pier", "Shell") antes de usar en un proyecto real, porque cambian segun
version de ETABS y el codigo de diseno activo (ACI 318 XX).

Esta funcion no tiene pruebas unitarias porque depende de un ETABS real
abierto; la logica que si esta probada (parseo, mapeo, extraccion) vive
en tablas.py / mapeo.py / extraccion.py y se ejercita aqui tal cual.
"""

from typing import Dict, List

from . import extraccion, tablas
from .modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga

TABLA_VIGAS = "Concrete Beam Design Summary"
TABLA_COLUMNAS = "Concrete Column Design Summary"
TABLA_MUROS = "Pier Design Summary"
TABLA_LOSAS = "Shell Design Summary"


def extraer_todo(
    sap_model,
    geometria_vigas: Dict[str, Dict[str, float]],
    geometria_columnas: Dict[str, Dict[str, float]],
    geometria_muros: Dict[str, Dict[str, float]],
    geometria_losas: Dict[str, Dict[str, float]],
    factor_area_a_cm2: float = 1.0,
) -> Dict[str, List]:
    """Lee las cuatro tablas de diseno y devuelve un diccionario con las
    listas de DatoViga / DatoColumna / DatoMuro / DatoLosa.

    Los diccionarios de geometria (b_cm, h_cm, fc_mpa, fy_mpa, etc. por
    unique_name) deben construirse aparte a partir de las tablas de
    "Frame Section Assignments" / "Area Section Assignments" y de
    materiales, o de un levantamiento manual del proyecto -- ETABS no
    incluye esos datos en las tablas de resultados de diseno.
    """
    filas_vigas = tablas.leer_tabla_cruda(sap_model, TABLA_VIGAS)
    filas_columnas = tablas.leer_tabla_cruda(sap_model, TABLA_COLUMNAS)
    filas_muros = tablas.leer_tabla_cruda(sap_model, TABLA_MUROS)
    filas_losas = tablas.leer_tabla_cruda(sap_model, TABLA_LOSAS)

    return {
        "vigas": extraccion.extraer_vigas(filas_vigas, geometria_vigas, factor_area_a_cm2),
        "columnas": extraccion.extraer_columnas(filas_columnas, geometria_columnas, factor_area_a_cm2),
        "muros": extraccion.extraer_muros(filas_muros, geometria_muros, factor_area_a_cm2),
        "losas": extraccion.extraer_losas(filas_losas, geometria_losas, factor_area_a_cm2),
    }
