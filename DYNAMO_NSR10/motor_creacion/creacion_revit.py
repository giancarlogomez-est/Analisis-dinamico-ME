"""Creacion de los elementos estructurales en Revit (columnas, vigas, muros,
losas) a partir de la geometria de ETABS ya poblada por `geometria_etabs.py`.

Igual que `motor_escritura/escritura_revit.py`, esta capa no tiene pruebas
unitarias en esta sesion (no hay Revit instalado) -- la mecanica de
`NewFamilyInstance`/`Wall.Create`/`Floor.Create` es estandar pero depende
de la familia/plantilla real de cada proyecto. Ver seccion 15 del plan para
la lista completa de pendientes de verificacion.

Todas las funciones reciben las coordenadas de los `Dato*` en metros
(convencion del resto del proyecto) y las convierten a pies antes de
llamar a la API de Revit, que trabaja siempre en pies internamente.
"""

from typing import Dict, Optional

from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga

from .modelo import ResultadoCreacion
from .tipos_revit import nombre_tipo_losa, nombre_tipo_muro, nombre_tipo_rectangular

PIES_POR_METRO = 3.280839895


def _m_a_pies(valor_m: float) -> float:
    return valor_m * PIES_POR_METRO


def _cm_a_pies(valor_cm: float) -> float:
    return _m_a_pies(valor_cm / 100.0)


def _punto_a_xyz(punto_m):
    from Autodesk.Revit.DB import XYZ

    return XYZ(_m_a_pies(punto_m[0]), _m_a_pies(punto_m[1]), _m_a_pies(punto_m[2]))


def _obtener_o_duplicar_simbolo(doc, simbolo_base, nombre_tipo: str, parametros_pies: Dict[str, float]):
    """Busca un FamilySymbol con `nombre_tipo` en la misma familia que
    `simbolo_base`; si no existe, lo duplica de `simbolo_base` y ajusta los
    parametros de `parametros_pies` (ya en pies).

    `parametros_pies` usa nombres de parametro de tipo tal como existan en
    la familia real del proyecto (p. ej. 'b'/'h' o 'Width'/'Height') --
    NO hay un nombre universal en Revit para esto, asi que el llamador debe
    pasar los nombres correctos de la familia base usada en el proyecto.
    """
    familia = simbolo_base.Family
    for id_simbolo in familia.GetFamilySymbolIds():
        candidato = doc.GetElement(id_simbolo)
        if candidato.Name == nombre_tipo:
            if not candidato.IsActive:
                candidato.Activate()
            return candidato

    nuevo = simbolo_base.Duplicate(nombre_tipo)
    for nombre_parametro, valor in parametros_pies.items():
        parametro = nuevo.LookupParameter(nombre_parametro)
        if parametro is not None:
            parametro.Set(valor)
    if not nuevo.IsActive:
        nuevo.Activate()
    return nuevo


def crear_columna(
    doc,
    dato: DatoColumna,
    mapa_niveles: Dict[str, "object"],
    simbolo_base,
    nombres_parametros: Dict[str, str] = None,
) -> ResultadoCreacion:
    """`nombres_parametros` mapea las claves logicas 'b'/'h' al nombre real
    del parametro de tipo en la familia de columnas del proyecto. Por
    defecto asume 'b'/'h' (comun en familias metricas de Revit en
    espanol/genericas, pero no garantizado)."""
    from Autodesk.Revit.DB import Line
    from Autodesk.Revit.DB.Structure import StructuralType

    nombres_parametros = nombres_parametros or {"b": "b", "h": "h"}

    if dato.punto_inicial is None or dato.punto_final is None:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="columna", nivel=dato.story, creado=False,
            aviso=f"Columna '{dato.label}': falta geometria (punto_inicial/punto_final); "
            "correr geometria_etabs.poblar_geometria_columnas primero.",
        )

    nivel = mapa_niveles.get(dato.story)
    if nivel is None:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="columna", nivel=dato.story, creado=False,
            aviso=f"Columna '{dato.label}': no hay Level de Revit para el Story '{dato.story}'.",
        )

    nombre_tipo = nombre_tipo_rectangular(dato.b_cm, dato.h_cm)
    simbolo = _obtener_o_duplicar_simbolo(
        doc, simbolo_base, nombre_tipo,
        {nombres_parametros["b"]: _cm_a_pies(dato.b_cm), nombres_parametros["h"]: _cm_a_pies(dato.h_cm)},
    )

    curva = Line.CreateBound(_punto_a_xyz(dato.punto_inicial), _punto_a_xyz(dato.punto_final))
    instancia = doc.Create.NewFamilyInstance(curva, simbolo, nivel, StructuralType.Column)

    return ResultadoCreacion(
        id=dato.unique_name, tipo="columna", nivel=dato.story, creado=True,
        revit_element_id=str(instancia.Id.IntegerValue), punto=dato.punto_insercion, etiqueta=dato.label,
    )


def crear_viga(
    doc,
    dato: DatoViga,
    mapa_niveles: Dict[str, "object"],
    simbolo_base,
    nombres_parametros: Dict[str, str] = None,
) -> ResultadoCreacion:
    from Autodesk.Revit.DB import Line
    from Autodesk.Revit.DB.Structure import StructuralType

    nombres_parametros = nombres_parametros or {"b": "b", "h": "h"}

    if dato.punto_inicial is None or dato.punto_final is None:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="viga", nivel=dato.story, creado=False,
            aviso=f"Viga '{dato.label}': falta geometria (punto_inicial/punto_final); "
            "correr geometria_etabs.poblar_geometria_vigas primero.",
        )

    nivel = mapa_niveles.get(dato.story)
    if nivel is None:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="viga", nivel=dato.story, creado=False,
            aviso=f"Viga '{dato.label}': no hay Level de Revit para el Story '{dato.story}'.",
        )

    nombre_tipo = nombre_tipo_rectangular(dato.b_cm, dato.h_cm)
    simbolo = _obtener_o_duplicar_simbolo(
        doc, simbolo_base, nombre_tipo,
        {nombres_parametros["b"]: _cm_a_pies(dato.b_cm), nombres_parametros["h"]: _cm_a_pies(dato.h_cm)},
    )

    curva = Line.CreateBound(_punto_a_xyz(dato.punto_inicial), _punto_a_xyz(dato.punto_final))
    instancia = doc.Create.NewFamilyInstance(curva, simbolo, nivel, StructuralType.Beam)

    return ResultadoCreacion(
        id=dato.unique_name, tipo="viga", nivel=dato.story, creado=True,
        revit_element_id=str(instancia.Id.IntegerValue), punto=dato.punto_medio, etiqueta=dato.label,
    )


def _borde_base_muro(contorno):
    """De los vertices del Area/Pier (planar vertical) de ETABS, devuelve
    los dos puntos de menor Z (borde inferior) y la altura (diferencia de
    Z entre el borde inferior y el superior).

    Solo cubre el caso de un muro plano rectangular de un solo panel --
    ver limitacion en el plan (seccion 3bis)."""
    z_min = min(p[2] for p in contorno)
    z_max = max(p[2] for p in contorno)
    inferiores = [p for p in contorno if abs(p[2] - z_min) < 1e-6]
    return inferiores[0], inferiores[1], (z_max - z_min)


def crear_muro(
    doc,
    dato: DatoMuro,
    mapa_niveles: Dict[str, "object"],
    tipo_base,
) -> ResultadoCreacion:
    from Autodesk.Revit.DB import Line
    from Autodesk.Revit.DB.Structure import StructuralWallUsage
    from Autodesk.Revit.DB import Wall

    if not dato.contorno or len(dato.contorno) < 2:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="muro", nivel=dato.story, creado=False,
            aviso=f"Muro '{dato.pier}': falta geometria (contorno); "
            "correr geometria_etabs.poblar_geometria_muros primero.",
        )

    nivel = mapa_niveles.get(dato.story)
    if nivel is None:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="muro", nivel=dato.story, creado=False,
            aviso=f"Muro '{dato.pier}': no hay Level de Revit para el Story '{dato.story}'.",
        )

    p1, p2, altura_m = _borde_base_muro(dato.contorno)
    nombre_tipo = nombre_tipo_muro(dato.espesor_cm)
    tipo = _obtener_o_duplicar_simbolo(doc, tipo_base, nombre_tipo, {})

    curva = Line.CreateBound(_punto_a_xyz(p1), _punto_a_xyz(p2))
    muro = Wall.Create(
        doc, curva, tipo.Id, nivel.Id, _m_a_pies(altura_m), 0.0, False, True,
    )
    try:
        muro.StructuralUsage = StructuralWallUsage.Bearing
    except Exception:
        pass

    return ResultadoCreacion(
        id=dato.unique_name, tipo="muro", nivel=dato.story, creado=True,
        revit_element_id=str(muro.Id.IntegerValue), punto=dato.centroide, etiqueta=dato.pier,
    )


def crear_losa(
    doc,
    dato: DatoLosa,
    mapa_niveles: Dict[str, "object"],
    tipo_base,
) -> ResultadoCreacion:
    from Autodesk.Revit.DB import CurveLoop, Line, Floor

    if not dato.contorno or len(dato.contorno) < 3:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="losa", nivel=dato.story, creado=False,
            aviso=f"Losa '{dato.unique_name}': falta geometria (contorno); "
            "correr geometria_etabs.poblar_geometria_losas primero.",
        )

    nivel = mapa_niveles.get(dato.story)
    if nivel is None:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="losa", nivel=dato.story, creado=False,
            aviso=f"Losa '{dato.unique_name}': no hay Level de Revit para el Story '{dato.story}'.",
        )

    nombre_tipo = nombre_tipo_losa(dato.h_cm)
    tipo = _obtener_o_duplicar_simbolo(doc, tipo_base, nombre_tipo, {})

    puntos = [_punto_a_xyz(p) for p in dato.contorno]
    bucle = CurveLoop()
    for i in range(len(puntos)):
        bucle.Append(Line.CreateBound(puntos[i], puntos[(i + 1) % len(puntos)]))

    losa = Floor.Create(doc, [bucle], tipo.Id, nivel.Id)

    return ResultadoCreacion(
        id=dato.unique_name, tipo="losa", nivel=dato.story, creado=True,
        revit_element_id=str(losa.Id.IntegerValue), punto=dato.centroide,
    )
