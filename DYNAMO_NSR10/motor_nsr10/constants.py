"""Catalogo de barras y constantes generales usadas por el motor NSR-10.

Todas las longitudes internas se manejan en centimetros (cm) y las areas
en centimetros cuadrados (cm2), salvo que se indique lo contrario. Los
esfuerzos (fc, fy) se manejan en MPa, consistente con las formulas del
Titulo C de la NSR-10 (equivalentes a ACI 318).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Barra:
    designacion: str
    diametro_mm: float
    area_cm2: float

    @property
    def diametro_cm(self) -> float:
        return self.diametro_mm / 10.0


# Barras corrugadas grado 60 (PDR60) de uso comun en Colombia (ASTM A706/A615).
CATALOGO_BARRAS = {
    "#3": Barra("#3", 9.5, 0.71),
    "#4": Barra("#4", 12.7, 1.29),
    "#5": Barra("#5", 15.9, 1.99),
    "#6": Barra("#6", 19.1, 2.84),
    "#7": Barra("#7", 22.2, 3.87),
    "#8": Barra("#8", 25.4, 5.10),
    "#9": Barra("#9", 28.7, 6.45),
    "#10": Barra("#10", 32.3, 8.19),
    "#11": Barra("#11", 35.8, 10.06),
}

# Orden por defecto para la busqueda de combinaciones (de menor a mayor diametro).
ORDEN_BARRAS_LONGITUDINALES = ["#4", "#5", "#6", "#7", "#8", "#9", "#10"]
ORDEN_BARRAS_ESTRIBOS = ["#3", "#4", "#5"]

# Niveles de disipacion de energia sismica (NSR-10 A.3.3 / Capitulo C.21).
DES = "DES"  # Disipacion Especial de Energia
DMO = "DMO"  # Disipacion Moderada de Energia
DMI = "DMI"  # Disipacion Minima de Energia
NIVELES_DISIPACION = (DES, DMO, DMI)

# Materiales tipicos por defecto (pueden sobreescribirse por proyecto).
FY_DEFECTO_MPA = 420.0  # Acero PDR60 grado 60
FC_DEFECTO_MPA = 21.0  # Concreto de 3000 psi aprox.

# Espaciamiento libre minimo entre barras (C.7.6.1): el mayor entre 25 mm,
# el diametro de la barra, y (4/3) del tamano maximo del agregado.
ESPACIAMIENTO_LIBRE_MIN_CM = 2.5
