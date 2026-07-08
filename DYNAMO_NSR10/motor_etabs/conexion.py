"""Conexion a una instancia de ETABS en ejecucion via CSI OAPI, desde un
nodo Python de Dynamo (motor CPython3, que si soporta `clr.AddReference`
mediante pythonnet).

Esta es la parte del Modulo 1 que NO se puede probar sin ETABS instalado
y abierto -- no tiene pruebas unitarias por esa razon. La mecanica de
`Helper()` / `GetObject()` / `CreateObjectProgID()` es la forma
documentada por CSI (estable en SAP2000/ETABS/CSiBridge desde hace anos),
pero conviene confirmar la ruta de `ETABSv1.dll` y el ProgID exacto contra
la version de ETABS instalada en el proyecto.
"""

from typing import Optional, Tuple


def conectar_instancia_activa(ruta_dll: Optional[str] = None) -> Tuple[object, object]:
    """Se adjunta a una instancia de ETABS ya abierta (recomendado: evita
    reabrir el modelo y perder cambios no guardados).

    ruta_dll: ruta completa a ETABSv1.dll si `clr.AddReference("ETABSv1")`
    no la encuentra por nombre (p. ej. cuando no esta registrada en el
    GAC). Tipicamente algo como:
    r"C:\\Program Files\\Computers and Structures\\ETABS 21\\ETABSv1.dll"

    Devuelve (etabs_object, sap_model).
    """
    import clr

    if ruta_dll:
        clr.AddReference(ruta_dll)
    else:
        clr.AddReference("ETABSv1")

    import ETABSv1

    helper = ETABSv1.cHelper(ETABSv1.Helper())
    etabs_object = helper.GetObject("CSI.ETABS.API.ETABSObject")
    sap_model = etabs_object.SapModel
    return etabs_object, sap_model


def verificar_diseno_actualizado(sap_model) -> bool:
    """Confirma que el diseno de concreto este corrido y vigente antes de
    extraer resultados. Devuelve False si hay cambios de analisis/diseno
    pendientes (en cuyo caso las tablas de resultados podrian estar
    desactualizadas o vacias).

    NOTA: el nombre exacto del metodo de la API para esta consulta no
    esta confirmado en esta sesion (no hay ETABS instalado para probarlo).
    Verificar en `ETABSv1.chm` el metodo correcto (candidatos tipicos:
    `DesignConcrete.GetResultsAvailable`, o revisar el estado del analisis
    via `Analyze.GetModelIsLocked()` combinado con el estado de diseno)
    antes de depender de esta funcion en produccion.
    """
    return bool(sap_model.DesignConcrete.GetResultsAvailable())
