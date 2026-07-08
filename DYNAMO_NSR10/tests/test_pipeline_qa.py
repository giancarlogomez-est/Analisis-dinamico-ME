import os
import tempfile
import unittest

from motor_correlacion.modelo import ElementoDestino, ElementoOrigen, ResultadoEmparejamiento
from motor_nsr10 import design_engine
from motor_qa.pipeline import ejecutar_qa


class TestEjecutarQA(unittest.TestCase):
    def setUp(self):
        resultado = design_engine.disenar_losa(as_req_cm2_m=2.0, h_cm=15)  # queda "Revisar" (bajo el minimo)
        origen = ElementoOrigen(id="L1", tipo="losa", nivel="N1", punto=(0, 0, 0))
        destino = ElementoDestino(id="revit_L1", tipo="losa", nivel="N1", punto=(0, 0, 0))
        self.resultados_emparejamiento = [
            ResultadoEmparejamiento(origen=origen, destino=destino, distancia_m=0.0, criterio="geometria")
        ]
        self.resultados_diseno = {"L1": resultado}

    def test_devuelve_informe_sin_escribir_archivos(self):
        informe = ejecutar_qa(self.resultados_emparejamiento, self.resultados_diseno)
        self.assertEqual(informe.resumen_por_tipo["losa"].revisar, 1)
        self.assertFalse(informe.elementos_con_deficit)

    def test_escribe_archivos_cuando_se_dan_rutas(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta_txt = os.path.join(tmp, "informe.txt")
            ruta_csv_resumen = os.path.join(tmp, "resumen.csv")
            ruta_csv_alertas = os.path.join(tmp, "alertas.csv")

            informe = ejecutar_qa(
                self.resultados_emparejamiento,
                self.resultados_diseno,
                ruta_txt=ruta_txt,
                ruta_csv_resumen=ruta_csv_resumen,
                ruta_csv_alertas=ruta_csv_alertas,
            )

            self.assertTrue(os.path.exists(ruta_txt))
            self.assertTrue(os.path.exists(ruta_csv_resumen))
            self.assertTrue(os.path.exists(ruta_csv_alertas))
            self.assertEqual(informe.resumen_por_tipo["losa"].total, 1)


if __name__ == "__main__":
    unittest.main()
