"""Utilidades de desarrollo para descubrir, contra un ETABS real, los
nombres exactos de tablas y columnas disponibles -- necesarios para
completar `mapeo.py` antes de usar la extraccion en un proyecto real.

Como `tablas.py`, la parte de desempaquetado del resultado COM esta
marcada como "a verificar" porque no hay ETABS instalado en esta sesion
para confirmar el orden exacto.
"""

from typing import List

from .tablas import leer_tabla_cruda


def listar_tablas_disponibles(sap_model, filtro: str = "") -> List[str]:
    """Devuelve las llaves de tabla disponibles en el modelo, opcionalmente
    filtradas por una subcadena (ej. 'Concrete', 'Pier', 'Shell').

    Uso tipico antes de programar el mapeo real:
        tablas = listar_tablas_disponibles(sap_model, "Concrete Beam")
        print(tablas)
    """
    field_key_list: List[str] = []
    group_name = ""
    table_key_list: List[str] = []

    resultado = sap_model.DatabaseTables.GetAvailableTables(table_key_list, group_name, field_key_list)
    # ORDEN A VERIFICAR (ver nota en tablas.leer_tabla_cruda).
    table_key_list = resultado[0]
    ret = resultado[-1]
    if ret != 0:
        raise RuntimeError(f"GetAvailableTables devolvio codigo de error {ret}")

    if filtro:
        return [t for t in table_key_list if filtro.lower() in t.lower()]
    return list(table_key_list)


def previsualizar_columnas(sap_model, table_key: str, n_filas: int = 3):
    """Trae las primeras filas de una tabla para inspeccionar sus columnas
    reales y poder ajustar `mapeo.py` en consecuencia."""
    filas = leer_tabla_cruda(sap_model, table_key)
    return filas[:n_filas]
