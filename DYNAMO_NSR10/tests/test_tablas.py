import unittest

from motor_etabs import tablas


class TestFilasDesdeTabla(unittest.TestCase):
    def test_reconstruye_filas_correctamente(self):
        field_keys = ["Story", "Beam", "Location", "TopArea", "BotArea"]
        table_data = [
            "Story1", "B1", "0", "2.5", "4.0",
            "Story1", "B1", "3", "1.0", "3.0",
            "Story1", "B1", "6", "2.8", "4.2",
        ]
        filas = tablas.filas_desde_tabla(field_keys, table_data)
        self.assertEqual(len(filas), 3)
        self.assertEqual(filas[0]["Story"], "Story1")
        self.assertEqual(filas[1]["Location"], "3")
        self.assertEqual(filas[2]["BotArea"], "4.2")

    def test_field_keys_vacio_devuelve_lista_vacia(self):
        self.assertEqual(tablas.filas_desde_tabla([], ["a", "b"]), [])

    def test_table_data_no_multiplo_lanza_error(self):
        with self.assertRaises(ValueError):
            tablas.filas_desde_tabla(["a", "b"], ["1", "2", "3"])


if __name__ == "__main__":
    unittest.main()
