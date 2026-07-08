import unittest

from motor_nsr10 import design_engine


class TestDisenarViga(unittest.TestCase):
    def test_flujo_completo_sin_errores(self):
        r = design_engine.disenar_viga(
            as_req_top_cm2=3.0,
            as_req_bottom_cm2=10.0,
            b_cm=30,
            d_cm=45,
            h_cm=50,
            fc_mpa=21,
            fy_mpa=420,
        )
        self.assertTrue(r.barras_top.cumple)
        self.assertTrue(r.barras_bottom.cumple)
        self.assertLess(
            r.espaciamiento_estribos_confinamiento_cm, r.espaciamiento_estribos_central_cm
        )
        # As_top requerido (3.0) esta bajo el minimo -> debe generar advertencia
        self.assertTrue(r.advertencias)


class TestDisenarColumna(unittest.TestCase):
    def test_flujo_completo_sin_errores(self):
        r = design_engine.disenar_columna(
            as_req_total_cm2=10.0,
            b_cm=40,
            h_cm=40,
            altura_libre_cm=270,
            fc_mpa=21,
            fy_mpa=420,
        )
        self.assertTrue(r.barras.cumple)
        self.assertGreaterEqual(r.barras.numero_barras, 4)
        self.assertTrue(r.advertencias)  # ajuste a As_min (real, afecta Estado_Diseno)
        self.assertTrue(r.notas)  # nota de distribucion perimetral (informativa, no afecta Estado_Diseno)
        self.assertGreater(r.longitud_confinamiento_cm, 0)
        self.assertGreater(r.espaciamiento_confinamiento_cm, 0)

    def test_notas_presentes_incluso_sin_advertencias(self):
        r = design_engine.disenar_columna(
            as_req_total_cm2=30.0,  # dentro de rango (as_min=16, as_max=64): sin advertencias reales
            b_cm=40,
            h_cm=40,
            altura_libre_cm=270,
            fc_mpa=21,
            fy_mpa=420,
        )
        self.assertFalse(r.advertencias)
        self.assertTrue(r.notas)


class TestDisenarLosa(unittest.TestCase):
    def test_flujo_completo_sin_errores(self):
        r = design_engine.disenar_losa(as_req_cm2_m=2.0, h_cm=15)
        self.assertTrue(r.barras_por_metro.cumple)
        self.assertAlmostEqual(r.espaciamiento_max_cm, 45.0)


class TestDisenarMuro(unittest.TestCase):
    def test_flujo_completo_sin_errores(self):
        r = design_engine.disenar_muro(
            as_req_vertical_cm2_m=3.0,
            as_req_horizontal_cm2_m=3.0,
            espesor_cm=20,
        )
        self.assertTrue(r.barras_vertical_por_metro.cumple)
        self.assertTrue(r.barras_horizontal_por_metro.cumple)
        self.assertFalse(r.dos_capas)
        self.assertIn("Revision manual", r.nota_elemento_borde)

    def test_muro_grueso_marca_dos_capas(self):
        r = design_engine.disenar_muro(
            as_req_vertical_cm2_m=10.0,
            as_req_horizontal_cm2_m=10.0,
            espesor_cm=35,
        )
        self.assertTrue(r.dos_capas)


if __name__ == "__main__":
    unittest.main()
