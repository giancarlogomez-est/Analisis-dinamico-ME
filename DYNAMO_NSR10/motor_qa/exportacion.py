"""Exportacion del InformeQA a texto plano y CSV, pensada para que el
ingeniero estructural revise y firme antes de aceptar los resultados.

A diferencia de los Modulos 1/2/4, esta parte NO depende de Revit ni de
ETABS -- un .csv se abre directamente en Excel y no requiere ninguna
libreria externa, asi que esta completamente cubierta por pruebas
unitarias. Si se prefiere un .xlsx nativo con formato, se puede envolver
`filas_resumen` / `filas_alertas_criticas` en un nodo de Dynamo que use
sus nodos de Excel, o la libreria `openpyxl` si esta disponible en el
entorno de CPython3 del proyecto.
"""

import csv
from typing import List

from .modelo import InformeQA


def filas_resumen(informe: InformeQA) -> List[List[str]]:
    filas = [["Tipo", "Total", "OK", "Revisar", "Sin emparejar", "Ambiguos"]]
    for tipo, resumen in sorted(informe.resumen_por_tipo.items()):
        filas.append(
            [tipo, str(resumen.total), str(resumen.ok), str(resumen.revisar), str(resumen.sin_emparejar), str(resumen.ambiguos)]
        )
    return filas


def filas_alertas_criticas(informe: InformeQA) -> List[List[str]]:
    filas = [["Tipo", "Elemento", "Campo", "As_Provisto_cm2", "As_Requerido_cm2", "Ratio"]]
    for d in informe.elementos_con_deficit:
        filas.append([d.tipo, d.id, d.campo, f"{d.as_provisto_cm2:.2f}", f"{d.as_requerido_cm2:.2f}", f"{d.ratio:.3f}"])
    return filas


def texto_resumen(informe: InformeQA) -> str:
    lineas = ["=== Informe QA - Diseno de refuerzo NSR-10 ==="]

    if informe.diseno_etabs_actualizado:
        lineas.append("Diseno ETABS vigente: Si")
    else:
        lineas.append("Diseno ETABS vigente: NO -- volver a correr el diseno en ETABS antes de continuar")

    lineas.append("")
    lineas.append(f"{'Tipo':<12}{'Total':>7}{'OK':>7}{'Revisar':>9}{'Sin emp.':>10}{'Ambiguos':>10}")
    for tipo, resumen in sorted(informe.resumen_por_tipo.items()):
        lineas.append(
            f"{tipo:<12}{resumen.total:>7}{resumen.ok:>7}{resumen.revisar:>9}{resumen.sin_emparejar:>10}{resumen.ambiguos:>10}"
        )

    lineas.append("")
    if informe.elementos_con_deficit:
        lineas.append(
            f"ALERTA CRITICA: {len(informe.elementos_con_deficit)} elemento(s) con deficit real de acero "
            "(As provisto < As requerido)."
        )
        for d in informe.elementos_con_deficit:
            lineas.append(
                f"  - {d.tipo} '{d.id}' ({d.campo}): provisto {d.as_provisto_cm2:.2f} cm2 vs "
                f"requerido {d.as_requerido_cm2:.2f} cm2 (ratio {d.ratio:.2f})"
            )
    else:
        lineas.append("Sin deficits detectados en el chequeo cruzado.")

    lineas.append("")
    lineas.append(f"Elementos sin emparejar con Revit: {len(informe.elementos_sin_emparejar)}")
    lineas.append(f"Elementos ambiguos (mas de un candidato Revit): {len(informe.elementos_ambiguos)}")
    lineas.append(f"Elementos marcados 'Revisar' por el motor NSR-10: {len(informe.elementos_a_revisar)}")
    lineas.append("")
    lineas.append("Revisado por: _______________________  Fecha: _______________")

    return "\n".join(lineas)


def exportar_txt(informe: InformeQA, ruta: str) -> None:
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto_resumen(informe))


def exportar_csv(informe: InformeQA, ruta_resumen: str, ruta_alertas: str) -> None:
    with open(ruta_resumen, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(filas_resumen(informe))
    with open(ruta_alertas, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(filas_alertas_criticas(informe))
