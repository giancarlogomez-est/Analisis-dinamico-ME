"""Orquestador del Modulo 2: calibra la transformacion geometrica,
transforma los origenes (ETABS) al sistema de Revit, y ejecuta el
emparejamiento contra los destinos (Revit).

Opera sobre listas de `ElementoOrigen`/`ElementoDestino` ya construidas
-- es agnostico de si esas listas vinieron de ETABS/Revit reales
(via etabs_geometria.py / revit_lookup.py) o de datos sinteticos de
prueba, por lo que esta completamente cubierto por pruebas unitarias.
"""

from dataclasses import dataclass
from typing import List, Sequence

from .calibracion import ParReferencia, Transformacion, calcular_transformacion, error_residual
from .emparejamiento import TOLERANCIA_DEFECTO_M, emparejar_todos, generar_reporte_excepciones
from .modelo import ElementoDestino, ElementoOrigen, ResultadoEmparejamiento


@dataclass
class ResultadoCorrelacion:
    transformacion: Transformacion
    error_calibracion_m: float
    resultados: List[ResultadoEmparejamiento]
    reporte_excepciones: List[str]

    @property
    def tasa_exito(self) -> float:
        if not self.resultados:
            return 0.0
        return sum(1 for r in self.resultados if r.resuelto) / len(self.resultados)


def _transformar_origen(origen: ElementoOrigen, transformacion: Transformacion) -> ElementoOrigen:
    x, y = transformacion.aplicar((origen.punto[0], origen.punto[1]))
    return ElementoOrigen(
        id=origen.id,
        tipo=origen.tipo,
        nivel=origen.nivel,
        punto=(x, y, origen.punto[2]),
        etiqueta=origen.etiqueta,
    )


def correlacionar(
    origenes_crudos: Sequence[ElementoOrigen],
    destinos: Sequence[ElementoDestino],
    pares_referencia: Sequence[ParReferencia],
    tolerancia_m: float = TOLERANCIA_DEFECTO_M,
) -> ResultadoCorrelacion:
    """Punto de entrada del Modulo 2: calibra con los puntos de
    referencia, transforma los elementos de origen (ETABS, en sus
    coordenadas originales) y los empareja contra los elementos de
    destino (Revit).
    """
    transformacion = calcular_transformacion(pares_referencia)
    error_calibracion = error_residual(transformacion, pares_referencia)

    origenes_transformados = [_transformar_origen(o, transformacion) for o in origenes_crudos]
    resultados = emparejar_todos(origenes_transformados, destinos, tolerancia_m)
    reporte = generar_reporte_excepciones(resultados)

    return ResultadoCorrelacion(
        transformacion=transformacion,
        error_calibracion_m=error_calibracion,
        resultados=resultados,
        reporte_excepciones=reporte,
    )
