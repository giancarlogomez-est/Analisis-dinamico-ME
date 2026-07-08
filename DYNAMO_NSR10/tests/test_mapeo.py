import unittest

from motor_etabs import mapeo


class TestValidarColumnas(unittest.TestCase):
    def test_no_lanza_si_todas_las_columnas_estan(self):
        fila = {"Story": "Story1", "Beam": "B1", "UniqueName": "1", "Location": "0", "TopArea": "2", "BotArea": "3"}
        mapeo.validar_columnas(fila, mapeo.MAPEO_VIGA, "Concrete Beam Design")  # no debe lanzar

    def test_lanza_keyerror_con_columnas_faltantes(self):
        fila = {"Story": "Story1", "Beam": "B1"}  # faltan UniqueName, Location, TopArea, BotArea
        with self.assertRaises(KeyError) as ctx:
            mapeo.validar_columnas(fila, mapeo.MAPEO_VIGA, "Concrete Beam Design")
        mensaje = str(ctx.exception)
        self.assertIn("UniqueName", mensaje)
        self.assertIn("Concrete Beam Design", mensaje)

    def test_mensaje_incluye_columnas_disponibles(self):
        fila = {"Story": "Story1"}
        with self.assertRaises(KeyError) as ctx:
            mapeo.validar_columnas(fila, mapeo.MAPEO_COLUMNA, "Concrete Column Design")
        self.assertIn("Story", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
