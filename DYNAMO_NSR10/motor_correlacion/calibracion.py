"""Calibracion de la transformacion geometrica entre el sistema de
coordenadas de ETABS y el de Revit (Modulo 2, paso 1 -- ver
PLAN_SCRIPT_DYNAMO_ETABS_NSR10.md, seccion 3).

Los modelos de ETABS y Revit casi nunca comparten origen ni orientacion
de ejes, aunque describan el mismo edificio. Este modulo calcula la
rotacion (en el plano XY) y traslacion que mejor superponen un conjunto
de puntos de referencia conocidos en ambos modelos (p. ej. intersecciones
de ejes/grillas que existan en los dos), mediante un ajuste de Procrustes
en 2D (rotacion optima en forma cerrada, sin escala ni reflexion).

La coordenada Z no se transforma geometricamente: el emparejamiento por
nivel se hace por nombre de Story/Level (ver emparejamiento.py), no por
altura, porque los planos de referencia (elevacion 0.00) tambien pueden
diferir entre ambos modelos.
"""

import math
from dataclasses import dataclass
from typing import Sequence, Tuple

Punto2D = Tuple[float, float]


@dataclass(frozen=True)
class ParReferencia:
    nombre: str
    punto_etabs: Punto2D
    punto_revit: Punto2D


@dataclass(frozen=True)
class Transformacion:
    angulo_rad: float
    traslacion_x: float
    traslacion_y: float

    def aplicar(self, punto_etabs: Punto2D) -> Punto2D:
        x, y = punto_etabs
        c, s = math.cos(self.angulo_rad), math.sin(self.angulo_rad)
        return (
            c * x - s * y + self.traslacion_x,
            s * x + c * y + self.traslacion_y,
        )


def _centroide(puntos: Sequence[Punto2D]) -> Punto2D:
    n = len(puntos)
    return (sum(p[0] for p in puntos) / n, sum(p[1] for p in puntos) / n)


def calcular_transformacion(pares: Sequence[ParReferencia]) -> Transformacion:
    """Ajuste de Procrustes en 2D (rotacion + traslacion) que minimiza el
    error cuadratico entre los puntos ETABS transformados y sus
    correspondientes puntos Revit.

    Requiere al menos 2 pares de referencia no degenerados. Con
    exactamente 2 pares el ajuste es exacto si la geometria real es
    rigida; con 3 o mas, es un ajuste de minimos cuadrados que ademas
    permite detectar un punto de referencia mal tomado revisando
    `error_residual`.
    """
    if len(pares) < 2:
        raise ValueError("Se requieren al menos 2 pares de referencia para calibrar la transformacion.")

    puntos_etabs = [p.punto_etabs for p in pares]
    puntos_revit = [p.punto_revit for p in pares]
    centroide_etabs = _centroide(puntos_etabs)
    centroide_revit = _centroide(puntos_revit)

    p_centrados = [(x - centroide_etabs[0], y - centroide_etabs[1]) for x, y in puntos_etabs]
    q_centrados = [(x - centroide_revit[0], y - centroide_revit[1]) for x, y in puntos_revit]

    s_a = sum(px * qx + py * qy for (px, py), (qx, qy) in zip(p_centrados, q_centrados))
    s_b = sum(px * qy - py * qx for (px, py), (qx, qy) in zip(p_centrados, q_centrados))

    if s_a == 0 and s_b == 0:
        raise ValueError(
            "Los puntos de referencia son coincidentes o degenerados; no se puede calcular la rotacion."
        )

    angulo = math.atan2(s_b, s_a)
    c, s = math.cos(angulo), math.sin(angulo)
    centroide_etabs_rotado = (
        c * centroide_etabs[0] - s * centroide_etabs[1],
        s * centroide_etabs[0] + c * centroide_etabs[1],
    )
    traslacion_x = centroide_revit[0] - centroide_etabs_rotado[0]
    traslacion_y = centroide_revit[1] - centroide_etabs_rotado[1]

    return Transformacion(angulo_rad=angulo, traslacion_x=traslacion_x, traslacion_y=traslacion_y)


def error_residual(transformacion: Transformacion, pares: Sequence[ParReferencia]) -> float:
    """Error RMS (en las unidades de los puntos, tipicamente metros)
    entre los puntos Revit reales y los puntos ETABS transformados.

    Un valor alto (p. ej. mayor a unos pocos centimetros) sugiere que
    algun punto de referencia esta mal tomado, o que hay un problema real
    de escala/reflexion entre los dos modelos que este ajuste no cubre.
    """
    errores_cuadrados = []
    for par in pares:
        x_t, y_t = transformacion.aplicar(par.punto_etabs)
        dx = x_t - par.punto_revit[0]
        dy = y_t - par.punto_revit[1]
        errores_cuadrados.append(dx * dx + dy * dy)
    return math.sqrt(sum(errores_cuadrados) / len(errores_cuadrados))
