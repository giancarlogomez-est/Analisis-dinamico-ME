"""Geometria pura del Modulo 5 (Rebar, Fase 2): calcula las curvas guia
(lineas rectas para barras longitudinales, poligonos cerrados para
estribos/zunchos, mallas para muros/losas) que despues consume
`creacion_revit.py` para llamar `Rebar.CreateFromCurves`.

Todo este archivo es logica vectorial pura (sin Revit ni ETABS de por
medio) -- por eso esta completamente cubierto por pruebas unitarias,
igual que `motor_nsr10`. Trabaja en las mismas unidades que el resto del
proyecto: coordenadas en metros, dimensiones de seccion/recubrimiento en
centimetros (la conversion cm->m ocurre dentro de cada funcion).

Limitaciones deliberadas (ver seccion 6 del plan):
- La orientacion en planta de columnas no se modela (se asume seccion
  alineada con los ejes globales X/Y); si la columna esta rotada, hay que
  ajustar `ejes_locales_frame` o rotar los offsets resultantes.
- Los muros y losas se tratan como un unico panel plano recto (mismo
  supuesto que `centroide_area` en motor_correlacion/etabs_geometria.py).
"""

import math
from typing import List, Optional, Tuple

Punto3D = Tuple[float, float, float]
Linea = Tuple[Punto3D, Punto3D]

EJE_VERTICAL: Punto3D = (0.0, 0.0, 1.0)
EJE_X: Punto3D = (1.0, 0.0, 0.0)


def _resta(a: Punto3D, b: Punto3D) -> Punto3D:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _suma(a: Punto3D, b: Punto3D) -> Punto3D:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _escala(v: Punto3D, s: float) -> Punto3D:
    return (v[0] * s, v[1] * s, v[2] * s)


def _norma(v: Punto3D) -> float:
    return math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)


def _normalizar(v: Punto3D) -> Punto3D:
    n = _norma(v)
    if n < 1e-9:
        raise ValueError("vector de longitud cero, no se puede normalizar")
    return _escala(v, 1.0 / n)


def _cruz(a: Punto3D, b: Punto3D) -> Punto3D:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def ejes_locales_frame(punto_inicial: Punto3D, punto_final: Punto3D) -> Tuple[Punto3D, Punto3D, Punto3D]:
    """Ejes locales unitarios de un elemento tipo Frame (viga/columna):
    (eje_axial, eje_ancho, eje_alto).

    - `eje_axial`: a lo largo del elemento (de punto_inicial a punto_final).
    - `eje_ancho`/`eje_alto`: perpendiculares entre si y al eje axial,
      correspondientes a las dimensiones b_cm/h_cm de la seccion.

    Para un elemento horizontal (viga), `eje_ancho` sale horizontal
    (perpendicular al eje axial) y `eje_alto` vertical -- coincide con la
    intuicion de planta/elevacion. Para un elemento vertical (columna), el
    eje axial es paralelo a EJE_VERTICAL y no hay una unica perpendicular
    horizontal bien definida: se usa EJE_X como `eje_ancho` de forma
    arbitraria (la rotacion real de la columna en planta no se modela,
    ver limitacion en el encabezado de este archivo).
    """
    axial = _normalizar(_resta(punto_final, punto_inicial))
    perpendicular_vertical = _cruz(axial, EJE_VERTICAL)
    if _norma(perpendicular_vertical) < 1e-6:
        ancho = EJE_X
    else:
        ancho = _normalizar(perpendicular_vertical)
    alto = _normalizar(_cruz(ancho, axial))
    return axial, ancho, alto


def linea_con_offset(
    punto_inicial: Punto3D, punto_final: Punto3D, eje_ancho: Punto3D, eje_alto: Punto3D,
    offset_ancho_cm: float, offset_alto_cm: float,
) -> Linea:
    """Traslada el segmento (punto_inicial, punto_final) dentro del plano
    de la seccion, `offset_ancho_cm` en la direccion `eje_ancho` y
    `offset_alto_cm` en la direccion `eje_alto`."""
    desplazamiento = _suma(_escala(eje_ancho, offset_ancho_cm / 100.0), _escala(eje_alto, offset_alto_cm / 100.0))
    return (_suma(punto_inicial, desplazamiento), _suma(punto_final, desplazamiento))


def _distribuir_en_capas(numero_barras: int, capas: int) -> List[int]:
    """Reparte `numero_barras` en `capas` capas lo mas parejo posible
    (la primera capa se lleva el resto si no divide exacto), ej.
    (7, 2) -> [4, 3]."""
    if capas <= 0:
        raise ValueError("capas debe ser >= 1")
    base = numero_barras // capas
    resto = numero_barras % capas
    return [base + 1 if i < resto else base for i in range(capas)]


def offsets_capa(
    numero_barras: int, ancho_disponible_cm: float, recubrimiento_cm: float,
    diametro_estribo_cm: float, diametro_barra_cm: float,
) -> List[float]:
    """Offsets (cm, desde el eje centrado de la seccion) de cada barra de
    una capa, distribuidas uniformemente dentro del nucleo disponible tras
    descontar recubrimiento y estribo. Con 1 barra, se centra."""
    borde_util_cm = ancho_disponible_cm / 2.0 - (recubrimiento_cm + diametro_estribo_cm + diametro_barra_cm / 2.0)
    if borde_util_cm < 0:
        raise ValueError("la seccion no tiene espacio util para el recubrimiento/estribo/barra dados")
    if numero_barras <= 1:
        return [0.0]
    paso_cm = (2 * borde_util_cm) / (numero_barras - 1)
    return [-borde_util_cm + i * paso_cm for i in range(numero_barras)]


def barras_longitudinales_viga(
    punto_inicial: Punto3D, punto_final: Punto3D, b_cm: float, h_cm: float,
    recubrimiento_cm: float, diametro_estribo_cm: float, diametro_barra_cm: float,
    numero_barras: int, capas: int, cara: str,
) -> List[Linea]:
    """Lineas de las barras longitudinales de una cara (top/bottom) de una
    viga. Si `capas` > 1, las capas adicionales se apilan hacia el centro
    de la seccion separadas por `diametro_barra_cm` (sin espaciamiento
    libre adicional entre capas -- una aproximacion razonable para
    planeacion, no un detallado final)."""
    if cara not in ("top", "bottom"):
        raise ValueError("cara debe ser 'top' o 'bottom'")

    axial, ancho, alto = ejes_locales_frame(punto_inicial, punto_final)
    signo = 1.0 if cara == "top" else -1.0
    borde_alto_cm = h_cm / 2.0 - recubrimiento_cm - diametro_estribo_cm - diametro_barra_cm / 2.0

    lineas: List[Linea] = []
    for indice_capa, cantidad in enumerate(_distribuir_en_capas(numero_barras, capas)):
        offset_alto_cm = signo * (borde_alto_cm - indice_capa * diametro_barra_cm)
        for offset_ancho_cm in offsets_capa(cantidad, b_cm, recubrimiento_cm, diametro_estribo_cm, diametro_barra_cm):
            lineas.append(linea_con_offset(punto_inicial, punto_final, ancho, alto, offset_ancho_cm, offset_alto_cm))
    return lineas


def _repartir_proporcional(total: int, pesos: List[float]) -> List[int]:
    """Reparte `total` unidades enteras proporcionalmente a `pesos`
    (metodo de restos mayores, evita perder/sobre-asignar unidades por
    redondeo)."""
    suma_pesos = sum(pesos)
    if total <= 0:
        return [0] * len(pesos)
    if suma_pesos <= 0:
        crudo = [total / len(pesos)] * len(pesos)
    else:
        crudo = [total * p / suma_pesos for p in pesos]
    base = [int(math.floor(x)) for x in crudo]
    faltan = total - sum(base)
    orden_restos = sorted(range(len(pesos)), key=lambda i: crudo[i] - base[i], reverse=True)
    for i in range(faltan):
        base[orden_restos[i % len(orden_restos)]] += 1
    return base


def _puntos_intermedios(a: Tuple[float, float], b: Tuple[float, float], n: int) -> List[Tuple[float, float]]:
    if n <= 0:
        return []
    return [(a[0] + (b[0] - a[0]) * (i + 1) / (n + 1), a[1] + (b[1] - a[1]) * (i + 1) / (n + 1)) for i in range(n)]


def offsets_perimetro_columna(
    numero_barras: int, b_cm: float, h_cm: float, recubrimiento_cm: float,
    diametro_estribo_cm: float, diametro_barra_cm: float,
) -> List[Tuple[float, float]]:
    """Offsets (offset_ancho_cm, offset_alto_cm) de cada barra longitudinal
    de una columna rectangular: una barra fija en cada esquina (exigido
    para amarrar el estribo, C.7.10) y el resto repartido proporcionalmente
    a la longitud de cada uno de los 4 lados, espaciadas uniformemente
    entre las esquinas de ese lado.

    Requiere `numero_barras` >= 4. La orientacion de la seccion no esta
    rotada (ver `ejes_locales_frame`)."""
    if numero_barras < 4:
        raise ValueError("una columna necesita al menos 4 barras longitudinales (una por esquina)")

    medio_ancho_cm = b_cm / 2.0 - recubrimiento_cm - diametro_estribo_cm - diametro_barra_cm / 2.0
    medio_alto_cm = h_cm / 2.0 - recubrimiento_cm - diametro_estribo_cm - diametro_barra_cm / 2.0
    if medio_ancho_cm <= 0 or medio_alto_cm <= 0:
        raise ValueError("la seccion no tiene espacio util para el recubrimiento/estribo/barra dados")

    esquinas = [
        (-medio_ancho_cm, -medio_alto_cm), (medio_ancho_cm, -medio_alto_cm),
        (medio_ancho_cm, medio_alto_cm), (-medio_ancho_cm, medio_alto_cm),
    ]
    restantes = numero_barras - 4
    if restantes == 0:
        return esquinas

    lado_ancho_cm = 2 * medio_ancho_cm
    lado_alto_cm = 2 * medio_alto_cm
    conteos = _repartir_proporcional(restantes, [lado_ancho_cm, lado_alto_cm, lado_ancho_cm, lado_alto_cm])

    offsets = list(esquinas)
    for i in range(4):
        offsets += _puntos_intermedios(esquinas[i], esquinas[(i + 1) % 4], conteos[i])
    return offsets


def barras_longitudinales_columna(
    punto_inicial: Punto3D, punto_final: Punto3D, b_cm: float, h_cm: float,
    recubrimiento_cm: float, diametro_estribo_cm: float, diametro_barra_cm: float, numero_barras: int,
) -> List[Linea]:
    axial, ancho, alto = ejes_locales_frame(punto_inicial, punto_final)
    offsets = offsets_perimetro_columna(numero_barras, b_cm, h_cm, recubrimiento_cm, diametro_estribo_cm, diametro_barra_cm)
    return [linea_con_offset(punto_inicial, punto_final, ancho, alto, ox, oy) for ox, oy in offsets]


def estaciones_estribos(
    longitud_m: float, esp_confinamiento_cm: float, esp_central_cm: float,
    longitud_confinamiento_cm: float, borde_extremo_cm: float = 5.0,
) -> List[float]:
    """Distancias (m, desde punto_inicial) donde va cada estribo/zuncho a
    lo largo de un elemento de longitud `longitud_m`: espaciamiento de
    confinamiento en `longitud_confinamiento_cm` desde cada extremo,
    espaciamiento central en el tramo intermedio. El primer/ultimo
    estribo se deja a `borde_extremo_cm` de la cara del apoyo (practica
    constructiva, no exactamente en el nodo).

    Si la zona de confinamiento de ambos extremos se superpone (elemento
    corto), se usa espaciamiento de confinamiento en todo el largo."""
    lc_m = longitud_confinamiento_cm / 100.0
    e_conf_m = esp_confinamiento_cm / 100.0
    e_cen_m = esp_central_cm / 100.0
    borde_m = borde_extremo_cm / 100.0

    if borde_m >= longitud_m - borde_m:
        return []

    if 2 * lc_m >= longitud_m:
        estaciones = []
        x = borde_m
        while x <= longitud_m - borde_m + 1e-9:
            estaciones.append(round(x, 4))
            x += e_conf_m
        return estaciones

    estaciones = []
    x = borde_m
    while x <= lc_m + 1e-9:
        estaciones.append(round(x, 4))
        x += e_conf_m

    x = estaciones[-1] + e_cen_m
    limite_central = longitud_m - lc_m
    while x <= limite_central + 1e-9:
        estaciones.append(round(x, 4))
        x += e_cen_m

    cola = []
    x = longitud_m - borde_m
    while x >= limite_central - 1e-9 and x > estaciones[-1] + 1e-9:
        cola.append(round(x, 4))
        x -= e_conf_m
    estaciones.extend(sorted(cola))
    return estaciones


def esquinas_estribo(
    punto_centro: Punto3D, eje_ancho: Punto3D, eje_alto: Punto3D, b_cm: float, h_cm: float, recubrimiento_cm: float,
) -> List[Punto3D]:
    """Las 4 esquinas (sin cerrar) del estribo/zuncho perimetral de una
    seccion rectangular, centrado en `punto_centro`, medido al eje de la
    varilla de estribo (a `recubrimiento_cm` de la cara de concreto)."""
    medio_ancho_m = (b_cm / 2.0 - recubrimiento_cm) / 100.0
    medio_alto_m = (h_cm / 2.0 - recubrimiento_cm) / 100.0
    if medio_ancho_m <= 0 or medio_alto_m <= 0:
        raise ValueError("la seccion no tiene espacio util para el recubrimiento dado")
    esquinas_locales = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    return [
        _suma(punto_centro, _suma(_escala(eje_ancho, s * medio_ancho_m), _escala(eje_alto, t * medio_alto_m)))
        for s, t in esquinas_locales
    ]


def estribos_rectangulares(
    punto_inicial: Punto3D, punto_final: Punto3D, b_cm: float, h_cm: float, recubrimiento_cm: float,
    esp_confinamiento_cm: float, esp_central_cm: float, longitud_confinamiento_cm: float,
) -> List[List[Punto3D]]:
    """Poligonos (4 esquinas cada uno, sin cerrar) de los estribos/zunchos
    a lo largo de un elemento tipo Frame (viga u columna), en las
    estaciones que calcula `estaciones_estribos`."""
    axial, ancho, alto = ejes_locales_frame(punto_inicial, punto_final)
    longitud_m = _norma(_resta(punto_final, punto_inicial))
    estaciones_m = estaciones_estribos(longitud_m, esp_confinamiento_cm, esp_central_cm, longitud_confinamiento_cm)
    return [
        esquinas_estribo(_suma(punto_inicial, _escala(axial, s)), ancho, alto, b_cm, h_cm, recubrimiento_cm)
        for s in estaciones_m
    ]


def borde_base_altura_muro(contorno: List[Punto3D]) -> Tuple[Punto3D, Punto3D, float]:
    """De los vertices del Area/Pier (panel plano vertical) de ETABS,
    devuelve los dos puntos del borde inferior (menor Z) y la altura del
    panel (diferencia entre Z maximo y minimo).

    Solo cubre el caso de un muro plano de un solo panel rectangular --
    misma limitacion que en `motor_creacion/creacion_revit.py`."""
    z_min = min(p[2] for p in contorno)
    z_max = max(p[2] for p in contorno)
    inferiores = [p for p in contorno if abs(p[2] - z_min) < 1e-6]
    if len(inferiores) < 2:
        raise ValueError("no se encontraron 2 vertices en el borde inferior del muro")
    return inferiores[0], inferiores[1], (z_max - z_min)


def _offsets_capas_muro(espesor_cm: float, recubrimiento_cm: float, dos_capas: bool) -> List[float]:
    if not dos_capas:
        return [0.0]
    medio_espesor_util_cm = espesor_cm / 2.0 - recubrimiento_cm
    if medio_espesor_util_cm <= 0:
        raise ValueError("el espesor del muro no deja espacio util para el recubrimiento dado")
    return [medio_espesor_util_cm, -medio_espesor_util_cm]


def barras_verticales_muro(
    p1: Punto3D, p2: Punto3D, altura_m: float, espesor_cm: float, recubrimiento_cm: float,
    espaciamiento_cm: float, dos_capas: bool,
) -> List[Linea]:
    """Barras verticales de un muro, distribuidas a lo largo de su
    longitud en planta (p1->p2) cada `espaciamiento_cm`, en 1 o 2 capas
    segun `dos_capas`."""
    eje_horizontal = _normalizar(_resta(p2, p1))
    eje_espesor = _normalizar(_cruz(EJE_VERTICAL, eje_horizontal))
    longitud_m = _norma(_resta(p2, p1))
    n = max(int(math.floor(longitud_m * 100.0 / espaciamiento_cm)), 0)
    offsets_espesor_cm = _offsets_capas_muro(espesor_cm, recubrimiento_cm, dos_capas)

    lineas: List[Linea] = []
    for i in range(n + 1):
        d_m = i * (longitud_m / n) if n > 0 else 0.0
        base = _suma(p1, _escala(eje_horizontal, d_m))
        tope = _suma(base, _escala(EJE_VERTICAL, altura_m))
        for offset_cm in offsets_espesor_cm:
            desplazamiento = _escala(eje_espesor, offset_cm / 100.0)
            lineas.append((_suma(base, desplazamiento), _suma(tope, desplazamiento)))
    return lineas


def barras_horizontales_muro(
    p1: Punto3D, p2: Punto3D, altura_m: float, espesor_cm: float, recubrimiento_cm: float,
    espaciamiento_cm: float, dos_capas: bool,
) -> List[Linea]:
    """Barras horizontales de un muro, distribuidas a lo largo de su
    altura cada `espaciamiento_cm`, en 1 o 2 capas segun `dos_capas`."""
    eje_horizontal = _normalizar(_resta(p2, p1))
    eje_espesor = _normalizar(_cruz(EJE_VERTICAL, eje_horizontal))
    n = max(int(math.floor(altura_m * 100.0 / espaciamiento_cm)), 0)
    offsets_espesor_cm = _offsets_capas_muro(espesor_cm, recubrimiento_cm, dos_capas)

    lineas: List[Linea] = []
    for i in range(n + 1):
        z_m = i * (altura_m / n) if n > 0 else 0.0
        base = _suma(p1, _escala(EJE_VERTICAL, z_m))
        extremo = _suma(p2, _escala(EJE_VERTICAL, z_m))
        for offset_cm in offsets_espesor_cm:
            desplazamiento = _escala(eje_espesor, offset_cm / 100.0)
            lineas.append((_suma(base, desplazamiento), _suma(extremo, desplazamiento)))
    return lineas


def malla_losa(
    contorno: List[Punto3D], espaciamiento_x_cm: float, espaciamiento_y_cm: float, offset_z_m: float,
) -> Tuple[List[Linea], List[Linea]]:
    """Barras de una capa (top o bottom) de la malla de una losa,
    aproximando el contorno por su caja envolvente en planta (valido para
    losas rectangulares/regulares -- misma limitacion que `centroide_area`
    en motor_correlacion/etabs_geometria.py para plantas muy irregulares).

    `offset_z_m` se suma a la cota promedio del contorno (se asume panel
    horizontal, Z aproximadamente constante) para ubicar la capa top o
    bottom. Devuelve (barras_direccion_x, barras_direccion_y)."""
    xs = [p[0] for p in contorno]
    ys = [p[1] for p in contorno]
    z_prom = sum(p[2] for p in contorno) / len(contorno) + offset_z_m
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)

    n_x = max(int(math.floor((x_max - x_min) * 100.0 / espaciamiento_x_cm)), 0)
    n_y = max(int(math.floor((y_max - y_min) * 100.0 / espaciamiento_y_cm)), 0)

    barras_x: List[Linea] = []
    for j in range(n_y + 1):
        y = y_min + j * ((y_max - y_min) / n_y) if n_y > 0 else (y_min + y_max) / 2.0
        barras_x.append(((x_min, y, z_prom), (x_max, y, z_prom)))

    barras_y: List[Linea] = []
    for i in range(n_x + 1):
        x = x_min + i * ((x_max - x_min) / n_x) if n_x > 0 else (x_min + x_max) / 2.0
        barras_y.append(((x, y_min, z_prom), (x, y_max, z_prom)))

    return barras_x, barras_y
