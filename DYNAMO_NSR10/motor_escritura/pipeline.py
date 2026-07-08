"""Orquestador del Modulo 4: arma el paquete de escritura (traduccion.py,
100% probado) y lo escribe en Revit (escritura_revit.py, no probado sin
Revit real).

No tiene pruebas unitarias propias mas alla de las que ya cubren sus
piezas por separado -- este archivo es solo el pegamento entre la logica
pura y la API de Revit.
"""

from typing import Any, Dict, List, Tuple

from motor_correlacion.modelo import ResultadoEmparejamiento

from .escritura_revit import escribir_parametros
from .traduccion import construir_paquete_escritura


def escribir_resultados_en_revit(
    doc,
    resultados_emparejamiento: List[ResultadoEmparejamiento],
    resultados_diseno_por_id: Dict[str, Any],
) -> Tuple[int, List[str]]:
    """Punto de entrada del Modulo 4: combina emparejamiento + diseno
    NSR-10 y escribe los parametros en Revit.

    Devuelve (numero_de_elementos_actualizados, avisos), donde `avisos`
    incluye tanto los elementos omitidos al construir el paquete (sin
    match, sin resultado de diseno, tipo sin traductor) como los
    problemas encontrados al escribir en Revit (parametro inexistente,
    elemento eliminado, etc.). Revisar siempre esta lista antes de dar
    por buena una corrida -- nunca se asigna nada en silencio.
    """
    paquete, omitidos = construir_paquete_escritura(resultados_emparejamiento, resultados_diseno_por_id)
    actualizados, avisos_escritura = escribir_parametros(doc, paquete)
    return actualizados, omitidos + avisos_escritura
