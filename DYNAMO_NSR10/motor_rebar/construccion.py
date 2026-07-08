"""Traduce los resultados del motor NSR-10 (motor_nsr10.design_engine) y la
geometria de ETABS (Dato*, con geometria completa poblada por
motor_creacion.geometria_etabs) en `SolicitudRebar` -- la unidad de trabajo
que despues intenta crear `creacion_revit.py`.

Logica pura (sin Revit ni ETABS de por medio), por lo que esta cubierta
por pruebas unitarias, igual que `motor_escritura/traduccion.py`.

Simplificaciones deliberadas (documentadas para no repetir en cada
funcion):
- El motor NSR-10 (`disenar_columna`) solo calcula el espaciamiento de
  confinamiento en la zona `lo` (C.21.6.4.3), no un espaciamiento
  "central" para el resto de la columna; aqui se usa el mismo
  espaciamiento de confinamiento en todo el largo (conservador: cumple
  cualquier limite normativo de espaciamiento maximo, aunque puede poner
  mas estribos de los estrictamente necesarios fuera de `lo`).
- El espaciamiento de barras de muros/losas se deriva de
  `numero_barras` (ya elegido por `bar_selection` para cumplir el As
  requerido en 100 cm de ancho) para que la geometria sea consistente con
  el `As_Provisto` que reporta `motor_escritura.traduccion` -- no se
  fuerza a respetar `espaciamiento_max_cm` por separado, porque eso
  generaria una geometria con mas acero del que se reporta como provisto.
"""

from typing import List, Optional, Tuple

from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga
from motor_nsr10 import beams, design_engine
from motor_nsr10.constants import CATALOGO_BARRAS

from . import geometria_rebar as geo
from .modelo import SolicitudRebar

RECUBRIMIENTO_VIGA_COLUMNA_CM = 4.0
DIAMETRO_ESTRIBO_CM = 0.95
RECUBRIMIENTO_MURO_LOSA_CM = 2.5
DESIGNACION_ESTRIBO = "#3"


def _diametro_cm(designacion: str) -> float:
    return CATALOGO_BARRAS[designacion].diametro_cm


def construir_solicitudes_viga(
    host_element_id: str,
    dato: DatoViga,
    resultado: "design_engine.ResultadoViga",
    recubrimiento_cm: float = RECUBRIMIENTO_VIGA_COLUMNA_CM,
    diametro_estribo_cm: float = DIAMETRO_ESTRIBO_CM,
) -> Tuple[List[SolicitudRebar], Optional[str]]:
    """Devuelve (solicitudes, aviso). `aviso` no es None solo si falta la
    geometria completa del elemento -- en ese caso `solicitudes` es []."""
    if dato.punto_inicial is None or dato.punto_final is None:
        return [], (
            f"Viga '{dato.label}': falta geometria (punto_inicial/punto_final); "
            "correr motor_creacion.geometria_etabs.poblar_geometria_vigas primero."
        )

    solicitudes: List[SolicitudRebar] = []

    for rol, cara, opcion in (
        ("longitudinal_top", "top", resultado.barras_top),
        ("longitudinal_bottom", "bottom", resultado.barras_bottom),
    ):
        lineas = geo.barras_longitudinales_viga(
            dato.punto_inicial, dato.punto_final, dato.b_cm, dato.h_cm,
            recubrimiento_cm, diametro_estribo_cm, _diametro_cm(opcion.designacion),
            opcion.numero_barras, opcion.capas, cara,
        )
        solicitudes.append(
            SolicitudRebar(
                host_element_id=host_element_id, id_origen=dato.unique_name, tipo_elemento="viga",
                rol=rol, designacion=opcion.designacion, curvas=[list(l) for l in lineas], cerrada=False,
            )
        )

    longitud_confinamiento_cm = beams.longitud_confinamiento_viga_cm(dato.h_cm)
    poligonos = geo.estribos_rectangulares(
        dato.punto_inicial, dato.punto_final, dato.b_cm, dato.h_cm, recubrimiento_cm,
        resultado.espaciamiento_estribos_confinamiento_cm, resultado.espaciamiento_estribos_central_cm,
        longitud_confinamiento_cm,
    )
    solicitudes.append(
        SolicitudRebar(
            host_element_id=host_element_id, id_origen=dato.unique_name, tipo_elemento="viga",
            rol="estribo", designacion=DESIGNACION_ESTRIBO, curvas=poligonos, cerrada=True,
        )
    )
    return solicitudes, None


def construir_solicitudes_columna(
    host_element_id: str,
    dato: DatoColumna,
    resultado: "design_engine.ResultadoColumna",
    recubrimiento_cm: float = RECUBRIMIENTO_VIGA_COLUMNA_CM,
    diametro_estribo_cm: float = DIAMETRO_ESTRIBO_CM,
) -> Tuple[List[SolicitudRebar], Optional[str]]:
    if dato.punto_inicial is None or dato.punto_final is None:
        return [], (
            f"Columna '{dato.label}': falta geometria (punto_inicial/punto_final); "
            "correr motor_creacion.geometria_etabs.poblar_geometria_columnas primero."
        )

    solicitudes: List[SolicitudRebar] = []
    opcion = resultado.barras

    lineas = geo.barras_longitudinales_columna(
        dato.punto_inicial, dato.punto_final, dato.b_cm, dato.h_cm,
        recubrimiento_cm, diametro_estribo_cm, _diametro_cm(opcion.designacion), opcion.numero_barras,
    )
    solicitudes.append(
        SolicitudRebar(
            host_element_id=host_element_id, id_origen=dato.unique_name, tipo_elemento="columna",
            rol="longitudinal", designacion=opcion.designacion, curvas=[list(l) for l in lineas], cerrada=False,
        )
    )

    poligonos = geo.estribos_rectangulares(
        dato.punto_inicial, dato.punto_final, dato.b_cm, dato.h_cm, recubrimiento_cm,
        resultado.espaciamiento_confinamiento_cm, resultado.espaciamiento_confinamiento_cm,
        resultado.longitud_confinamiento_cm,
    )
    solicitudes.append(
        SolicitudRebar(
            host_element_id=host_element_id, id_origen=dato.unique_name, tipo_elemento="columna",
            rol="estribo", designacion=DESIGNACION_ESTRIBO, curvas=poligonos, cerrada=True,
        )
    )
    return solicitudes, None


def construir_solicitudes_muro(
    host_element_id: str,
    dato: DatoMuro,
    resultado: "design_engine.ResultadoMuro",
    recubrimiento_cm: float = RECUBRIMIENTO_MURO_LOSA_CM,
) -> Tuple[List[SolicitudRebar], Optional[str]]:
    if not dato.contorno or len(dato.contorno) < 2:
        return [], (
            f"Muro '{dato.pier}': falta geometria (contorno); "
            "correr motor_creacion.geometria_etabs.poblar_geometria_muros primero."
        )

    p1, p2, altura_m = geo.borde_base_altura_muro(dato.contorno)
    solicitudes: List[SolicitudRebar] = []

    for rol, opcion, funcion_geometria in (
        ("vertical", resultado.barras_vertical_por_metro, geo.barras_verticales_muro),
        ("horizontal", resultado.barras_horizontal_por_metro, geo.barras_horizontales_muro),
    ):
        espaciamiento_cm = 100.0 / opcion.numero_barras
        lineas = funcion_geometria(p1, p2, altura_m, dato.espesor_cm, recubrimiento_cm, espaciamiento_cm, resultado.dos_capas)
        solicitudes.append(
            SolicitudRebar(
                host_element_id=host_element_id, id_origen=dato.unique_name, tipo_elemento="muro",
                rol=rol, designacion=opcion.designacion, curvas=[list(l) for l in lineas], cerrada=False,
            )
        )
    return solicitudes, None


def construir_solicitudes_losa(
    host_element_id: str,
    dato: DatoLosa,
    resultado: "design_engine.ResultadoLosa",
    recubrimiento_cm: float = RECUBRIMIENTO_MURO_LOSA_CM,
) -> Tuple[List[SolicitudRebar], Optional[str]]:
    if not dato.contorno or len(dato.contorno) < 3:
        return [], (
            f"Losa '{dato.unique_name}': falta geometria (contorno); "
            "correr motor_creacion.geometria_etabs.poblar_geometria_losas primero."
        )

    opcion = resultado.barras_por_metro
    espaciamiento_cm = 100.0 / opcion.numero_barras
    offset_top_m = (dato.h_cm / 2.0 - recubrimiento_cm) / 100.0

    solicitudes: List[SolicitudRebar] = []
    for cara, offset_z_m in (("top", offset_top_m), ("bottom", -offset_top_m)):
        barras_x, barras_y = geo.malla_losa(dato.contorno, espaciamiento_cm, espaciamiento_cm, offset_z_m)
        for direccion, lineas in (("x", barras_x), ("y", barras_y)):
            solicitudes.append(
                SolicitudRebar(
                    host_element_id=host_element_id, id_origen=dato.unique_name, tipo_elemento="losa",
                    rol=f"malla_{cara}_{direccion}", designacion=opcion.designacion,
                    curvas=[list(l) for l in lineas], cerrada=False,
                )
            )
    return solicitudes, None
