"""Traduccion de los resultados del motor NSR-10 (motor_nsr10.design_engine)
a un diccionario plano de parametros Revit, y ensamblaje del paquete final
de escritura combinando esos resultados con el emparejamiento del Modulo 2
(motor_correlacion).

Todo este modulo es logica pura (sin Revit ni ETABS de por medio), por lo
que esta completamente cubierto por pruebas unitarias -- es el corazon
comprobable del Modulo 4. La unica parte que toca la API de Revit
(crear los parametros compartidos y escribir los valores) vive en
parametros_compartidos.py / escritura_revit.py.
"""

from typing import Any, Callable, Dict, List, Optional, Tuple

from motor_correlacion.modelo import ResultadoEmparejamiento
from motor_nsr10 import bar_selection, design_engine

from .modelo import ParametrosElemento


def formatear_barras(opcion: bar_selection.OpcionBarras) -> str:
    """Representa una combinacion de barras como texto corto, ej. '4#6'
    o '8#7 (2 capas)' cuando no caben en una sola capa."""
    texto = f"{opcion.numero_barras}{opcion.designacion}"
    if opcion.capas > 1:
        texto += f" ({opcion.capas} capas)"
    return texto


def estado_diseno(advertencias: List[str]) -> str:
    """'OK' si el motor NSR-10 no dejo ninguna advertencia para este
    elemento; 'Revisar' en cualquier otro caso (cuantia fuera de rango,
    seccion que no cumple deformacion controlada, elemento de borde
    pendiente de revision manual, etc.). Deliberadamente conservador:
    cualquier advertencia implica revision humana, no se intenta
    clasificar la severidad automaticamente."""
    return "Revisar" if advertencias else "OK"


def ratio_cumplimiento(as_provisto_cm2: float, as_requerido_cm2: float) -> float:
    """As_provisto / As_requerido. Si As_requerido es cero (o negativo),
    se considera que cualquier acero provisto ya cumple (ratio 1.0 si no
    se proveyo nada, o >1 si se proveyo algo) para evitar division por
    cero sin fabricar un numero enganoso."""
    if as_requerido_cm2 <= 0:
        return 1.0 if as_provisto_cm2 <= 0 else float("inf")
    return as_provisto_cm2 / as_requerido_cm2


def parametros_viga(resultado: design_engine.ResultadoViga) -> Dict[str, Any]:
    return {
        "NSR10_As_Req_Top_cm2": round(resultado.verificacion_top.as_requerido_cm2, 2),
        "NSR10_As_Prov_Top_cm2": round(resultado.barras_top.area_provista_cm2, 2),
        "NSR10_Barras_Top": formatear_barras(resultado.barras_top),
        "NSR10_As_Req_Bottom_cm2": round(resultado.verificacion_bottom.as_requerido_cm2, 2),
        "NSR10_As_Prov_Bottom_cm2": round(resultado.barras_bottom.area_provista_cm2, 2),
        "NSR10_Barras_Bottom": formatear_barras(resultado.barras_bottom),
        "NSR10_Sep_Estribos_Confinamiento_cm": round(resultado.espaciamiento_estribos_confinamiento_cm, 1),
        "NSR10_Sep_Estribos_Central_cm": round(resultado.espaciamiento_estribos_central_cm, 1),
        "NSR10_Ratio_Top": round(
            ratio_cumplimiento(resultado.barras_top.area_provista_cm2, resultado.verificacion_top.as_requerido_cm2), 2
        ),
        "NSR10_Ratio_Bottom": round(
            ratio_cumplimiento(
                resultado.barras_bottom.area_provista_cm2, resultado.verificacion_bottom.as_requerido_cm2
            ),
            2,
        ),
        "NSR10_Estado_Diseno": estado_diseno(resultado.advertencias),
        "NSR10_Observaciones": " | ".join(resultado.advertencias),
    }


def parametros_columna(resultado: design_engine.ResultadoColumna) -> Dict[str, Any]:
    return {
        "NSR10_As_Req_cm2": round(resultado.verificacion.as_requerido_cm2, 2),
        "NSR10_As_Prov_cm2": round(resultado.barras.area_provista_cm2, 2),
        "NSR10_Barras": formatear_barras(resultado.barras),
        "NSR10_Long_Confinamiento_cm": round(resultado.longitud_confinamiento_cm, 1),
        "NSR10_Sep_Confinamiento_cm": round(resultado.espaciamiento_confinamiento_cm, 1),
        "NSR10_Ratio_Cumplimiento": round(
            ratio_cumplimiento(resultado.barras.area_provista_cm2, resultado.verificacion.as_requerido_cm2), 2
        ),
        # Estado_Diseno se basa solo en advertencias reales (cuantia fuera de
        # rango); las notas informativas (siempre presentes) no cuentan como
        # problema, pero si se muestran en Observaciones para el ingeniero.
        "NSR10_Estado_Diseno": estado_diseno(resultado.advertencias),
        "NSR10_Observaciones": " | ".join(resultado.advertencias + resultado.notas),
    }


def parametros_muro(resultado: design_engine.ResultadoMuro) -> Dict[str, Any]:
    return {
        "NSR10_As_Req_Vert_cm2_m": round(resultado.verificacion_vertical.as_requerido_cm2_m, 2),
        "NSR10_As_Prov_Vert_cm2_m": round(resultado.barras_vertical_por_metro.area_provista_cm2, 2),
        "NSR10_Barras_Vertical": formatear_barras(resultado.barras_vertical_por_metro),
        "NSR10_As_Req_Horiz_cm2_m": round(resultado.verificacion_horizontal.as_requerido_cm2_m, 2),
        "NSR10_As_Prov_Horiz_cm2_m": round(resultado.barras_horizontal_por_metro.area_provista_cm2, 2),
        "NSR10_Barras_Horizontal": formatear_barras(resultado.barras_horizontal_por_metro),
        "NSR10_Dos_Capas": "Si" if resultado.dos_capas else "No",
        "NSR10_Ratio_Cumplimiento": round(
            min(
                ratio_cumplimiento(
                    resultado.barras_vertical_por_metro.area_provista_cm2,
                    resultado.verificacion_vertical.as_requerido_cm2_m,
                ),
                ratio_cumplimiento(
                    resultado.barras_horizontal_por_metro.area_provista_cm2,
                    resultado.verificacion_horizontal.as_requerido_cm2_m,
                ),
            ),
            2,
        ),
        # Igual que en columnas: Estado_Diseno no se ve afectado por
        # nota_elemento_borde (siempre presente), pero se incluye en
        # Observaciones para que el ingeniero la vea.
        "NSR10_Estado_Diseno": estado_diseno(resultado.advertencias),
        "NSR10_Observaciones": " | ".join(resultado.advertencias + [resultado.nota_elemento_borde]),
    }


def parametros_losa(resultado: design_engine.ResultadoLosa) -> Dict[str, Any]:
    return {
        "NSR10_As_Req_cm2_m": round(resultado.verificacion.as_requerido_cm2_m, 2),
        "NSR10_As_Prov_cm2_m": round(resultado.barras_por_metro.area_provista_cm2, 2),
        "NSR10_Barras": formatear_barras(resultado.barras_por_metro),
        "NSR10_Espaciamiento_Max_cm": round(resultado.espaciamiento_max_cm, 1),
        "NSR10_Ratio_Cumplimiento": round(
            ratio_cumplimiento(resultado.barras_por_metro.area_provista_cm2, resultado.verificacion.as_requerido_cm2_m),
            2,
        ),
        "NSR10_Estado_Diseno": estado_diseno(resultado.advertencias),
        "NSR10_Observaciones": " | ".join(resultado.advertencias),
    }


TRADUCTORES: Dict[str, Callable[[Any], Dict[str, Any]]] = {
    "viga": parametros_viga,
    "columna": parametros_columna,
    "muro": parametros_muro,
    "losa": parametros_losa,
}


def construir_paquete_escritura(
    resultados_emparejamiento: List[ResultadoEmparejamiento],
    resultados_diseno_por_id: Dict[str, Any],
    traductores: Optional[Dict[str, Callable[[Any], Dict[str, Any]]]] = None,
) -> Tuple[List[ParametrosElemento], List[str]]:
    """Combina el emparejamiento (Modulo 2) con los resultados de diseno
    NSR-10 (Modulo 3, indexados por el id de origen/ETABS) y arma la
    lista final de `ParametrosElemento` a escribir en Revit.

    Todo elemento sin match de Revit, sin resultado de diseno, o de un
    tipo sin traductor registrado, queda fuera del paquete y se reporta
    en la segunda lista devuelta -- nunca se escribe nada a medias ni se
    asume un valor por defecto.
    """
    traductores = traductores or TRADUCTORES
    paquete: List[ParametrosElemento] = []
    omitidos: List[str] = []

    for r in resultados_emparejamiento:
        if not r.resuelto:
            omitidos.append(
                f"{r.origen.tipo} '{r.origen.id}': sin elemento Revit emparejado, no se escriben parametros."
            )
            continue

        resultado_diseno = resultados_diseno_por_id.get(r.origen.id)
        if resultado_diseno is None:
            omitidos.append(
                f"{r.origen.tipo} '{r.origen.id}': no se encontro resultado de diseno NSR-10 para este elemento."
            )
            continue

        traductor = traductores.get(r.origen.tipo)
        if traductor is None:
            omitidos.append(f"{r.origen.tipo} '{r.origen.id}': tipo de elemento sin traductor de parametros definido.")
            continue

        valores = traductor(resultado_diseno)
        paquete.append(ParametrosElemento(element_id=r.destino.id, tipo=r.origen.tipo, valores=valores))

    return paquete, omitidos
