"""Orquestador del Modulo 0: crea columnas/vigas/muros/losas en Revit desde
los `Dato*` de ETABS (con geometria ya poblada por `geometria_etabs.py`) y
traduce el resultado a la misma forma que usa el Modulo 2, para que el
Modulo 4 (escritura de parametros/refuerzo) no necesite distinguir si el
`ElementId` vino de crear o de emparejar (ver seccion 3bis del plan).

`crear_elementos_desde_etabs` acepta los creadores de `creacion_revit.py`
como parametros inyectables (con esos como valor por defecto) precisamente
para poder probar la logica de agregacion/reporte con creadores falsos, sin
necesitar Revit abierto -- el resto de este archivo es solo pegamento.
"""

from typing import Callable, Dict, List, Optional

from motor_correlacion.modelo import ElementoDestino, ElementoOrigen, ResultadoEmparejamiento
from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga

from . import creacion_revit
from .modelo import ResultadoCreacion, ResumenCreacion


def crear_elementos_desde_etabs(
    doc,
    vigas: List[DatoViga],
    columnas: List[DatoColumna],
    muros: List[DatoMuro],
    losas: List[DatoLosa],
    mapa_niveles: Dict[str, object],
    simbolo_base_columna=None,
    simbolo_base_viga=None,
    tipo_base_muro=None,
    tipo_base_losa=None,
    nombres_parametros_columna: Optional[Dict[str, str]] = None,
    nombres_parametros_viga: Optional[Dict[str, str]] = None,
    creador_columna: Optional[Callable[..., ResultadoCreacion]] = None,
    creador_viga: Optional[Callable[..., ResultadoCreacion]] = None,
    creador_muro: Optional[Callable[..., ResultadoCreacion]] = None,
    creador_losa: Optional[Callable[..., ResultadoCreacion]] = None,
) -> ResumenCreacion:
    """Crea en Revit cada elemento de `vigas/columnas/muros/losas`, usando
    el `Level` que corresponda segun `mapa_niveles` (Story de ETABS ->
    Level de Revit). Nunca lanza excepcion por un elemento individual: un
    fallo (sin Level, sin geometria poblada, error de la API de Revit)
    queda como un `ResultadoCreacion` con `creado=False` y un aviso, y el
    resto del lote sigue procesandose -- revisar siempre
    `ResumenCreacion.avisos` antes de dar por buena una corrida.
    """
    creador_columna = creador_columna or creacion_revit.crear_columna
    creador_viga = creador_viga or creacion_revit.crear_viga
    creador_muro = creador_muro or creacion_revit.crear_muro
    creador_losa = creador_losa or creacion_revit.crear_losa

    resultados: List[ResultadoCreacion] = []

    for c in columnas:
        resultados.append(
            creador_columna(doc, c, mapa_niveles, simbolo_base_columna, nombres_parametros_columna)
        )
    for v in vigas:
        resultados.append(creador_viga(doc, v, mapa_niveles, simbolo_base_viga, nombres_parametros_viga))
    for m in muros:
        resultados.append(creador_muro(doc, m, mapa_niveles, tipo_base_muro))
    for l in losas:
        resultados.append(creador_losa(doc, l, mapa_niveles, tipo_base_losa))

    return ResumenCreacion(resultados=resultados)


def resultados_emparejamiento(resumen: ResumenCreacion) -> List[ResultadoEmparejamiento]:
    """Traduce un `ResumenCreacion` (Modulo 0) a la misma forma de salida
    que produce `motor_correlacion.pipeline.correlacionar` (Modulo 2):
    una lista de `ResultadoEmparejamiento`. Esto es lo que permite que
    `motor_escritura.traduccion.construir_paquete_escritura` reciba el
    vinculo ETABS->Revit sin que le importe si vino de crear o de
    emparejar -- un elemento no creado (`creado=False`) queda con
    `destino=None`, exactamente como un elemento sin match en el Modulo 2,
    y por lo tanto tambien queda fuera del paquete de escritura.
    """
    salida: List[ResultadoEmparejamiento] = []
    for r in resumen.resultados:
        punto = r.punto or (0.0, 0.0, 0.0)
        origen = ElementoOrigen(id=r.id, tipo=r.tipo, nivel=r.nivel, punto=punto, etiqueta=r.etiqueta)
        if r.creado:
            destino = ElementoDestino(
                id=r.revit_element_id, tipo=r.tipo, nivel=r.nivel, punto=punto, etiqueta=r.etiqueta
            )
            salida.append(
                ResultadoEmparejamiento(origen=origen, destino=destino, distancia_m=0.0, criterio="creacion_directa")
            )
        else:
            salida.append(
                ResultadoEmparejamiento(origen=origen, destino=None, distancia_m=None, criterio="creacion_fallida")
            )
    return salida
