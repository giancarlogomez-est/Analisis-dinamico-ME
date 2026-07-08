"""Convencion de nombre de RebarBarType a partir de la designacion del
catalogo de barras (motor_nsr10.constants.CATALOGO_BARRAS).

Logica pura -- no toca Revit. A diferencia de `motor_creacion/tipos_revit.py`
(que crea/duplica el tipo si no existe), aqui se asume que los RebarBarType
estandar ya existen en la plantilla estructural del proyecto (practica
habitual de Revit); `creacion_revit.py` solo busca por este nombre y reporta
aviso si no lo encuentra, en vez de intentar crearlo.
"""


def nombre_tipo_barra(designacion: str) -> str:
    """Ej. '#6' -> 'PDR60 #6'. Ajustar si la plantilla del proyecto usa
    otra convencion de nombres para sus RebarBarType."""
    return f"PDR60 {designacion}"
