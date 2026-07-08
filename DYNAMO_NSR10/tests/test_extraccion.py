import unittest

from motor_etabs import extraccion


class TestExtraerVigas(unittest.TestCase):
    def setUp(self):
        self.filas = [
            {"Story": "Story1", "Beam": "B1", "UniqueName": "101", "Location": "0", "TopArea": "2.5", "BotArea": "4.0"},
            {"Story": "Story1", "Beam": "B1", "UniqueName": "101", "Location": "6", "TopArea": "1.0", "BotArea": "3.0"},
            {"Story": "Story1", "Beam": "B1", "UniqueName": "101", "Location": "3", "TopArea": "2.8", "BotArea": "4.2"},
            {"Story": "Story1", "Beam": "B2", "UniqueName": "102", "Location": "0", "TopArea": "1.5", "BotArea": "2.0"},
        ]
        self.geometria = {
            "101": {"b_cm": 30.0, "h_cm": 50.0, "fc_mpa": 21.0, "fy_mpa": 420.0},
            "102": {"b_cm": 25.0, "h_cm": 40.0, "fc_mpa": 21.0, "fy_mpa": 420.0},
        }

    def test_agrupa_por_elemento(self):
        vigas = extraccion.extraer_vigas(self.filas, self.geometria)
        self.assertEqual(len(vigas), 2)

    def test_estaciones_quedan_ordenadas_por_ubicacion(self):
        vigas = extraccion.extraer_vigas(self.filas, self.geometria)
        viga_101 = next(v for v in vigas if v.unique_name == "101")
        ubicaciones = [e.ubicacion_m for e in viga_101.estaciones]
        self.assertEqual(ubicaciones, [0.0, 3.0, 6.0])

    def test_envolvente_toma_el_maximo(self):
        vigas = extraccion.extraer_vigas(self.filas, self.geometria)
        viga_101 = next(v for v in vigas if v.unique_name == "101")
        self.assertAlmostEqual(viga_101.envolvente_top_cm2(), 2.8)
        self.assertAlmostEqual(viga_101.envolvente_bottom_cm2(), 4.2)

    def test_geometria_se_asigna_por_unique_name(self):
        vigas = extraccion.extraer_vigas(self.filas, self.geometria)
        viga_102 = next(v for v in vigas if v.unique_name == "102")
        self.assertEqual(viga_102.b_cm, 25.0)
        self.assertEqual(viga_102.story, "Story1")
        self.assertEqual(viga_102.label, "B2")

    def test_factor_conversion_de_unidades(self):
        # Simula que ETABS reporto en mm2 en vez de cm2 (factor 0.01)
        vigas = extraccion.extraer_vigas(self.filas, self.geometria, factor_area_a_cm2=0.01)
        viga_101 = next(v for v in vigas if v.unique_name == "101")
        self.assertAlmostEqual(viga_101.envolvente_top_cm2(), 0.028)

    def test_columna_faltante_lanza_keyerror_informativo(self):
        filas_incompletas = [{"Story": "Story1", "Beam": "B1", "UniqueName": "101", "Location": "0", "TopArea": "2.5"}]
        with self.assertRaises(KeyError) as ctx:
            extraccion.extraer_vigas(filas_incompletas, self.geometria)
        self.assertIn("BotArea", str(ctx.exception))

    def test_elemento_sin_geometria_usa_ceros(self):
        filas = [{"Story": "Story1", "Beam": "B3", "UniqueName": "999", "Location": "0", "TopArea": "1", "BotArea": "1"}]
        vigas = extraccion.extraer_vigas(filas, {})
        self.assertEqual(vigas[0].b_cm, 0.0)


class TestExtraerColumnas(unittest.TestCase):
    def test_extraccion_basica(self):
        filas = [
            {"Story": "Story1", "Column": "C1", "UniqueName": "201", "TotalArea": "18.5"},
            {"Story": "Story2", "Column": "C1", "UniqueName": "202", "TotalArea": "12.0"},
        ]
        geometria = {
            "201": {"b_cm": 40, "h_cm": 40, "fc_mpa": 21, "fy_mpa": 420, "altura_libre_cm": 270},
            "202": {"b_cm": 40, "h_cm": 40, "fc_mpa": 21, "fy_mpa": 420, "altura_libre_cm": 270},
        }
        columnas = extraccion.extraer_columnas(filas, geometria)
        self.assertEqual(len(columnas), 2)
        self.assertAlmostEqual(columnas[0].as_total_cm2, 18.5)
        self.assertEqual(columnas[0].altura_libre_cm, 270)


class TestExtraerMuros(unittest.TestCase):
    def test_extraccion_basica(self):
        filas = [
            {"Story": "Story1", "Pier": "P1", "UniqueName": "301", "AsVertical": "5.5", "AsHorizontal": "6.0"},
        ]
        geometria = {"301": {"espesor_cm": 20, "longitud_cm": 300, "fc_mpa": 21, "fy_mpa": 420}}
        muros = extraccion.extraer_muros(filas, geometria)
        self.assertEqual(len(muros), 1)
        self.assertAlmostEqual(muros[0].as_vertical_cm2_m, 5.5)
        self.assertEqual(muros[0].espesor_cm, 20)


class TestExtraerLosas(unittest.TestCase):
    def test_extraccion_basica(self):
        filas = [
            {
                "Story": "Story1", "UniqueName": "401",
                "AsTopDir1": "1.5", "AsTopDir2": "1.4",
                "AsBotDir1": "2.0", "AsBotDir2": "1.9",
            },
        ]
        geometria = {"401": {"h_cm": 15, "fc_mpa": 21, "fy_mpa": 420}}
        losas = extraccion.extraer_losas(filas, geometria)
        self.assertEqual(len(losas), 1)
        self.assertAlmostEqual(losas[0].as_top_x_cm2_m, 1.5)
        self.assertAlmostEqual(losas[0].as_bottom_y_cm2_m, 1.9)


if __name__ == "__main__":
    unittest.main()
