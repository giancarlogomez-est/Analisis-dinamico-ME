import unittest

from motor_nsr10 import walls


class TestDosCapas(unittest.TestCase):
    def test_muro_delgado_no_requiere_dos_capas(self):
        self.assertFalse(walls.requiere_dos_capas(20))

    def test_muro_grueso_requiere_dos_capas(self):
        self.assertTrue(walls.requiere_dos_capas(30))

    def test_limite_exacto_no_requiere(self):
        self.assertFalse(walls.requiere_dos_capas(25))


class TestVerificacionCuantiaMuro(unittest.TestCase):
    def test_ajusta_a_minimo_025_por_ciento(self):
        v = walls.verificar_cuantia_muro(as_requerido_cm2_m=3.0, espesor_cm=20, direccion="vertical")
        self.assertAlmostEqual(v.as_minimo_cm2_m, 5.0)  # 0.0025 * 20 * 100
        self.assertEqual(v.as_diseno_cm2_m, 5.0)
        self.assertTrue(v.advertencias)
        self.assertFalse(v.dos_capas)

    def test_sin_advertencia_si_ya_cumple(self):
        v = walls.verificar_cuantia_muro(as_requerido_cm2_m=8.0, espesor_cm=20, direccion="horizontal")
        self.assertFalse(v.advertencias)


class TestElementoBorde(unittest.TestCase):
    def test_sin_dato_pide_revision_manual(self):
        nota = walls.necesita_elemento_borde_revision_manual()
        self.assertIn("Revision manual", nota)

    def test_con_dato_incluye_valor_recibido(self):
        nota = walls.necesita_elemento_borde_revision_manual(profundidad_eje_neutro_cm=35.5)
        self.assertIn("35.5", nota)


if __name__ == "__main__":
    unittest.main()
