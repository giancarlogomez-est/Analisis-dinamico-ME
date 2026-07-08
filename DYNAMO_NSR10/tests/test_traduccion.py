import math
import unittest

from motor_correlacion.modelo import ElementoDestino, ElementoOrigen, ResultadoEmparejamiento
from motor_escritura import traduccion
from motor_nsr10 import bar_selection, design_engine


class TestFormatearBarras(unittest.TestCase):
    def test_una_capa(self):
        opcion = bar_selection.OpcionBarras("#6", 4, 1, 11.36, 10.0)
        self.assertEqual(traduccion.formatear_barras(opcion), "4#6")

    def test_dos_capas(self):
        opcion = bar_selection.OpcionBarras("#8", 8, 2, 40.8, 35.0)
        self.assertEqual(traduccion.formatear_barras(opcion), "8#8 (2 capas)")


class TestEstadoDiseno(unittest.TestCase):
    def test_ok_sin_advertencias(self):
        self.assertEqual(traduccion.estado_diseno([]), "OK")

    def test_revisar_con_advertencias(self):
        self.assertEqual(traduccion.estado_diseno(["algo raro"]), "Revisar")


class TestRatioCumplimiento(unittest.TestCase):
    def test_caso_normal(self):
        self.assertAlmostEqual(traduccion.ratio_cumplimiento(12.0, 10.0), 1.2)

    def test_requerido_cero_y_provisto_cero(self):
        self.assertEqual(traduccion.ratio_cumplimiento(0.0, 0.0), 1.0)

    def test_requerido_cero_y_provisto_positivo(self):
        self.assertEqual(traduccion.ratio_cumplimiento(5.0, 0.0), float("inf"))


class TestParametrosViga(unittest.TestCase):
    def test_viga_con_top_bajo_el_minimo(self):
        resultado = design_engine.disenar_viga(
            as_req_top_cm2=3.0, as_req_bottom_cm2=10.0, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        valores = traduccion.parametros_viga(resultado)
        self.assertEqual(valores["NSR10_As_Req_Top_cm2"], 3.0)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "Revisar")
        self.assertIn("#", valores["NSR10_Barras_Top"])
        self.assertGreater(valores["NSR10_Ratio_Top"], 1.0)
        self.assertGreaterEqual(valores["NSR10_Ratio_Bottom"], 1.0)

    def test_viga_en_rango_normal_queda_ok(self):
        resultado = design_engine.disenar_viga(
            as_req_top_cm2=10.0, as_req_bottom_cm2=10.0, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        valores = traduccion.parametros_viga(resultado)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "OK")
        self.assertEqual(valores["NSR10_Observaciones"], "")


class TestParametrosColumna(unittest.TestCase):
    def test_columna_bajo_el_minimo_queda_revisar(self):
        resultado = design_engine.disenar_columna(
            as_req_total_cm2=10.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420
        )
        valores = traduccion.parametros_columna(resultado)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "Revisar")
        # La nota de distribucion perimetral debe verse en Observaciones...
        self.assertIn("distribucion perimetral", valores["NSR10_Observaciones"])

    def test_columna_en_rango_normal_queda_ok_pese_a_la_nota_permanente(self):
        resultado = design_engine.disenar_columna(
            as_req_total_cm2=30.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420
        )
        valores = traduccion.parametros_columna(resultado)
        # Clave: la nota permanente de distribucion perimetral NO debe forzar "Revisar".
        self.assertEqual(valores["NSR10_Estado_Diseno"], "OK")
        self.assertIn("distribucion perimetral", valores["NSR10_Observaciones"])


class TestParametrosMuro(unittest.TestCase):
    def test_muro_en_rango_normal_queda_ok_pese_a_nota_elemento_borde(self):
        resultado = design_engine.disenar_muro(
            as_req_vertical_cm2_m=10.0, as_req_horizontal_cm2_m=10.0, espesor_cm=20
        )
        valores = traduccion.parametros_muro(resultado)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "OK")
        self.assertIn("Revision manual", valores["NSR10_Observaciones"])
        self.assertEqual(valores["NSR10_Dos_Capas"], "No")

    def test_muro_bajo_el_minimo_queda_revisar(self):
        resultado = design_engine.disenar_muro(
            as_req_vertical_cm2_m=1.0, as_req_horizontal_cm2_m=1.0, espesor_cm=20
        )
        valores = traduccion.parametros_muro(resultado)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "Revisar")


class TestParametrosLosa(unittest.TestCase):
    def test_losa_bajo_el_minimo_queda_revisar(self):
        resultado = design_engine.disenar_losa(as_req_cm2_m=2.0, h_cm=15)
        valores = traduccion.parametros_losa(resultado)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "Revisar")

    def test_losa_en_rango_normal_queda_ok(self):
        resultado = design_engine.disenar_losa(as_req_cm2_m=5.0, h_cm=15)
        valores = traduccion.parametros_losa(resultado)
        self.assertEqual(valores["NSR10_Estado_Diseno"], "OK")


class TestConstruirPaqueteEscritura(unittest.TestCase):
    def setUp(self):
        self.resultado_viga = design_engine.disenar_viga(
            as_req_top_cm2=10.0, as_req_bottom_cm2=10.0, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420
        )
        self.resultados_diseno_por_id = {"V1_etabs": self.resultado_viga}

        self.origen_resuelto = ElementoOrigen(id="V1_etabs", tipo="viga", nivel="N1", punto=(0, 0, 0))
        self.destino = ElementoDestino(id="999", tipo="viga", nivel="N1", punto=(0, 0, 0))
        self.resultado_emparejamiento_resuelto = ResultadoEmparejamiento(
            origen=self.origen_resuelto, destino=self.destino, distancia_m=0.01, criterio="geometria"
        )

    def test_elemento_resuelto_entra_al_paquete(self):
        paquete, omitidos = traduccion.construir_paquete_escritura(
            [self.resultado_emparejamiento_resuelto], self.resultados_diseno_por_id
        )
        self.assertEqual(len(paquete), 1)
        self.assertEqual(paquete[0].element_id, "999")
        self.assertEqual(paquete[0].valores["NSR10_Estado_Diseno"], "OK")
        self.assertEqual(omitidos, [])

    def test_elemento_sin_match_queda_omitido(self):
        origen_sin_match = ElementoOrigen(id="V2_etabs", tipo="viga", nivel="N1", punto=(0, 0, 0))
        resultado_sin_match = ResultadoEmparejamiento(
            origen=origen_sin_match, destino=None, distancia_m=None, criterio="sin_candidatos"
        )
        paquete, omitidos = traduccion.construir_paquete_escritura(
            [resultado_sin_match], self.resultados_diseno_por_id
        )
        self.assertEqual(paquete, [])
        self.assertEqual(len(omitidos), 1)
        self.assertIn("V2_etabs", omitidos[0])
        self.assertIn("sin elemento Revit", omitidos[0])

    def test_elemento_sin_resultado_de_diseno_queda_omitido(self):
        origen_sin_diseno = ElementoOrigen(id="NO_DISENADO", tipo="viga", nivel="N1", punto=(0, 0, 0))
        destino = ElementoDestino(id="888", tipo="viga", nivel="N1", punto=(0, 0, 0))
        resultado = ResultadoEmparejamiento(origen=origen_sin_diseno, destino=destino, distancia_m=0.0, criterio="geometria")
        paquete, omitidos = traduccion.construir_paquete_escritura([resultado], self.resultados_diseno_por_id)
        self.assertEqual(paquete, [])
        self.assertIn("no se encontro resultado de diseno", omitidos[0])

    def test_tipo_sin_traductor_queda_omitido(self):
        origen_tipo_raro = ElementoOrigen(id="RARO", tipo="cimentacion", nivel="N1", punto=(0, 0, 0))
        destino = ElementoDestino(id="777", tipo="cimentacion", nivel="N1", punto=(0, 0, 0))
        resultado = ResultadoEmparejamiento(origen=origen_tipo_raro, destino=destino, distancia_m=0.0, criterio="geometria")
        resultados_diseno = {"RARO": object()}
        paquete, omitidos = traduccion.construir_paquete_escritura([resultado], resultados_diseno)
        self.assertEqual(paquete, [])
        self.assertIn("sin traductor", omitidos[0])

    def test_mezcla_de_resueltos_y_omitidos(self):
        origen_sin_match = ElementoOrigen(id="SINMATCH", tipo="viga", nivel="N1", punto=(0, 0, 0))
        resultado_sin_match = ResultadoEmparejamiento(
            origen=origen_sin_match, destino=None, distancia_m=None, criterio="sin_candidatos"
        )
        paquete, omitidos = traduccion.construir_paquete_escritura(
            [self.resultado_emparejamiento_resuelto, resultado_sin_match], self.resultados_diseno_por_id
        )
        self.assertEqual(len(paquete), 1)
        self.assertEqual(len(omitidos), 1)


if __name__ == "__main__":
    unittest.main()
