"""Creacion de los elementos Rebar en Revit a partir de una `SolicitudRebar`
ya construida (`construccion.py`) -- llama `Rebar.CreateFromCurves` sobre
el host indicado.

Igual que `motor_creacion/creacion_revit.py`, esta capa no tiene pruebas
unitarias en esta sesion (no hay Revit instalado). Ver seccion 16 del plan
para la lista completa de pendientes de verificacion -- en particular, la
firma exacta de `Rebar.CreateFromCurves` y el nombre real de los
`RebarBarType` dependen de la version de Revit y de la plantilla del
proyecto.
"""

from typing import List, Optional, Tuple

from .modelo import ResultadoRebar, SolicitudRebar
from .tipos_barra_revit import nombre_tipo_barra

PIES_POR_METRO = 3.280839895

Punto3D = Tuple[float, float, float]


def _m_a_pies(valor_m: float) -> float:
    return valor_m * PIES_POR_METRO


def _punto_a_xyz(punto_m: Punto3D):
    from Autodesk.Revit.DB import XYZ

    return XYZ(_m_a_pies(punto_m[0]), _m_a_pies(punto_m[1]), _m_a_pies(punto_m[2]))


def obtener_tipo_barra(doc, designacion: str):
    """Busca un RebarBarType existente por nombre (convencion en
    `tipos_barra_revit.nombre_tipo_barra`). A diferencia de
    `motor_creacion` (que duplica tipos de columna/viga/muro/losa si no
    existen), aqui NO se crea un RebarBarType nuevo si falta -- se asume
    que la plantilla estructural del proyecto ya trae el catalogo
    estandar de barras; si no lo encuentra, el llamador debe reportarlo
    como aviso en vez de intentar fabricar un tipo con propiedades de
    barra inventadas."""
    from Autodesk.Revit.DB import FilteredElementCollector
    from Autodesk.Revit.DB.Structure import RebarBarType

    nombre = nombre_tipo_barra(designacion)
    for tipo in FilteredElementCollector(doc).OfClass(RebarBarType):
        if tipo.Name == nombre:
            return tipo
    return None


def _normal_para(tipo_elemento: str) -> Punto3D:
    """Vector normal al plano de curvado que espera `Rebar.CreateFromCurves`.
    Para barras rectas el valor exacto es menos critico que para estribos
    cerrados (donde define el plano del lazo); se usa un valor por
    elemento razonable pero debe confirmarse contra el host real -- ver
    pendientes en el plan."""
    if tipo_elemento in ("viga", "columna"):
        return (0.0, 1.0, 0.0)
    return (0.0, 0.0, 1.0)


def crear_desde_solicitud(doc, solicitud: SolicitudRebar) -> ResultadoRebar:
    """Crea todas las barras de una `SolicitudRebar` (una por curva en
    `solicitud.curvas`) sobre el elemento host que resuelve
    `solicitud.host_element_id` (mismo patron que
    `motor_escritura/escritura_revit.py`: `doc.GetElement(ElementId(...))`).
    No lanza excepcion por una barra individual fallida -- el resto de la
    solicitud sigue procesandose y el fallo queda en `aviso`."""
    from Autodesk.Revit.DB import ElementId, Line
    from Autodesk.Revit.DB.Structure import Rebar, RebarHookOrientation, RebarStyle

    host = doc.GetElement(ElementId(int(solicitud.host_element_id)))
    if host is None:
        return ResultadoRebar(
            host_element_id=solicitud.host_element_id, id_origen=solicitud.id_origen,
            tipo_elemento=solicitud.tipo_elemento, rol=solicitud.rol, creado=False,
            aviso=(
                f"{solicitud.id_origen} ({solicitud.rol}): el elemento host "
                f"{solicitud.host_element_id} ya no existe en el modelo."
            ),
        )

    tipo_barra = obtener_tipo_barra(doc, solicitud.designacion)
    if tipo_barra is None:
        return ResultadoRebar(
            host_element_id=str(host.Id.IntegerValue), id_origen=solicitud.id_origen,
            tipo_elemento=solicitud.tipo_elemento, rol=solicitud.rol, creado=False,
            aviso=(
                f"{solicitud.id_origen} ({solicitud.rol}): no existe el RebarBarType "
                f"'{nombre_tipo_barra(solicitud.designacion)}' en el proyecto."
            ),
        )

    normal = _punto_a_xyz(_normal_para(solicitud.tipo_elemento))
    estilo = RebarStyle.StirrupTie if solicitud.cerrada else RebarStyle.Standard

    ids: List[str] = []
    for puntos in solicitud.curvas:
        n = len(puntos)
        curvas = [
            Line.CreateBound(_punto_a_xyz(puntos[i]), _punto_a_xyz(puntos[(i + 1) % n]))
            for i in range(n if solicitud.cerrada else n - 1)
        ]
        rebar = Rebar.CreateFromCurves(
            doc, estilo, tipo_barra, None, None, host, normal, curvas,
            RebarHookOrientation.Left, RebarHookOrientation.Left, True, False,
        )
        ids.append(str(rebar.Id.IntegerValue))

    return ResultadoRebar(
        host_element_id=str(host.Id.IntegerValue), id_origen=solicitud.id_origen,
        tipo_elemento=solicitud.tipo_elemento, rol=solicitud.rol, creado=True, rebar_ids=ids,
    )
