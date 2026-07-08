"""Emparejamiento de elementos ETABS (ya transformados al sistema de
coordenadas de Revit por calibracion.py) contra elementos Revit, siguiendo
la estrategia hibrida del plan (PLAN_SCRIPT_DYNAMO_ETABS_NSR10.md,
seccion 3):

1. Filtrar candidatos por mismo nivel y mismo tipo de elemento.
2. Quedarse con los que caen dentro de una tolerancia geometrica.
3. Si hay un unico candidato dentro de tolerancia -> match por geometria.
4. Si hay varios candidatos (ambiguedad), desempatar por etiqueta
   (Mark de Revit == Label/Pier de ETABS) o, si uno esta claramente mas
   cerca que el resto, aceptarlo igual.
5. Si sigue habiendo ambiguedad, o no hay ningun candidato, el elemento
   queda para revision manual (reporte de excepciones) -- nunca se
   asigna "al mas parecido" en silencio.
"""

import math
from dataclasses import dataclass, field
from typing import List, Sequence

from .modelo import ElementoDestino, ElementoOrigen, ResultadoEmparejamiento

TOLERANCIA_DEFECTO_M = 0.10
MARGEN_DESEMPATE_POR_DISTANCIA = 0.5  # el mejor candidato se acepta si su distancia es < mitad de la del segundo


def _distancia_xy(p1, p2) -> float:
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def emparejar_elemento(
    origen: ElementoOrigen,
    destinos: Sequence[ElementoDestino],
    tolerancia_m: float = TOLERANCIA_DEFECTO_M,
) -> ResultadoEmparejamiento:
    mismo_nivel_y_tipo = [d for d in destinos if d.nivel == origen.nivel and d.tipo == origen.tipo]

    candidatos = sorted(
        (
            (d, _distancia_xy(origen.punto, d.punto))
            for d in mismo_nivel_y_tipo
            if _distancia_xy(origen.punto, d.punto) <= tolerancia_m
        ),
        key=lambda c: c[1],
    )

    if not candidatos:
        return ResultadoEmparejamiento(origen, None, None, "sin_candidatos")

    if len(candidatos) == 1:
        destino, distancia = candidatos[0]
        return ResultadoEmparejamiento(origen, destino, distancia, "geometria")

    mejor, dist_mejor = candidatos[0]
    segundo, dist_segundo = candidatos[1]

    if origen.etiqueta and mejor.etiqueta == origen.etiqueta and segundo.etiqueta != origen.etiqueta:
        return ResultadoEmparejamiento(origen, mejor, dist_mejor, "geometria+etiqueta")

    if dist_segundo > 0 and dist_mejor < dist_segundo * MARGEN_DESEMPATE_POR_DISTANCIA:
        return ResultadoEmparejamiento(origen, mejor, dist_mejor, "geometria")

    return ResultadoEmparejamiento(
        origen, None, None, "ambiguo", candidatos_ambiguos=[c[0] for c in candidatos]
    )


def emparejar_todos(
    origenes: Sequence[ElementoOrigen],
    destinos: Sequence[ElementoDestino],
    tolerancia_m: float = TOLERANCIA_DEFECTO_M,
) -> List[ResultadoEmparejamiento]:
    return [emparejar_elemento(o, destinos, tolerancia_m) for o in origenes]


def generar_reporte_excepciones(resultados: Sequence[ResultadoEmparejamiento]) -> List[str]:
    """Lista en texto plano de los elementos que requieren asignacion
    manual (sin candidatos o ambiguos), pensada para revisar antes de
    escribir cualquier parametro en Revit."""
    lineas: List[str] = []
    for r in resultados:
        if r.criterio == "sin_candidatos":
            lineas.append(
                f"[SIN MATCH] {r.origen.tipo} '{r.origen.id}' (nivel '{r.origen.nivel}'): "
                "no se encontro ningun elemento Revit dentro de la tolerancia."
            )
        elif r.criterio == "ambiguo":
            candidatos_ids = ", ".join(c.id for c in r.candidatos_ambiguos)
            lineas.append(
                f"[AMBIGUO] {r.origen.tipo} '{r.origen.id}' (nivel '{r.origen.nivel}'): "
                f"{len(r.candidatos_ambiguos)} candidatos posibles ({candidatos_ids}); "
                "requiere asignacion manual."
            )
    return lineas
