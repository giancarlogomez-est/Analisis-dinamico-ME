import unittest

from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga
from motor_nsr10 import design_engine
from motor_rebar import construccion


class TestConstruirSolicitudesViga(unittest.TestCase):
    def setUp(self):
        self.dato = DatoViga(
            story="N1", label="B1", unique_name="VIG1", b_cm=30, h_cm=50, fc_mpa=21, fy_mpa=420,
            punto_inicial=(0, 0, 3), punto_final=(6, 0, 3),
        )
        self.resultado = design_engine.disenar_viga(
            as_req_top_cm2=10.0, as_req_bottom_cm2=8.0, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420,
        )

    def test_devuelve_tres_solicitudes(self):
        solicitudes, aviso = construccion.construir_solicitudes_viga("revit_1", self.dato, self.resultado)
        self.assertIsNone(aviso)
        roles = {s.rol for s in solicitudes}
        self.assertEqual(roles, {"longitudinal_top", "longitudinal_bottom", "estribo"})

    def test_estribos_son_poligonos_cerrados(self):
        solicitudes, _ = construccion.construir_solicitudes_viga("revit_1", self.dato, self.resultado)
        estribo = next(s for s in solicitudes if s.rol == "estribo")
        self.assertTrue(estribo.cerrada)
        self.assertTrue(all(len(c) == 4 for c in estribo.curvas))

    def test_sin_geometria_devuelve_aviso(self):
        dato_sin_geometria = DatoViga(story="N1", label="B2", unique_name="VIG2", b_cm=30, h_cm=50, fc_mpa=21, fy_mpa=420)
        solicitudes, aviso = construccion.construir_solicitudes_viga("revit_2", dato_sin_geometria, self.resultado)
        self.assertEqual(solicitudes, [])
        self.assertIn("falta geometria", aviso)


class TestConstruirSolicitudesColumna(unittest.TestCase):
    def setUp(self):
        self.dato = DatoColumna(
            story="N1", label="C1", unique_name="COL1", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
            altura_libre_cm=270, as_total_cm2=12.0, punto_inicial=(0, 0, 0), punto_final=(0, 0, 3),
        )
        self.resultado = design_engine.disenar_columna(
            as_req_total_cm2=12.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420,
        )

    def test_devuelve_longitudinal_y_estribo(self):
        solicitudes, aviso = construccion.construir_solicitudes_columna("revit_c1", self.dato, self.resultado)
        self.assertIsNone(aviso)
        roles = {s.rol for s in solicitudes}
        self.assertEqual(roles, {"longitudinal", "estribo"})

    def test_numero_de_barras_longitudinales_coincide_con_diseno(self):
        solicitudes, _ = construccion.construir_solicitudes_columna("revit_c1", self.dato, self.resultado)
        longitudinal = next(s for s in solicitudes if s.rol == "longitudinal")
        self.assertEqual(len(longitudinal.curvas), self.resultado.barras.numero_barras)


class TestConstruirSolicitudesMuro(unittest.TestCase):
    def setUp(self):
        self.dato = DatoMuro(
            story="N1", pier="P1", unique_name="MUR1", espesor_cm=20, longitud_cm=300, fc_mpa=21, fy_mpa=420,
            as_vertical_cm2_m=5.0, as_horizontal_cm2_m=5.0,
            contorno=[(0, 0, 0), (3, 0, 0), (3, 0, 2.5), (0, 0, 2.5)],
        )
        self.resultado = design_engine.disenar_muro(
            as_req_vertical_cm2_m=5.0, as_req_horizontal_cm2_m=5.0, espesor_cm=20,
        )

    def test_devuelve_vertical_y_horizontal(self):
        solicitudes, aviso = construccion.construir_solicitudes_muro("revit_m1", self.dato, self.resultado)
        self.assertIsNone(aviso)
        roles = {s.rol for s in solicitudes}
        self.assertEqual(roles, {"vertical", "horizontal"})

    def test_sin_contorno_devuelve_aviso(self):
        dato_sin_contorno = DatoMuro(
            story="N1", pier="P2", unique_name="MUR2", espesor_cm=20, longitud_cm=300, fc_mpa=21, fy_mpa=420,
            as_vertical_cm2_m=5.0, as_horizontal_cm2_m=5.0,
        )
        solicitudes, aviso = construccion.construir_solicitudes_muro("revit_m2", dato_sin_contorno, self.resultado)
        self.assertEqual(solicitudes, [])
        self.assertIn("falta geometria", aviso)


class TestConstruirSolicitudesLosa(unittest.TestCase):
    def setUp(self):
        self.dato = DatoLosa(
            story="N1", unique_name="LOS1", h_cm=15, fc_mpa=21, fy_mpa=420,
            as_top_x_cm2_m=3, as_top_y_cm2_m=3, as_bottom_x_cm2_m=3, as_bottom_y_cm2_m=3,
            contorno=[(0, 0, 3), (4, 0, 3), (4, 6, 3), (0, 6, 3)],
        )
        self.resultado = design_engine.disenar_losa(as_req_cm2_m=3.0, h_cm=15)

    def test_devuelve_cuatro_solicitudes_top_bottom_x_y(self):
        solicitudes, aviso = construccion.construir_solicitudes_losa("revit_l1", self.dato, self.resultado)
        self.assertIsNone(aviso)
        roles = {s.rol for s in solicitudes}
        self.assertEqual(roles, {"malla_top_x", "malla_top_y", "malla_bottom_x", "malla_bottom_y"})

    def test_top_y_bottom_a_distinta_cota(self):
        solicitudes, _ = construccion.construir_solicitudes_losa("revit_l1", self.dato, self.resultado)
        top = next(s for s in solicitudes if s.rol == "malla_top_x")
        bottom = next(s for s in solicitudes if s.rol == "malla_bottom_x")
        self.assertGreater(top.curvas[0][0][2], bottom.curvas[0][0][2])


if __name__ == "__main__":
    unittest.main()
