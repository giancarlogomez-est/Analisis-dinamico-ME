"""Esquema de datos del Modulo 0 (creacion de columnas/vigas/muros/losas en
Revit a partir de la geometria de ETABS -- ver seccion 3bis del plan).

`ResultadoCreacion` es deliberadamente identico en forma a
`motor_correlacion.modelo.ResultadoEmparejamiento` en lo que le importa al
Modulo 4 (escritura de parametros/refuerzo): un id de origen ETABS vinculado
a un ElementId de Revit. Eso permite que `pipeline.resultados_emparejamiento`
traduzca uno en el otro sin que el Modulo 4 necesite saber si el vinculo
vino de crear el elemento o de emparejarlo con algo ya modelado.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

Punto3D = Tuple[float, float, float]


@dataclass
class ResultadoCreacion:
    id: str  # unique_name de ETABS (mismo id que usa motor_etabs / design_engine)
    tipo: str  # "viga", "columna", "muro", "losa"
    nivel: str  # Story de ETABS / Level de Revit
    creado: bool
    revit_element_id: Optional[str] = None
    punto: Optional[Punto3D] = None
    etiqueta: Optional[str] = None
    aviso: Optional[str] = None


@dataclass
class ResumenCreacion:
    resultados: List[ResultadoCreacion] = field(default_factory=list)

    @property
    def creados(self) -> List[ResultadoCreacion]:
        return [r for r in self.resultados if r.creado]

    @property
    def fallidos(self) -> List[ResultadoCreacion]:
        return [r for r in self.resultados if not r.creado]

    @property
    def tasa_exito(self) -> float:
        if not self.resultados:
            return 0.0
        return len(self.creados) / len(self.resultados)

    @property
    def avisos(self) -> List[str]:
        return [r.aviso for r in self.resultados if r.aviso]

    def conteo_por_tipo(self) -> dict:
        conteo: dict = {}
        for r in self.resultados:
            entrada = conteo.setdefault(r.tipo, {"creados": 0, "fallidos": 0})
            entrada["creados" if r.creado else "fallidos"] += 1
        return conteo
