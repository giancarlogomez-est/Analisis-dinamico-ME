import unittest

from motor_rebar.tipos_barra_revit import nombre_tipo_barra


class TestNombreTipoBarra(unittest.TestCase):
    def test_formato(self):
        self.assertEqual(nombre_tipo_barra("#6"), "PDR60 #6")

    def test_otra_designacion(self):
        self.assertEqual(nombre_tipo_barra("#3"), "PDR60 #3")


if __name__ == "__main__":
    unittest.main()
