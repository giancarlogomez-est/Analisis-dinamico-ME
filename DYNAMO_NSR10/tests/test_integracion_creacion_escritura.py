"""Prueba de integracion: confirma que la salida del Modulo 0 (motor_creacion)
puede alimentar directamente motor_escritura.traduccion.construir_paquete_escritura
sin pasar por el Modulo 2 (motor_correlacion) -- ver seccion 3bis del plan.
"""

import unittest

from motor_creacion.modelo import ResultadoCreacion, ResumenCreacion
from motor_creacion.pipeline import resultados_emparejamiento
from motor_escritura.traduccion import construir_paquete_escritura
from motor_nsr10 import design_engine


class TestIntegracionCreacionEscritura(unittest.TestCase):
    def test_elemento_creado_llega_al_paquete_de_escritura(self):
        resumen = ResumenCreacion(
            resultados=[
                ResultadoCreacion(
                    id="COL1", tipo="columna", nivel="N1", creado=True,
                    revit_element_id="revit_COL1", punto=(0, 0, 0), etiqueta="C1",
                )
            ]
        )
        resultado_diseno = design_engine.disenar_columna(
            as_req_total_cm2=12.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420,
        )

        emparejamiento = resultados_emparejamiento(resumen)
        paquete, omitidos = construir_paquete_escritura(emparejamiento, {"COL1": resultado_diseno})

        self.assertEqual(len(paquete), 1)
        self.assertEqual(paquete[0].element_id, "revit_COL1")
        self.assertFalse(omitidos)

    def test_elemento_no_creado_queda_omitido_no_se_escribe_a_medias(self):
        resumen = ResumenCreacion(
            resultados=[ResultadoCreacion(id="COL2", tipo="columna", nivel="N1", creado=False, aviso="sin nivel")]
        )
        resultado_diseno = design_engine.disenar_columna(
            as_req_total_cm2=12.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420,
        )

        emparejamiento = resultados_emparejamiento(resumen)
        paquete, omitidos = construir_paquete_escritura(emparejamiento, {"COL2": resultado_diseno})

        self.assertFalse(paquete)
        self.assertEqual(len(omitidos), 1)
        self.assertIn("COL2", omitidos[0])


if __name__ == "__main__":
    unittest.main()
