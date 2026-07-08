"""Prueba de integracion: confirma que la salida del Modulo 0
(motor_creacion, elemento creado en Revit) alimenta directamente
motor_rebar.pipeline.construir_todas_las_solicitudes -- es decir, que el
ElementId que acaba de crear el Modulo 0 sirve tal cual como host para el
refuerzo del Modulo 5, sin pasar por el Modulo 2 (ver seccion 3ter del plan).
"""

import unittest

from motor_creacion.modelo import ResultadoCreacion, ResumenCreacion
from motor_etabs.modelo_datos import DatoColumna
from motor_nsr10 import design_engine
from motor_rebar.pipeline import construir_todas_las_solicitudes


class TestIntegracionCreacionRebar(unittest.TestCase):
    def test_elemento_creado_por_modulo_0_recibe_refuerzo(self):
        resumen_creacion = ResumenCreacion(
            resultados=[
                ResultadoCreacion(
                    id="COL1", tipo="columna", nivel="N1", creado=True,
                    revit_element_id="revit_COL1", punto=(0, 0, 0), etiqueta="C1",
                )
            ]
        )
        hosts_por_id = {r.id: r.revit_element_id for r in resumen_creacion.creados}

        columna = DatoColumna(
            story="N1", label="C1", unique_name="COL1", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
            altura_libre_cm=270, as_total_cm2=12.0, punto_inicial=(0, 0, 0), punto_final=(0, 0, 3),
        )
        resultado_diseno = design_engine.disenar_columna(
            as_req_total_cm2=12.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420,
        )

        solicitudes, avisos = construir_todas_las_solicitudes(
            [], [columna], [], [], {"COL1": resultado_diseno}, hosts_por_id,
        )

        self.assertFalse(avisos)
        self.assertTrue(all(s.host_element_id == "revit_COL1" for s in solicitudes))
        self.assertEqual({s.rol for s in solicitudes}, {"longitudinal", "estribo"})

    def test_elemento_no_creado_por_modulo_0_no_recibe_refuerzo(self):
        resumen_creacion = ResumenCreacion(
            resultados=[ResultadoCreacion(id="COL2", tipo="columna", nivel="N1", creado=False, aviso="sin nivel")]
        )
        hosts_por_id = {r.id: r.revit_element_id for r in resumen_creacion.creados}  # vacio: COL2 no esta en .creados

        columna = DatoColumna(
            story="N1", label="C2", unique_name="COL2", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
            altura_libre_cm=270, as_total_cm2=12.0, punto_inicial=(5, 0, 0), punto_final=(5, 0, 3),
        )
        resultado_diseno = design_engine.disenar_columna(
            as_req_total_cm2=12.0, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420,
        )

        solicitudes, avisos = construir_todas_las_solicitudes(
            [], [columna], [], [], {"COL2": resultado_diseno}, hosts_por_id,
        )

        self.assertEqual(solicitudes, [])
        self.assertTrue(any("COL2" in a for a in avisos))


if __name__ == "__main__":
    unittest.main()
