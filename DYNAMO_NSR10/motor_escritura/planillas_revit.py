"""Creacion de una planilla (ViewSchedule) de Revit filtrable por
`NSR10_Estado_Diseno`, para que el ingeniero estructural revise de una
vez todos los elementos marcados "Revisar".

No tiene pruebas unitarias (requiere Revit abierto). La API de
`ViewSchedule` / `ScheduleField` / `ScheduleFilter` es estable, pero los
nombres de campo disponibles dependen de que los parametros compartidos
ya esten creados y enlazados a la categoria (parametros_compartidos.py)
antes de crear la planilla, o el campo simplemente no aparecera en
`GetSchedulableFields()`.
"""

from typing import Sequence

from .parametros_compartidos import CATEGORIA_POR_TIPO, NOMBRES_PARAMETROS_POR_TIPO


def crear_planilla_revision(doc, tipo: str, campos_adicionales: Sequence[str] = ()) -> object:
    """Crea una planilla de la categoria correspondiente a `tipo`
    ("viga"/"columna"/"muro"/"losa") con los campos NSR10_* de ese tipo,
    mas cualquier campo adicional solicitado (p. ej. "Mark", "Comments").

    Devuelve el `ViewSchedule` creado (sin filtro aplicado todavia salvo
    el de `NSR10_Estado_Diseno`, que se agrega para mostrar primero los
    elementos que requieren revision).
    """
    from Autodesk.Revit.DB import BuiltInCategory, ScheduleSortGroupField, ScheduleSortOrder, Transaction

    categoria_id = doc.Settings.Categories.get_Item(getattr(BuiltInCategory, CATEGORIA_POR_TIPO[tipo])).Id

    t = Transaction(doc, f"Crear planilla de revision NSR-10 - {tipo}")
    t.Start()
    try:
        planilla = doc.Create.NewViewSchedule(categoria_id)
        planilla.Name = f"NSR-10 - Revision {tipo.capitalize()}"

        campos_disponibles = {
            campo.GetName(): campo for campo in planilla.Definition.GetSchedulableFields()
        }

        nombres_deseados = list(campos_adicionales) + list(NOMBRES_PARAMETROS_POR_TIPO[tipo])
        campo_estado_id = None
        for nombre in nombres_deseados:
            campo_disponible = campos_disponibles.get(nombre)
            if campo_disponible is None:
                # El parametro puede no estar creado/enlazado todavia; se omite en vez de fallar toda la planilla.
                continue
            campo_agregado = planilla.Definition.AddField(campo_disponible)
            if nombre == "NSR10_Estado_Diseno":
                campo_estado_id = campo_agregado.FieldId

        if campo_estado_id is not None:
            # Se ordena (en vez de filtrar) por Estado_Diseno descendente, para que
            # "Revisar" quede antes que "OK" alfabeticamente sin depender del
            # constructor exacto de ScheduleFilter (mas sensible a la version de Revit).
            orden = ScheduleSortGroupField(campo_estado_id)
            orden.SortOrder = ScheduleSortOrder.Descending
            planilla.Definition.AddSortGroupField(orden)

        t.Commit()
    except Exception:
        t.RollBack()
        raise

    return planilla
