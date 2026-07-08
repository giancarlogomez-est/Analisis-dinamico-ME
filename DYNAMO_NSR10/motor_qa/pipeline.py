"""Orquestador del Modulo 6: genera el InformeQA (verificacion.py) y,
opcionalmente, lo exporta a texto/CSV (exportacion.py).

A diferencia de los pipelines de los Modulos 1/2/4, este SI esta cubierto
por pruebas unitarias de punta a punta: ni generar_informe ni la
exportacion a texto/CSV dependen de ETABS ni de Revit.
"""

from typing import Any, Dict, List, Optional

from motor_correlacion.modelo import ResultadoEmparejamiento

from .exportacion import exportar_csv, exportar_txt
from .modelo import InformeQA
from .verificacion import generar_informe


def ejecutar_qa(
    resultados_emparejamiento: List[ResultadoEmparejamiento],
    resultados_diseno_por_id: Dict[str, Any],
    diseno_etabs_actualizado: bool = True,
    ruta_txt: Optional[str] = None,
    ruta_csv_resumen: Optional[str] = None,
    ruta_csv_alertas: Optional[str] = None,
) -> InformeQA:
    """Punto de entrada del Modulo 6. Los parametros de ruta son
    opcionales: si se omiten, solo se devuelve el InformeQA en memoria
    (util para inspeccionarlo o mostrarlo directamente en un nodo Watch
    de Dynamo sin escribir nada a disco)."""
    informe = generar_informe(resultados_emparejamiento, resultados_diseno_por_id, diseno_etabs_actualizado)

    if ruta_txt:
        exportar_txt(informe, ruta_txt)
    if ruta_csv_resumen and ruta_csv_alertas:
        exportar_csv(informe, ruta_csv_resumen, ruta_csv_alertas)

    return informe
