"""Puebla la geometria completa (puntos extremos / contorno) que necesita
el Modulo 0 sobre los `Dato*` que ya produjo el Modulo 1 (motor_etabs), a
partir de las funciones de bajo nivel de `motor_correlacion.etabs_geometria`
(`puntos_extremos_frame`, `poligono_area`).

Igual que el resto de las capas que llaman al CSI OAPI directamente, no
tiene pruebas unitarias en esta sesion (no hay ETABS instalado) -- ver el
mismo aviso de "ORDEN A VERIFICAR" en `motor_correlacion/etabs_geometria.py`.
"""

from typing import List

from motor_correlacion.etabs_geometria import poligono_area, puntos_extremos_frame
from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga


def poblar_geometria_vigas(sap_model, vigas: List[DatoViga]) -> None:
    for v in vigas:
        v.punto_inicial, v.punto_final = puntos_extremos_frame(sap_model, v.unique_name)


def poblar_geometria_columnas(sap_model, columnas: List[DatoColumna]) -> None:
    """Puntos extremos de la columna, ordenados de base a tope por
    coordenada Z -- a diferencia de vigas, para una columna el orden
    base/tope importa al crear el FamilyInstance en Revit (columnas
    estructurales se ubican de nivel base a nivel superior)."""
    for c in columnas:
        p1, p2 = puntos_extremos_frame(sap_model, c.unique_name)
        c.punto_inicial, c.punto_final = (p1, p2) if p1[2] <= p2[2] else (p2, p1)


def poblar_geometria_muros(sap_model, muros: List[DatoMuro]) -> None:
    for m in muros:
        m.contorno = poligono_area(sap_model, m.unique_name)


def poblar_geometria_losas(sap_model, losas: List[DatoLosa]) -> None:
    for l in losas:
        l.contorno = poligono_area(sap_model, l.unique_name)
