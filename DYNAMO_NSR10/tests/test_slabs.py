import unittest

from motor_nsr10 import slabs


class TestRhoMinTemperatura(unittest.TestCase):
    def test_fy_420_es_0018(self):
        self.assertAlmostEqual(slabs.rho_min_temperatura(420), 0.0018)

    def test_fy_mayor_reduce_proporcional(self):
        self.assertAlmostEqual(slabs.rho_min_temperatura(500), 0.0018 * 420 / 500)

    def test_no_baja_del_piso_0014(self):
        self.assertAlmostEqual(slabs.rho_min_temperatura(600), 0.0014)


class TestEspaciamientoLosa(unittest.TestCase):
    def test_domina_3h(self):
        self.assertAlmostEqual(slabs.espaciamiento_max_losa_cm(h_cm=10), 30.0)

    def test_domina_450mm(self):
        self.assertAlmostEqual(slabs.espaciamiento_max_losa_cm(h_cm=20), 45.0)


class TestVerificacionCuantiaLosa(unittest.TestCase):
    def test_ajusta_a_minimo(self):
        v = slabs.verificar_cuantia_losa(as_requerido_cm2_m=2.0, h_cm=15, fy_mpa=420)
        self.assertAlmostEqual(v.as_minimo_cm2_m, 2.7)
        self.assertEqual(v.as_diseno_cm2_m, v.as_minimo_cm2_m)
        self.assertTrue(v.advertencias)

    def test_sin_advertencia_si_ya_cumple(self):
        v = slabs.verificar_cuantia_losa(as_requerido_cm2_m=5.0, h_cm=15, fy_mpa=420)
        self.assertFalse(v.advertencias)
        self.assertEqual(v.as_diseno_cm2_m, 5.0)


if __name__ == "__main__":
    unittest.main()
