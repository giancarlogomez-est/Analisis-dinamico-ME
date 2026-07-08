"""Esquema de datos del Modulo 4 (escritura de parametros/planillas en
Revit -- cierre de la Fase 1 del plan).

`ParametrosElemento` es el paquete final, ya traducido y listo para
escribir: un `element_id` de Revit (obtenido en el Modulo 2) y un
diccionario {nombre_parametro: valor} ya calculado por traduccion.py.
"""

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class ParametrosElemento:
    element_id: str
    tipo: str  # "viga", "columna", "muro", "losa"
    valores: Dict[str, Any] = field(default_factory=dict)
