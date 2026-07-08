"""Extraccion de coordenadas desde ETABS (via CSI OAPI) para construir
`ElementoOrigen` (Modulo 2) a partir de los `DatoViga` / `DatoColumna` /
`DatoMuro` / `DatoLosa` que produce el Modulo 1 (motor_etabs).

Igual que motor_etabs/conexion.py, esta es la parte del Modulo 2 que NO
se puede probar sin ETABS abierto -- no tiene pruebas unitarias por esa
razon, y el "ORDEN A VERIFICAR" en las llamadas OAPI debe confirmarse
contra `ETABSv1.chm` de la version instalada (ver motor_etabs/tablas.py
para la misma advertencia).

Los puntos se devuelven en las unidades de coordenadas activas en ETABS
en el momento de la llamada (recomendado: metros, consistente con
motor_correlacion en general). Si el proyecto usa otras unidades,
convertir antes de construir los ElementoOrigen.
"""

from typing import List, Tuple

from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga

from .modelo import ElementoOrigen

Punto3D = Tuple[float, float, float]


def _coordenadas_punto(sap_model, point_name: str) -> Punto3D:
    resultado = sap_model.PointObj.GetCoordCartesian(point_name, 0.0, 0.0, 0.0)
    # ORDEN A VERIFICAR: se asume (x, y, z, ret, ...) en ese orden.
    x, y, z = resultado[0], resultado[1], resultado[2]
    return (x, y, z)


def puntos_extremos_frame(sap_model, unique_name: str) -> Tuple[Punto3D, Punto3D]:
    """Los dos puntos extremos de un objeto Frame (viga o columna) de ETABS,
    en el orden que devuelve ETABS (no garantizado que sea de izquierda a
    derecha o de base a tope -- ver punto_inicial/punto_final en
    motor_creacion, donde se ordena por Z para columnas si hace falta)."""
    resultado = sap_model.FrameObj.GetPoints(unique_name, "", "")
    # ORDEN A VERIFICAR
    point1_name, point2_name = resultado[0], resultado[1]
    return _coordenadas_punto(sap_model, point1_name), _coordenadas_punto(sap_model, point2_name)


def punto_medio_frame(sap_model, unique_name: str) -> Punto3D:
    """Punto medio de un objeto Frame (viga o columna) de ETABS, a partir
    de sus dos puntos extremos (FrameObj.GetPoints + PointObj.GetCoordCartesian)."""
    p1, p2 = puntos_extremos_frame(sap_model, unique_name)
    return ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2)


def poligono_area(sap_model, unique_name: str) -> List[Punto3D]:
    """Vertices del contorno de un objeto Area (muro/Pier o losa/Shell) de
    ETABS, en el orden en que ETABS recorre el poligono (AreaObj.GetPoints)."""
    resultado = sap_model.AreaObj.GetPoints(unique_name, 0, [])
    # ORDEN A VERIFICAR
    point_names = resultado[1]
    return [_coordenadas_punto(sap_model, nombre) for nombre in point_names]


def centroide_area(sap_model, unique_name: str) -> Punto3D:
    """Centroide aproximado de un objeto Area (muro/Pier o losa/Shell) de
    ETABS, calculado como el promedio de sus vertices.

    Es una aproximacion razonable para plantas rectangulares/regulares;
    para geometrias muy irregulares no equivale al centroide geometrico
    exacto del area (que requeriria integrar sobre el poligono)."""
    puntos = poligono_area(sap_model, unique_name)
    n = len(puntos)
    return (
        sum(p[0] for p in puntos) / n,
        sum(p[1] for p in puntos) / n,
        sum(p[2] for p in puntos) / n,
    )


def construir_origenes_vigas(sap_model, vigas: List[DatoViga]) -> List[ElementoOrigen]:
    origenes = []
    for v in vigas:
        v.punto_medio = punto_medio_frame(sap_model, v.unique_name)
        origenes.append(
            ElementoOrigen(id=v.unique_name, tipo="viga", nivel=v.story, punto=v.punto_medio, etiqueta=v.label)
        )
    return origenes


def construir_origenes_columnas(sap_model, columnas: List[DatoColumna]) -> List[ElementoOrigen]:
    origenes = []
    for c in columnas:
        c.punto_insercion = punto_medio_frame(sap_model, c.unique_name)
        origenes.append(
            ElementoOrigen(id=c.unique_name, tipo="columna", nivel=c.story, punto=c.punto_insercion, etiqueta=c.label)
        )
    return origenes


def construir_origenes_muros(sap_model, muros: List[DatoMuro]) -> List[ElementoOrigen]:
    origenes = []
    for m in muros:
        m.centroide = centroide_area(sap_model, m.unique_name)
        origenes.append(
            ElementoOrigen(id=m.unique_name, tipo="muro", nivel=m.story, punto=m.centroide, etiqueta=m.pier)
        )
    return origenes


def construir_origenes_losas(sap_model, losas: List[DatoLosa]) -> List[ElementoOrigen]:
    origenes = []
    for l in losas:
        l.centroide = centroide_area(sap_model, l.unique_name)
        origenes.append(ElementoOrigen(id=l.unique_name, tipo="losa", nivel=l.story, punto=l.centroide, etiqueta=None))
    return origenes
