"""Lectura generica de tablas de ETABS via CSI OAPI
(SapModel.DatabaseTables.GetTableForDisplayArray).

La FORMA de la respuesta de GetTableForDisplayArray es estable desde hace
mas de una decada en los productos CSI (SAP2000/ETABS/CSiBridge): devuelve
la lista de columnas incluidas (FieldsKeysIncluded) y un arreglo plano
(TableData) de tamano NumberRecords * len(FieldsKeysIncluded), en orden
fila por fila. `filas_desde_tabla()` reconstruye esa forma plana en una
lista de diccionarios sin depender de como se hizo la llamada COM, por lo
que se puede probar sin tener ETABS abierto.

`leer_tabla_cruda()` es la UNICA funcion de este modulo que llama
directamente al OAPI. pythonnet empaqueta los parametros de salida
(ref/out) de una llamada COM en una tupla junto al codigo de retorno; el
ORDEN exacto de esa tupla debe verificarse contra el archivo de ayuda
`ETABSv1.chm` de la version de ETABS instalada en el proyecto (puede
variar levemente entre versiones). Antes de usar esta funcion contra un
modelo real, ejecuta `descubrimiento.previsualizar_columnas(...)` con un
model de prueba y ajusta el desempaquetado si es necesario.
"""

from typing import Dict, List, Sequence


def filas_desde_tabla(field_keys: Sequence[str], table_data: Sequence[str]) -> List[Dict[str, str]]:
    """Reconstruye el arreglo plano TableData en una lista de filas
    {columna: valor}, usando field_keys como el orden de columnas."""
    n_campos = len(field_keys)
    if n_campos == 0:
        return []
    if len(table_data) % n_campos != 0:
        raise ValueError(
            f"table_data ({len(table_data)} valores) no es multiplo del numero de "
            f"columnas ({n_campos}); la tabla puede estar incompleta o corrupta."
        )
    filas = []
    for i in range(0, len(table_data), n_campos):
        fila = dict(zip(field_keys, table_data[i : i + n_campos]))
        filas.append(fila)
    return filas


def leer_tabla_cruda(sap_model, table_key: str, group_name: str = "") -> List[Dict[str, str]]:
    """Llama a SapModel.DatabaseTables.GetTableForDisplayArray y devuelve
    las filas ya reconstruidas como lista de diccionarios.

    Requiere que el diseno de concreto ya se haya corrido en ETABS
    (SapModel.DesignConcrete.StartDesign()) para que la tabla de
    resultados exista y este actualizada.
    """
    field_key_list: List[str] = []
    table_version = 0
    fields_keys_included: List[str] = []
    number_records = 0
    table_data: List[str] = []

    resultado = sap_model.DatabaseTables.GetTableForDisplayArray(
        table_key,
        field_key_list,
        group_name,
        table_version,
        fields_keys_included,
        number_records,
        table_data,
    )
    # ORDEN A VERIFICAR: se asume que pythonnet devuelve los parametros de
    # salida en el mismo orden en que aparecen en la firma, seguidos del
    # codigo de retorno. Ajustar este desempaquetado si tu version de
    # ETABSv1.dll devuelve un orden distinto.
    fields_keys_included = resultado[4]
    table_data = resultado[5]
    ret = resultado[-1]
    if ret != 0:
        raise RuntimeError(f"GetTableForDisplayArray devolvio codigo de error {ret} para '{table_key}'")

    return filas_desde_tabla(fields_keys_included, table_data)
