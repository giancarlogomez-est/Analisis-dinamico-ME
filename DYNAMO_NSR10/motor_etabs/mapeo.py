"""Mapeo configurable entre los nombres de columna que efectivamente
devuelve tu instalacion de ETABS y los campos que necesita el motor
NSR-10.

Los nombres de columna de las tablas de diseno de concreto cambian entre
versiones de ETABS y segun el codigo de diseno activo (tipicamente ACI
318, ya que ETABS no tiene un codigo NSR-10 nativo; NSR-10 se aplica
sobre los resultados de ACI 318 mediante el motor_nsr10). Por eso el
mapeo se deja explicito y editable aqui en vez de asumir nombres fijos.

Antes de usar en un proyecto real:
1. Ejecutar `descubrimiento.listar_tablas_disponibles(sap_model, "Concrete")`
   para confirmar el nombre exacto de cada tabla en tu version de ETABS.
2. Ejecutar `descubrimiento.previsualizar_columnas(sap_model, <table_key>)`
   y ajustar los diccionarios MAPEO_* de este archivo para que las llaves
   de la izquierda (nuestros campos) apunten al nombre de columna real
   (derecha), tal como aparece en esa version.

Los valores de este archivo son un punto de partida razonable basado en
nombres tipicos de ETABS, NO una garantia de que coincidan con tu version.
"""

from typing import Dict

MAPEO_VIGA: Dict[str, str] = {
    "story": "Story",
    "label": "Beam",
    "unique_name": "UniqueName",
    "ubicacion_m": "Location",
    "as_top_cm2": "TopArea",
    "as_bottom_cm2": "BotArea",
}

MAPEO_COLUMNA: Dict[str, str] = {
    "story": "Story",
    "label": "Column",
    "unique_name": "UniqueName",
    "as_total_cm2": "TotalArea",
}

MAPEO_MURO: Dict[str, str] = {
    "story": "Story",
    "pier": "Pier",
    "unique_name": "UniqueName",
    "as_vertical_cm2_m": "AsVertical",
    "as_horizontal_cm2_m": "AsHorizontal",
}

MAPEO_LOSA: Dict[str, str] = {
    "story": "Story",
    "unique_name": "UniqueName",
    "as_top_x_cm2_m": "AsTopDir1",
    "as_top_y_cm2_m": "AsTopDir2",
    "as_bottom_x_cm2_m": "AsBotDir1",
    "as_bottom_y_cm2_m": "AsBotDir2",
}


def validar_columnas(fila: Dict[str, str], mapeo: Dict[str, str], tabla: str) -> None:
    """Lanza KeyError con un mensaje util si a la fila le falta alguna de
    las columnas esperadas por el mapeo -- preferible a fallar en
    silencio o con un KeyError generico y poco informativo de Python."""
    faltantes = [col for col in mapeo.values() if col not in fila]
    if faltantes:
        raise KeyError(
            f"La tabla '{tabla}' no tiene las columnas esperadas {faltantes}. "
            f"Columnas disponibles: {sorted(fila.keys())}. "
            "Ajusta el diccionario de mapeo correspondiente en mapeo.py."
        )
