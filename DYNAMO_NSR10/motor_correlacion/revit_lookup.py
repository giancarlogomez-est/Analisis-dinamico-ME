"""Extraccion de `ElementoDestino` (Modulo 2) desde un documento de Revit,
para usarse dentro de un nodo Python de Dynamo.

Esta es la parte del Modulo 2 que NO se puede probar sin Revit/Dynamo
abiertos -- no tiene pruebas unitarias por esa razon. Las llamadas a la
API de Revit (categorias, `Location`, parametro `Mark`, nombre de
`Level`) son estables y bien documentadas, pero conviene validar cada
funcion contra el modelo real del proyecto antes de confiar en el
resultado, en particular:

- Los muros estructurales pueden no estar marcados con `Structural=True`
  en todos los proyectos; ajustar el filtro si hace falta.
- La geometria de losas (Floor) no tiene `Location` simple como vigas o
  columnas; se usa el centroide de su solido, que puede requerir mas de
  una llamada si el Floor tiene huecos o formas complejas.
- Revit siempre trabaja internamente en pies (ft), sin importar las
  unidades de visualizacion del proyecto -- por eso se convierte a
  metros explicitamente (PIES_A_METROS) en cada punto extraido.
"""

from typing import List, Optional

from .modelo import ElementoDestino

PIES_A_METROS = 0.3048


def _mark(elemento) -> Optional[str]:
    parametro = elemento.LookupParameter("Mark")
    if parametro is None:
        return None
    return parametro.AsString()


def _nombre_nivel(doc, level_id) -> str:
    nivel = doc.GetElement(level_id)
    return nivel.Name if nivel else ""


def _punto_desde_location_curve(location) -> "tuple[float, float, float]":
    inicio = location.Curve.GetEndPoint(0)
    fin = location.Curve.GetEndPoint(1)
    return (
        (inicio.X + fin.X) / 2 * PIES_A_METROS,
        (inicio.Y + fin.Y) / 2 * PIES_A_METROS,
        (inicio.Z + fin.Z) / 2 * PIES_A_METROS,
    )


def _punto_desde_location_point(location) -> "tuple[float, float, float]":
    p = location.Point
    return (p.X * PIES_A_METROS, p.Y * PIES_A_METROS, p.Z * PIES_A_METROS)


def obtener_vigas_revit(doc) -> List[ElementoDestino]:
    from Autodesk.Revit.DB import BuiltInCategory, FilteredElementCollector

    elementos = []
    coleccion = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_StructuralFraming)
        .WhereElementIsNotElementType()
    )
    for e in coleccion:
        punto = _punto_desde_location_curve(e.Location)
        elementos.append(
            ElementoDestino(
                id=str(e.Id.IntegerValue),
                tipo="viga",
                nivel=_nombre_nivel(doc, e.LevelId),
                punto=punto,
                etiqueta=_mark(e),
            )
        )
    return elementos


def obtener_columnas_revit(doc) -> List[ElementoDestino]:
    from Autodesk.Revit.DB import BuiltInCategory, FilteredElementCollector

    elementos = []
    coleccion = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_StructuralColumns)
        .WhereElementIsNotElementType()
    )
    for e in coleccion:
        location = e.Location
        # Las columnas verticales suelen tener LocationPoint; las
        # inclinadas pueden tener LocationCurve. Verificar en el proyecto.
        if hasattr(location, "Point"):
            punto = _punto_desde_location_point(location)
        else:
            punto = _punto_desde_location_curve(location)
        elementos.append(
            ElementoDestino(
                id=str(e.Id.IntegerValue),
                tipo="columna",
                nivel=_nombre_nivel(doc, e.LevelId),
                punto=punto,
                etiqueta=_mark(e),
            )
        )
    return elementos


def obtener_muros_revit(doc, solo_estructurales: bool = True) -> List[ElementoDestino]:
    from Autodesk.Revit.DB import BuiltInCategory, FilteredElementCollector

    elementos = []
    coleccion = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_Walls)
        .WhereElementIsNotElementType()
    )
    for e in coleccion:
        if solo_estructurales and not getattr(e, "StructuralUsage", None):
            continue
        punto = _punto_desde_location_curve(e.Location)
        elementos.append(
            ElementoDestino(
                id=str(e.Id.IntegerValue),
                tipo="muro",
                nivel=_nombre_nivel(doc, e.LevelId),
                punto=punto,
                etiqueta=_mark(e),
            )
        )
    return elementos


def obtener_losas_revit(doc) -> List[ElementoDestino]:
    from Autodesk.Revit.DB import BuiltInCategory, FilteredElementCollector, Options

    elementos = []
    coleccion = (
        FilteredElementCollector(doc)
        .OfCategory(BuiltInCategory.OST_Floors)
        .WhereElementIsNotElementType()
    )
    opciones = Options()
    for e in coleccion:
        geometria = e.get_Geometry(opciones)
        centroide = None
        for objeto_geom in geometria:
            solido = getattr(objeto_geom, "Volume", None)
            if solido and objeto_geom.Volume > 0:
                c = objeto_geom.ComputeCentroid()
                centroide = (c.X * PIES_A_METROS, c.Y * PIES_A_METROS, c.Z * PIES_A_METROS)
                break
        if centroide is None:
            continue
        elementos.append(
            ElementoDestino(
                id=str(e.Id.IntegerValue),
                tipo="losa",
                nivel=_nombre_nivel(doc, e.LevelId),
                punto=centroide,
                etiqueta=_mark(e),
            )
        )
    return elementos
