import math
import unittest

from motor_correlacion.calibracion import ParReferencia
from motor_correlacion.modelo import ElementoDestino, ElementoOrigen
from motor_correlacion.pipeline import correlacionar


def _transformar(punto_xy, theta, tx, ty):
    x, y = punto_xy
    c, s = math.cos(theta), math.sin(theta)
    return (c * x - s * y + tx, s * x + c * y + ty)


class TestPipelineCorrelacion(unittest.TestCase):
    def setUp(self):
        self.theta = math.radians(15)
        self.tx, self.ty = 500.0, 300.0

        self.pares_referencia = [
            ParReferencia("REF1", (0, 0), _transformar((0, 0), self.theta, self.tx, self.ty)),
            ParReferencia("REF2", (20, 0), _transformar((20, 0), self.theta, self.tx, self.ty)),
        ]

        punto_col_revit = _transformar((5, 5), self.theta, self.tx, self.ty)
        punto_viga_revit = _transformar((10, 0), self.theta, self.tx, self.ty)

        self.origenes = [
            ElementoOrigen(id="COL1", tipo="columna", nivel="Nivel 1", punto=(5, 5, 0), etiqueta="C1"),
            ElementoOrigen(id="V1", tipo="viga", nivel="Nivel 1", punto=(10, 0, 0), etiqueta="B1"),
            ElementoOrigen(id="SINMATCH_COL", tipo="columna", nivel="Nivel 99", punto=(0, 0, 0)),
        ]
        self.destinos = [
            ElementoDestino(id="D_COL1", tipo="columna", nivel="Nivel 1", punto=(*punto_col_revit, 0), etiqueta="C1"),
            ElementoDestino(id="D_V1", tipo="viga", nivel="Nivel 1", punto=(*punto_viga_revit, 0), etiqueta="B1"),
        ]

    def test_calibracion_recupera_la_transformacion_real(self):
        resultado = correlacionar(self.origenes, self.destinos, self.pares_referencia, tolerancia_m=0.05)
        self.assertAlmostEqual(resultado.transformacion.angulo_rad, self.theta, places=5)
        self.assertLess(resultado.error_calibracion_m, 1e-6)

    def test_elementos_geometricamente_coincidentes_quedan_resueltos(self):
        resultado = correlacionar(self.origenes, self.destinos, self.pares_referencia, tolerancia_m=0.05)
        por_id = {r.origen.id: r for r in resultado.resultados}
        self.assertTrue(por_id["COL1"].resuelto)
        self.assertEqual(por_id["COL1"].destino.id, "D_COL1")
        self.assertTrue(por_id["V1"].resuelto)
        self.assertEqual(por_id["V1"].destino.id, "D_V1")

    def test_elemento_de_otro_nivel_queda_sin_match(self):
        resultado = correlacionar(self.origenes, self.destinos, self.pares_referencia, tolerancia_m=0.05)
        por_id = {r.origen.id: r for r in resultado.resultados}
        self.assertFalse(por_id["SINMATCH_COL"].resuelto)
        self.assertEqual(por_id["SINMATCH_COL"].criterio, "sin_candidatos")

    def test_tasa_exito_y_reporte(self):
        resultado = correlacionar(self.origenes, self.destinos, self.pares_referencia, tolerancia_m=0.05)
        self.assertAlmostEqual(resultado.tasa_exito, 2 / 3, places=6)
        self.assertEqual(len(resultado.reporte_excepciones), 1)
        self.assertIn("SINMATCH_COL", resultado.reporte_excepciones[0])


if __name__ == "__main__":
    unittest.main()
