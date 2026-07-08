"""Convencion de nombres de tipo Revit a partir de la seccion de ETABS.

Logica pura -- no toca Revit ni ETABS, por eso es la unica parte de
motor_creacion cubierta por pruebas unitarias. `creacion_revit.py` usa estos
nombres para buscar (o duplicar) el FamilySymbol/WallType/FloorType real
dentro del documento de Revit.

Redondeo: las dimensiones de ETABS pueden traer decimales de la conversion
de unidades (p. ej. 29.999999 cm); se redondean a entero para que el nombre
de tipo sea estable y no dependa de ruido numerico.
"""


def nombre_tipo_rectangular(b_cm: float, h_cm: float) -> str:
    """Nombre de tipo para columnas/vigas rectangulares, ej. '30x50cm'.

    Convencion: ancho (b) x altura (h), en ese orden -- coincide con como
    se nombran b_cm/h_cm en motor_etabs.modelo_datos.
    """
    return f"{round(b_cm)}x{round(h_cm)}cm"


def nombre_tipo_muro(espesor_cm: float) -> str:
    return f"Muro {round(espesor_cm)}cm"


def nombre_tipo_losa(h_cm: float) -> str:
    return f"Losa {round(h_cm)}cm"
