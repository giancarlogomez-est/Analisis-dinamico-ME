import unittest

from motor_nsr10 import bar_selection
from motor_nsr10.constants import CATALOGO_BARRAS


class TestBarrasPorCapa(unittest.TestCase):
    def test_ancho_amplio_permite_varias_barras(self):
        # Viga de 40 cm de ancho, recub 4 cm, estribo #3 (0.95 cm), barra #6 (1.91 cm)
        n = bar_selection.barras_por_capa(
            ancho_disponible_cm=40, diametro_barra_cm=1.91, recubrimiento_cm=4, diametro_estribo_cm=0.95
        )
        self.assertGreaterEqual(n, 4)

    def test_ancho_angosto_limita_barras(self):
        n = bar_selection.barras_por_capa(
            ancho_disponible_cm=15, diametro_barra_cm=2.54, recubrimiento_cm=4, diametro_estribo_cm=0.95
        )
        self.assertLessEqual(n, 2)

    def test_ancho_insuficiente_devuelve_cero(self):
        n = bar_selection.barras_por_capa(
            ancho_disponible_cm=5, diametro_barra_cm=2.54, recubrimiento_cm=4, diametro_estribo_cm=0.95
        )
        self.assertEqual(n, 0)


class TestSeleccionarBarras(unittest.TestCase):
    def test_cubre_area_requerida(self):
        opciones = bar_selection.seleccionar_barras(
            area_requerida_cm2=8.0, ancho_disponible_cm=30, recubrimiento_cm=4, diametro_estribo_cm=0.95
        )
        mejor = opciones[0]
        self.assertTrue(mejor.cumple)
        self.assertGreaterEqual(mejor.area_provista_cm2, 8.0)
        self.assertEqual(mejor.capas, 1)

    def test_opciones_ordenadas_por_capas_y_exceso(self):
        opciones = bar_selection.seleccionar_barras(
            area_requerida_cm2=8.0, ancho_disponible_cm=30, recubrimiento_cm=4, diametro_estribo_cm=0.95
        )
        capas = [o.capas for o in opciones]
        self.assertEqual(capas, sorted(capas))

    def test_area_grande_en_seccion_angosta_requiere_dos_capas(self):
        opciones = bar_selection.seleccionar_barras(
            area_requerida_cm2=40.0, ancho_disponible_cm=25, recubrimiento_cm=4, diametro_estribo_cm=0.95
        )
        mejor = opciones[0]
        self.assertTrue(mejor.cumple)
        self.assertLessEqual(mejor.capas, 2)

    def test_sin_combinacion_factible_lanza_error(self):
        with self.assertRaises(ValueError):
            bar_selection.seleccionar_barras(
                area_requerida_cm2=500.0, ancho_disponible_cm=20, recubrimiento_cm=4, diametro_estribo_cm=0.95, max_capas=1
            )

    def test_area_requerida_no_positiva_lanza_error(self):
        with self.assertRaises(ValueError):
            bar_selection.seleccionar_barras(
                area_requerida_cm2=0, ancho_disponible_cm=30, recubrimiento_cm=4, diametro_estribo_cm=0.95
            )

    def test_catalogo_areas_conocidas(self):
        # Verificacion cruzada de valores estandar de catalogo (ASTM/NTC 2289)
        self.assertAlmostEqual(CATALOGO_BARRAS["#4"].area_cm2, 1.29)
        self.assertAlmostEqual(CATALOGO_BARRAS["#8"].area_cm2, 5.10)


if __name__ == "__main__":
    unittest.main()
