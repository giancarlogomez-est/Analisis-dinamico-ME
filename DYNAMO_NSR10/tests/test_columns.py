import unittest

from motor_nsr10 import columns
from motor_nsr10.constants import DES, DMO


class TestCuantiaColumna(unittest.TestCase):
    def test_ajusta_a_minimo_1_por_ciento(self):
        v = columns.verificar_cuantia_columna(as_requerido_cm2=10.0, b_cm=40, h_cm=40)
        self.assertAlmostEqual(v.as_minimo_cm2, 16.0)  # 1% de 1600 cm2
        self.assertEqual(v.as_diseno_cm2, 16.0)
        self.assertTrue(v.advertencias)

    def test_advierte_sobre_maximo_4_por_ciento(self):
        v = columns.verificar_cuantia_columna(as_requerido_cm2=70.0, b_cm=40, h_cm=40)
        self.assertAlmostEqual(v.as_maximo_cm2, 64.0)  # 4% de 1600 cm2
        self.assertTrue(v.advertencias)
        self.assertEqual(v.as_diseno_cm2, 70.0)

    def test_rango_normal_sin_advertencias(self):
        v = columns.verificar_cuantia_columna(as_requerido_cm2=30.0, b_cm=40, h_cm=40)
        self.assertFalse(v.advertencias)


class TestConfinamientoColumna(unittest.TestCase):
    def test_longitud_confinamiento_domina_altura_libre_sobre_6(self):
        lo = columns.longitud_confinamiento_columna_cm(h_mayor_cm=40, altura_libre_cm=300)
        self.assertAlmostEqual(lo, 50.0)  # max(300/6=50, 40, 45) = 50

    def test_longitud_confinamiento_domina_450mm(self):
        lo = columns.longitud_confinamiento_columna_cm(h_mayor_cm=40, altura_libre_cm=180)
        self.assertAlmostEqual(lo, 45.0)  # max(30, 40, 45) = 45

    def test_espaciamiento_domina_nucleo_sobre_4(self):
        s = columns.espaciamiento_confinamiento_columna_cm(
            db_long_min_cm=1.91, dimension_min_nucleo_cm=32, hx_cm=25, nivel_disipacion=DES
        )
        self.assertAlmostEqual(s, 8.0)  # 32/4 = 8, menor que 6*1.91 y que so

    def test_espaciamiento_domina_so_formula(self):
        s = columns.espaciamiento_confinamiento_columna_cm(
            db_long_min_cm=2.87, dimension_min_nucleo_cm=80, hx_cm=30, nivel_disipacion=DES
        )
        self.assertAlmostEqual(s, 10.0 + (35.0 - 30.0) / 3.0, places=4)

    def test_dmo_es_menos_estricto_que_des(self):
        s_des = columns.espaciamiento_confinamiento_columna_cm(
            db_long_min_cm=2.87, dimension_min_nucleo_cm=80, hx_cm=30, nivel_disipacion=DES
        )
        s_dmo = columns.espaciamiento_confinamiento_columna_cm(
            db_long_min_cm=2.87, dimension_min_nucleo_cm=80, hx_cm=30, nivel_disipacion=DMO
        )
        self.assertGreater(s_dmo, s_des)


if __name__ == "__main__":
    unittest.main()
