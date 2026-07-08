import unittest

from motor_creacion import tipos_revit


class TestNombreTipoRectangular(unittest.TestCase):
    def test_redondea_a_entero(self):
        self.assertEqual(tipos_revit.nombre_tipo_rectangular(29.999999, 50.00001), "30x50cm")

    def test_orden_ancho_por_altura(self):
        self.assertEqual(tipos_revit.nombre_tipo_rectangular(40, 60), "40x60cm")


class TestNombreTipoMuro(unittest.TestCase):
    def test_formato(self):
        self.assertEqual(tipos_revit.nombre_tipo_muro(20), "Muro 20cm")


class TestNombreTipoLosa(unittest.TestCase):
    def test_formato(self):
        self.assertEqual(tipos_revit.nombre_tipo_losa(15), "Losa 15cm")


if __name__ == "__main__":
    unittest.main()
