import unittest

from motor_correlacion.modelo import ElementoDestino, ElementoOrigen, ResultadoEmparejamiento
from motor_nsr10 import bar_selection, design_engine
from motor_qa.verificacion import generar_informe, verificar_deficit


def _resuelto(id_, tipo, nivel="N1", punto=(0, 0, 0)):
    origen = ElementoOrigen(id=id_, tipo=tipo, nivel=nivel, punto=punto)
    destino = ElementoDestino(id=f"revit_{id_}", tipo=tipo, nivel=nivel, punto=punto)
    return ResultadoEmparejamiento(origen=origen, destino=destino, distancia_m=0.0, criterio="geometria")


def _no_resuelto(id_, tipo, criterio, nivel="N1", punto=(0, 0, 0)):
    origen = ElementoOrigen(id=id_, tipo=tipo, nivel=nivel, punto=punto)
    return ResultadoEmparejamiento(origen=origen, destino=None, distancia_m=None, criterio=criterio)


class TestGenerarInforme(unittest.TestCase):
    def setUp(self):
        self.resultado_ok = design_engine.disenar_viga(
            as_req_top_cm2=10, as_req_bottom_cm2=10, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        self.resultado_revisar = design_engine.disenar_viga(
            as_req_top_cm2=3, as_req_bottom_cm2=10, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        self.resultados_diseno = {"V_OK": self.resultado_ok, "V_REVISAR": self.resultado_revisar}
        self.resultados_emparejamiento = [
            _resuelto("V_OK", "viga"),
            _resuelto("V_REVISAR", "viga"),
            _no_resuelto("C_SINMATCH", "columna", "sin_candidatos"),
            _no_resuelto("M_AMBIGUO", "muro", "ambiguo"),
        ]

    def test_resumen_por_tipo(self):
        informe = generar_informe(self.resultados_emparejamiento, self.resultados_diseno)
        self.assertEqual(informe.resumen_por_tipo["viga"].total, 2)
        self.assertEqual(informe.resumen_por_tipo["viga"].ok, 1)
        self.assertEqual(informe.resumen_por_tipo["viga"].revisar, 1)
        self.assertEqual(informe.resumen_por_tipo["columna"].sin_emparejar, 1)
        self.assertEqual(informe.resumen_por_tipo["muro"].ambiguos, 1)

    def test_listas_de_detalle(self):
        informe = generar_informe(self.resultados_emparejamiento, self.resultados_diseno)
        self.assertEqual(len(informe.elementos_sin_emparejar), 1)
        self.assertIn("C_SINMATCH", informe.elementos_sin_emparejar[0])
        self.assertEqual(len(informe.elementos_ambiguos), 1)
        self.assertIn("M_AMBIGUO", informe.elementos_ambiguos[0])
        self.assertEqual(len(informe.elementos_a_revisar), 1)
        self.assertIn("V_REVISAR", informe.elementos_a_revisar[0])

    def test_total_elementos_y_sin_alertas_criticas(self):
        informe = generar_informe(self.resultados_emparejamiento, self.resultados_diseno)
        self.assertEqual(informe.total_elementos, 4)
        self.assertFalse(informe.elementos_con_deficit)
        self.assertFalse(informe.hay_alertas_criticas)

    def test_diseno_etabs_desactualizado_es_alerta_critica(self):
        informe = generar_informe([], {}, diseno_etabs_actualizado=False)
        self.assertTrue(informe.hay_alertas_criticas)


class TestVerificarDeficit(unittest.TestCase):
    def test_sin_bug_no_hay_deficit(self):
        resultado = design_engine.disenar_viga(
            as_req_top_cm2=10, as_req_bottom_cm2=10, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        deficits = verificar_deficit({"V1": resultado}, {"V1": "viga"})
        self.assertEqual(deficits, [])

    def test_detecta_deficit_simulado(self):
        resultado = design_engine.disenar_viga(
            as_req_top_cm2=10, as_req_bottom_cm2=10, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        # Simula un bug del motor NSR-10: barras_top con un area muy por
        # debajo de lo requerido, para confirmar que el chequeo cruzado lo detecta.
        resultado.barras_top = bar_selection.OpcionBarras("#4", 1, 1, 1.29, 10.0)

        deficits = verificar_deficit({"V_BUG": resultado}, {"V_BUG": "viga"})
        self.assertEqual(len(deficits), 1)
        self.assertEqual(deficits[0].campo, "Top")
        self.assertLess(deficits[0].ratio, 1.0)

    def test_esto_se_refleja_como_alerta_critica_en_el_informe(self):
        resultado = design_engine.disenar_viga(
            as_req_top_cm2=10, as_req_bottom_cm2=10, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        resultado.barras_top = bar_selection.OpcionBarras("#4", 1, 1, 1.29, 10.0)
        informe = generar_informe([_resuelto("V_BUG", "viga")], {"V_BUG": resultado})
        self.assertTrue(informe.hay_alertas_criticas)
        self.assertEqual(len(informe.elementos_con_deficit), 1)


if __name__ == "__main__":
    unittest.main()
