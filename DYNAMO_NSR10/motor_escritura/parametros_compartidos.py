"""Creacion y enlace (binding) de los parametros compartidos NSR10_* a
las categorias estructurales de Revit.

Esta es la parte del Modulo 4 que NO se puede probar sin Revit abierto --
no tiene pruebas unitarias por esa razon, y es ademas la mas sensible a
la version de Revit instalada:

- Revit 2022 en adelante usa `ForgeTypeId`/`SpecTypeId` (p. ej.
  `SpecTypeId.Number`, `SpecTypeId.ReinforcementArea`) para el tipo de
  dato del parametro; versiones anteriores usan el enum `ParameterType`
  (p. ej. `ParameterType.Number`). Ajustar segun la version del proyecto.
- Requiere un archivo de parametros compartidos (.txt) ya existente o
  creado en este paso (`Application.SharedParametersFilename`); si el
  proyecto ya tiene uno en uso, hay que apuntar a ese archivo en vez de
  crear uno nuevo, para no duplicar definiciones.
- Los parametros se enlazan como parametros de instancia (InstanceBinding)
  a las categorias correspondientes (OST_StructuralFraming,
  OST_StructuralColumns, OST_Walls, OST_Floors) para que cada elemento
  pueda tener su propio valor.
"""

from typing import Dict, Sequence

NOMBRES_PARAMETROS_POR_TIPO: Dict[str, Sequence[str]] = {
    "viga": [
        "NSR10_As_Req_Top_cm2", "NSR10_As_Prov_Top_cm2", "NSR10_Barras_Top",
        "NSR10_As_Req_Bottom_cm2", "NSR10_As_Prov_Bottom_cm2", "NSR10_Barras_Bottom",
        "NSR10_Sep_Estribos_Confinamiento_cm", "NSR10_Sep_Estribos_Central_cm",
        "NSR10_Ratio_Top", "NSR10_Ratio_Bottom", "NSR10_Estado_Diseno", "NSR10_Observaciones",
    ],
    "columna": [
        "NSR10_As_Req_cm2", "NSR10_As_Prov_cm2", "NSR10_Barras",
        "NSR10_Long_Confinamiento_cm", "NSR10_Sep_Confinamiento_cm",
        "NSR10_Ratio_Cumplimiento", "NSR10_Estado_Diseno", "NSR10_Observaciones",
    ],
    "muro": [
        "NSR10_As_Req_Vert_cm2_m", "NSR10_As_Prov_Vert_cm2_m", "NSR10_Barras_Vertical",
        "NSR10_As_Req_Horiz_cm2_m", "NSR10_As_Prov_Horiz_cm2_m", "NSR10_Barras_Horizontal",
        "NSR10_Dos_Capas", "NSR10_Ratio_Cumplimiento", "NSR10_Estado_Diseno", "NSR10_Observaciones",
    ],
    "losa": [
        "NSR10_As_Req_cm2_m", "NSR10_As_Prov_cm2_m", "NSR10_Barras",
        "NSR10_Espaciamiento_Max_cm", "NSR10_Ratio_Cumplimiento", "NSR10_Estado_Diseno", "NSR10_Observaciones",
    ],
}

CATEGORIA_POR_TIPO = {
    "viga": "OST_StructuralFraming",
    "columna": "OST_StructuralColumns",
    "muro": "OST_Walls",
    "losa": "OST_Floors",
}

# Parametros de texto (el resto se asume numerico -- Number/ReinforcementArea
# segun corresponda). Ajustar si se quiere un tipo mas especifico por parametro.
PARAMETROS_TEXTO = {
    "NSR10_Barras_Top", "NSR10_Barras_Bottom", "NSR10_Barras",
    "NSR10_Barras_Vertical", "NSR10_Barras_Horizontal",
    "NSR10_Dos_Capas", "NSR10_Estado_Diseno", "NSR10_Observaciones",
}


def asegurar_parametros(doc, ruta_archivo_parametros_compartidos: str) -> None:
    """Crea (si no existen) y enlaza a las categorias correspondientes
    todos los parametros NSR10_* usados por el Modulo 4.

    NOTA: implementacion de referencia, no probada contra un Revit real
    en esta sesion. Verificar especialmente:
    - Que `ruta_archivo_parametros_compartidos` sea el archivo de
      parametros compartidos que ya usa el proyecto (o uno nuevo dedicado).
    - El tipo de dato exacto (`SpecTypeId`/`ParameterType`) segun la
      version de Revit.
    - Que la transaccion se abra/cierre correctamente si se llama fuera
      de un nodo de Dynamo que ya maneja transacciones (p. ej. con
      `TransactionManager.Instance` de RevitServices en vez de crear la
      transaccion aqui directamente).
    """
    from Autodesk.Revit.DB import (
        BuiltInCategory,
        CategorySet,
        ExternalDefinitionCreationOptions,
        InstanceBinding,
        SpecTypeId,
        Transaction,
    )

    app = doc.Application
    app.SharedParametersFilename = ruta_archivo_parametros_compartidos
    archivo = app.OpenSharedParameterFile()
    if archivo is None:
        raise RuntimeError(
            f"No se pudo abrir el archivo de parametros compartidos: {ruta_archivo_parametros_compartidos}"
        )

    grupo = archivo.Groups.get_Item("NSR10") or archivo.Groups.Create("NSR10")

    t = Transaction(doc, "Crear parametros compartidos NSR-10")
    t.Start()
    try:
        for tipo, nombres_parametro in NOMBRES_PARAMETROS_POR_TIPO.items():
            categoria = doc.Settings.Categories.get_Item(getattr(BuiltInCategory, CATEGORIA_POR_TIPO[tipo]))
            categorias = CategorySet()
            categorias.Insert(categoria)

            for nombre in nombres_parametro:
                definicion_externa = grupo.Definitions.get_Item(nombre)
                if definicion_externa is None:
                    tipo_dato = SpecTypeId.String.Text if nombre in PARAMETROS_TEXTO else SpecTypeId.Number
                    opciones = ExternalDefinitionCreationOptions(nombre, tipo_dato)
                    definicion_externa = grupo.Definitions.Create(opciones)

                enlace = InstanceBinding(categorias)
                doc.ParameterBindings.Insert(definicion_externa, enlace)

        t.Commit()
    except Exception:
        t.RollBack()
        raise
