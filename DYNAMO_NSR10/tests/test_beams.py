import unittest

from motor_nsr10 import beams
from motor_nsr10.constants import DES, DMO


class TestBeta1(unittest.TestCase):
    def test_fc_bajo_28_es_085(self):
        self.assertAlmostEqual(beams.beta1(21), 0.85)
        self.assertAlmostEqual(beams.beta1(28), 0.85)

    def test_fc_alto_reduce_beta1(self):
        self.assertAlmostEqual(beams.beta1(35), 0.80)
        self.assertAlmostEqual(beams.beta1(42), 0.75)

    def test_beta1_no_baja_de_065(self):
        self.assertAlmostEqual(beams.beta1(70), 0.65)


class TestCuantiasViga(unittest.TestCase):
    def test_rho_min_domina_1_4_sobre_fy_para_concreto_usual(self):
        # fc=21 MPa, fy=420 MPa: 1.4/fy (0.00333) > 0.25*sqrt(fc)/fy (0.00273)
        rho_min = beams.rho_min_viga(21, 420)
        self.assertAlmostEqual(rho_min, 1.4 / 420, places=6)

    def test_rho_max_valor_esperado_fc21_fy420(self):
        # beta1=0.85, c/d=0.003/0.007=3/7, rho_max=0.85*21*0.85*(3/7)/420
        rho_max = beams.rho_max_viga(21, 420)
        self.assertAlmostEqual(rho_max, 0.015482, places=5)

    def test_verificacion_ajusta_a_minimo(self):
        v = beams.verificar_cuantia_viga(as_requerido_cm2=3.0, b_cm=30, d_cm=45, fc_mpa=21, fy_mpa=420)
        self.assertAlmostEqual(v.as_minimo_cm2, 4.5, places=2)
        self.assertEqual(v.as_diseno_cm2, v.as_minimo_cm2)
        self.assertTrue(v.advertencias)

    def test_verificacion_advierte_sobre_maximo(self):
        v = beams.verificar_cuantia_viga(as_requerido_cm2=25.0, b_cm=30, d_cm=45, fc_mpa=21, fy_mpa=420)
        self.assertLess(v.as_maximo_cm2, 25.0)
        self.assertTrue(v.advertencias)
        # No se recorta el As de diseno hacia abajo: solo se advierte.
        self.assertEqual(v.as_diseno_cm2, 25.0)

    def test_verificacion_sin_advertencias_en_rango_normal(self):
        v = beams.verificar_cuantia_viga(as_requerido_cm2=10.0, b_cm=30, d_cm=45, fc_mpa=21, fy_mpa=420)
        self.assertFalse(v.advertencias)
        self.assertEqual(v.as_diseno_cm2, 10.0)


class TestEstribosViga(unittest.TestCase):
    def test_zona_central_no_sismica(self):
        s = beams.espaciamiento_max_estribos_viga_cm(d_cm=45, en_zona_confinamiento=False)
        self.assertAlmostEqual(s, 22.5)

    def test_zona_confinamiento_des_domina_d_sobre_4(self):
        s = beams.espaciamiento_max_estribos_viga_cm(
            d_cm=45,
            nivel_disipacion=DES,
            en_zona_confinamiento=True,
            db_long_min_cm=1.91,
            db_estribo_cm=0.95,
        )
        self.assertAlmostEqual(s, 45 / 4)

    def test_zona_confinamiento_des_domina_8db_en_viga_muy_peraltada(self):
        s = beams.espaciamiento_max_estribos_viga_cm(
            d_cm=100,
            nivel_disipacion=DES,
            en_zona_confinamiento=True,
            db_long_min_cm=1.91,
            db_estribo_cm=0.95,
        )
        self.assertAlmostEqual(s, 8 * 1.91)

    def test_dmo_menos_estricto_que_des_en_luces_grandes(self):
        s_des = beams.espaciamiento_max_estribos_viga_cm(
            d_cm=100, nivel_disipacion=DES, en_zona_confinamiento=True,
            db_long_min_cm=1.91, db_estribo_cm=0.95,
        )
        s_dmo = beams.espaciamiento_max_estribos_viga_cm(
            d_cm=100, nivel_disipacion=DMO, en_zona_confinamiento=True,
        )
        self.assertGreater(s_dmo, s_des)

    def test_longitud_confinamiento_es_2h(self):
        self.assertAlmostEqual(beams.longitud_confinamiento_viga_cm(h_cm=50), 100)


if __name__ == "__main__":
    unittest.main()
