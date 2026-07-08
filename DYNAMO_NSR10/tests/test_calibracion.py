import math
import unittest

from motor_correlacion.calibracion import ParReferencia, calcular_transformacion, error_residual


class TestCalibracion(unittest.TestCase):
    def test_traslacion_pura(self):
        pares = [
            ParReferencia("A", (0, 0), (100, 50)),
            ParReferencia("B", (10, 0), (110, 50)),
        ]
        t = calcular_transformacion(pares)
        self.assertAlmostEqual(t.angulo_rad, 0.0, places=6)
        self.assertAlmostEqual(t.traslacion_x, 100, places=6)
        self.assertAlmostEqual(t.traslacion_y, 50, places=6)
        self.assertAlmostEqual(error_residual(t, pares), 0.0, places=6)

    def test_rotacion_90_grados_mas_traslacion(self):
        # R(90): (x,y) -> (-y,x); traslacion (5,5)
        pares = [
            ParReferencia("A", (0, 0), (5, 5)),
            ParReferencia("B", (1, 0), (5, 6)),
            ParReferencia("C", (0, 1), (4, 5)),
        ]
        t = calcular_transformacion(pares)
        self.assertAlmostEqual(t.angulo_rad, math.pi / 2, places=5)
        self.assertAlmostEqual(t.traslacion_x, 5, places=5)
        self.assertAlmostEqual(t.traslacion_y, 5, places=5)
        self.assertAlmostEqual(error_residual(t, pares), 0.0, places=5)

    def test_rotacion_30_grados_round_trip(self):
        theta = math.radians(30)
        c, s = math.cos(theta), math.sin(theta)
        tx, ty = 3.0, -2.0

        def transformar(p):
            x, y = p
            return (c * x - s * y + tx, s * x + c * y + ty)

        puntos_etabs = [(0, 0), (10, 0), (0, 10)]
        pares = [ParReferencia(f"P{i}", p, transformar(p)) for i, p in enumerate(puntos_etabs)]

        t = calcular_transformacion(pares)
        self.assertAlmostEqual(t.angulo_rad, theta, places=5)
        self.assertAlmostEqual(t.traslacion_x, tx, places=5)
        self.assertAlmostEqual(t.traslacion_y, ty, places=5)
        self.assertLess(error_residual(t, pares), 1e-6)

    def test_aplicar_transforma_punto_individual(self):
        pares = [
            ParReferencia("A", (0, 0), (100, 50)),
            ParReferencia("B", (10, 0), (110, 50)),
        ]
        t = calcular_transformacion(pares)
        x, y = t.aplicar((20, 0))
        self.assertAlmostEqual(x, 120, places=6)
        self.assertAlmostEqual(y, 50, places=6)

    def test_menos_de_dos_pares_lanza_error(self):
        with self.assertRaises(ValueError):
            calcular_transformacion([ParReferencia("A", (0, 0), (1, 1))])

    def test_puntos_degenerados_lanzan_error(self):
        pares = [
            ParReferencia("A", (5, 5), (1, 1)),
            ParReferencia("B", (5, 5), (1, 1)),
        ]
        with self.assertRaises(ValueError):
            calcular_transformacion(pares)


if __name__ == "__main__":
    unittest.main()
