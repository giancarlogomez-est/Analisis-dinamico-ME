"""Verificaciones de control de calidad (Modulo 6) sobre los resultados
combinados de los Modulos 2 (correlacion), 3 (diseno NSR-10) y 4
(traduccion a parametros).

Logica pura -- no depende de ETABS ni de Revit, por lo que esta
completamente cubierta por pruebas unitarias.
"""

from typing import Any, Dict, List, Tuple

from motor_correlacion.modelo import ResultadoEmparejamiento
from motor_escritura import traduccion

from .modelo import ElementoConDeficit, InformeQA, ResumenTipo

TOLERANCIA_RATIO = 0.999  # margen de punto flotante antes de considerar deficit real


def _campos_ratio(tipo: str, resultado: Any) -> List[Tuple[str, float, float]]:
    """(nombre_campo, as_provisto_cm2, as_requerido_cm2) para cada
    componente de acero del elemento, leidos directamente del resultado
    crudo de design_engine (no de los valores ya formateados de
    traduccion.py) -- este es un chequeo cruzado independiente."""
    if tipo == "viga":
        return [
            ("Top", resultado.barras_top.area_provista_cm2, resultado.verificacion_top.as_requerido_cm2),
            ("Bottom", resultado.barras_bottom.area_provista_cm2, resultado.verificacion_bottom.as_requerido_cm2),
        ]
    if tipo == "columna":
        return [("Total", resultado.barras.area_provista_cm2, resultado.verificacion.as_requerido_cm2)]
    if tipo == "muro":
        return [
            (
                "Vertical",
                resultado.barras_vertical_por_metro.area_provista_cm2,
                resultado.verificacion_vertical.as_requerido_cm2_m,
            ),
            (
                "Horizontal",
                resultado.barras_horizontal_por_metro.area_provista_cm2,
                resultado.verificacion_horizontal.as_requerido_cm2_m,
            ),
        ]
    if tipo == "losa":
        return [("Losa", resultado.barras_por_metro.area_provista_cm2, resultado.verificacion.as_requerido_cm2_m)]
    return []


def verificar_deficit(
    resultados_diseno_por_id: Dict[str, Any], tipos_por_id: Dict[str, str]
) -> List[ElementoConDeficit]:
    """Recorre cada resultado de diseno y confirma que el acero provisto
    SI cubre el requerido, campo por campo. En condiciones normales esta
    lista siempre deberia salir vacia (bar_selection.seleccionar_barras
    ya garantiza cobertura); que aparezca algo aqui es senal de un error
    real en el motor NSR-10 (Modulo 3) y debe tratarse como alerta
    critica, no como una advertencia mas de diseno."""
    deficits: List[ElementoConDeficit] = []
    for elemento_id, resultado in resultados_diseno_por_id.items():
        tipo = tipos_por_id.get(elemento_id)
        if tipo is None:
            continue
        for campo, as_prov, as_req in _campos_ratio(tipo, resultado):
            ratio = traduccion.ratio_cumplimiento(as_prov, as_req)
            if ratio < TOLERANCIA_RATIO:
                deficits.append(
                    ElementoConDeficit(
                        id=elemento_id,
                        tipo=tipo,
                        campo=campo,
                        as_provisto_cm2=as_prov,
                        as_requerido_cm2=as_req,
                        ratio=ratio,
                    )
                )
    return deficits


def generar_informe(
    resultados_emparejamiento: List[ResultadoEmparejamiento],
    resultados_diseno_por_id: Dict[str, Any],
    diseno_etabs_actualizado: bool = True,
) -> InformeQA:
    """Combina el emparejamiento (Modulo 2) y el diseno NSR-10 (Modulo 3)
    en un unico InformeQA: conteos por tipo (OK/Revisar/sin emparejar/
    ambiguos) y el chequeo cruzado de deficit de acero."""
    resumen_por_tipo: Dict[str, ResumenTipo] = {}
    elementos_sin_emparejar: List[str] = []
    elementos_ambiguos: List[str] = []
    elementos_a_revisar: List[str] = []
    tipos_por_id: Dict[str, str] = {}

    for r in resultados_emparejamiento:
        resumen = resumen_por_tipo.setdefault(r.origen.tipo, ResumenTipo())
        resumen.total += 1
        tipos_por_id[r.origen.id] = r.origen.tipo

        if r.criterio == "sin_candidatos":
            resumen.sin_emparejar += 1
            elementos_sin_emparejar.append(f"{r.origen.tipo} '{r.origen.id}' (nivel '{r.origen.nivel}')")
            continue
        if r.criterio == "ambiguo":
            resumen.ambiguos += 1
            elementos_ambiguos.append(f"{r.origen.tipo} '{r.origen.id}' (nivel '{r.origen.nivel}')")
            continue

        resultado_diseno = resultados_diseno_por_id.get(r.origen.id)
        if resultado_diseno is None:
            continue  # el Modulo 4 ya reporta esto como omitido; no se duplica aqui

        traductor = traduccion.TRADUCTORES.get(r.origen.tipo)
        if traductor is None:
            continue

        valores = traductor(resultado_diseno)
        if valores["NSR10_Estado_Diseno"] == "OK":
            resumen.ok += 1
        else:
            resumen.revisar += 1
            elementos_a_revisar.append(f"{r.origen.tipo} '{r.origen.id}' (nivel '{r.origen.nivel}')")

    deficits = verificar_deficit(resultados_diseno_por_id, tipos_por_id)

    return InformeQA(
        diseno_etabs_actualizado=diseno_etabs_actualizado,
        resumen_por_tipo=resumen_por_tipo,
        elementos_sin_emparejar=elementos_sin_emparejar,
        elementos_ambiguos=elementos_ambiguos,
        elementos_con_deficit=deficits,
        elementos_a_revisar=elementos_a_revisar,
    )
