"""Orquestador del Modulo 5: combina la geometria de ETABS (Dato*, con
geometria completa), los resultados de diseno NSR-10 (Modulo 3) y el
vinculo ETABS->Revit ya resuelto por el Modulo 0 o el Modulo 2 (un
`host_element_id` por `id_origen`) para construir y crear el refuerzo en
Revit.

`construir_todas_las_solicitudes` es pura y esta probada (arma la lista de
`SolicitudRebar` y reporta en `avisos` cualquier elemento sin host, sin
resultado de diseno, o sin geometria completa -- nunca crea nada a medias
en silencio). `crear_refuerzo_en_revit` acepta un `creador` inyectable
(por defecto `creacion_revit.crear_desde_solicitud`) para poder probar la
agregacion de resultados sin Revit abierto.
"""

from typing import Callable, Dict, List, Optional, Tuple

from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga

from . import construccion, creacion_revit
from .modelo import ResultadoRebar, ResumenRebar, SolicitudRebar


def construir_todas_las_solicitudes(
    vigas: List[DatoViga],
    columnas: List[DatoColumna],
    muros: List[DatoMuro],
    losas: List[DatoLosa],
    resultados_diseno_por_id: Dict[str, object],
    hosts_por_id: Dict[str, str],
) -> Tuple[List[SolicitudRebar], List[str]]:
    """Arma la lista completa de `SolicitudRebar` para un lote de
    elementos. `hosts_por_id` es {id_origen_etabs: element_id_revit} --
    tipicamente `{r.origen.id: r.destino.id for r in resultados_emparejamiento if r.resuelto}`,
    ya sea que ese emparejamiento venga del Modulo 0 (creacion) o del
    Modulo 2 (correlacion). Todo elemento sin host, sin resultado de
    diseno, o sin geometria completa queda fuera y se reporta en
    `avisos` -- nunca se genera refuerzo a medias ni se asume nada por
    defecto.
    """
    solicitudes: List[SolicitudRebar] = []
    avisos: List[str] = []

    for lista, construir in (
        (vigas, construccion.construir_solicitudes_viga),
        (columnas, construccion.construir_solicitudes_columna),
        (muros, construccion.construir_solicitudes_muro),
        (losas, construccion.construir_solicitudes_losa),
    ):
        for dato in lista:
            id_origen = dato.unique_name
            host_element_id = hosts_por_id.get(id_origen)
            if host_element_id is None:
                avisos.append(f"{id_origen}: sin elemento host de Revit (no creado/emparejado), no se genera refuerzo.")
                continue

            resultado_diseno = resultados_diseno_por_id.get(id_origen)
            if resultado_diseno is None:
                avisos.append(f"{id_origen}: no hay resultado de diseno NSR-10, no se genera refuerzo.")
                continue

            nuevas, aviso = construir(host_element_id, dato, resultado_diseno)
            solicitudes.extend(nuevas)
            if aviso:
                avisos.append(aviso)

    return solicitudes, avisos


def crear_refuerzo_en_revit(
    doc,
    solicitudes: List[SolicitudRebar],
    creador: Optional[Callable[..., ResultadoRebar]] = None,
) -> ResumenRebar:
    """Crea en Revit cada `SolicitudRebar`. Nunca lanza excepcion por una
    solicitud individual: un fallo (host eliminado, RebarBarType
    inexistente, error de la API de Revit) queda como un `ResultadoRebar`
    con `creado=False` y un aviso -- revisar siempre `ResumenRebar.avisos`
    antes de dar por buena una corrida."""
    creador = creador or creacion_revit.crear_desde_solicitud
    resultados = [creador(doc, solicitud) for solicitud in solicitudes]
    return ResumenRebar(resultados=resultados)
