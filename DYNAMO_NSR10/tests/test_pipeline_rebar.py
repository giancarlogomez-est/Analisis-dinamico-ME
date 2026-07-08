import unittest

from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga
from motor_nsr10 import design_engine
from motor_rebar.modelo import ResultadoRebar, SolicitudRebar
from motor_rebar.pipeline import construir_todas_las_solicitudes, crear_refuerzo_en_revit


def _creador_falso(doc, solicitud: SolicitudRebar) -> ResultadoRebar:
    if solicitud.rol == "estribo" and solicitud.tipo_elemento == "columna":
        return ResultadoRebar(
            host_element_id=solicitud.host_element_id, id_origen=solicitud.id_origen,
            tipo_elemento=solicitud.tipo_elemento, rol=solicitud.rol, creado=False,
            aviso="tipo de barra no encontrado (simulado)",
        )
    return ResultadoRebar(
        host_element_id=solicitud.host_element_id, id_origen=solicitud.id_origen,
        tipo_elemento=solicitud.tipo_elemento, rol=solicitud.rol, creado=True,
        rebar_ids=[f"rebar_{solicitud.id_origen}_{solicitud.rol}_{i}" for i in range(len(solicitud.curvas))],
    )


class TestConstruirTodasLasSolicitudes(unittest.TestCase):
    def setUp(self):
        self.viga = DatoViga(
            story="N1", label="B1", unique_name="VIG1", b_cm=30, h_cm=50, fc_mpa=21, fy_mpa=420,
            punto_inicial=(0, 0, 3), punto_final=(6, 0, 3),
        )
        self.columna = DatoColumna(
            story="N1", label="C1", unique_name="COL1", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
            altura_libre_cm=270, as_total_cm2=12.0, punto_inicial=(0, 0, 0), punto_final=(0, 0, 3),
        )
        self.columna_sin_host = DatoColumna(
            story="N1", label="C2", unique_name="COL2", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
            altura_libre_cm=270, as_total_cm2=12.0, punto_inicial=(5, 0, 0), punto_final=(5, 0, 3),
        )
        self.muro = DatoMuro(
            story="N1", pier="P1", unique_name="MUR1", espesor_cm=20, longitud_cm=300, fc_mpa=21, fy_mpa=420,
            as_vertical_cm2_m=5.0, as_horizontal_cm2_m=5.0, contorno=[(0, 0, 0), (3, 0, 0), (3, 0, 2.5), (0, 0, 2.5)],
        )
        self.losa = DatoLosa(
            story="N1", unique_name="LOS1", h_cm=15, fc_mpa=21, fy_mpa=420,
            as_top_x_cm2_m=3, as_top_y_cm2_m=3, as_bottom_x_cm2_m=3, as_bottom_y_cm2_m=3,
            contorno=[(0, 0, 3), (4, 0, 3), (4, 6, 3), (0, 6, 3)],
        )

        self.resultados_diseno = {
            "VIG1": design_engine.disenar_viga(as_req_top_cm2=10, as_req_bottom_cm2=8, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420),
            "COL1": design_engine.disenar_columna(as_req_total_cm2=12, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420),
            "COL2": design_engine.disenar_columna(as_req_total_cm2=12, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420),
            "MUR1": design_engine.disenar_muro(as_req_vertical_cm2_m=5, as_req_horizontal_cm2_m=5, espesor_cm=20),
            "LOS1": design_engine.disenar_losa(as_req_cm2_m=3, h_cm=15),
        }
        # COL2 deliberadamente sin host (no fue creado ni emparejado en Revit)
        self.hosts_por_id = {"VIG1": "r_vig1", "COL1": "r_col1", "MUR1": "r_mur1", "LOS1": "r_los1"}

    def test_elementos_con_host_y_diseno_generan_solicitudes(self):
        solicitudes, avisos = construir_todas_las_solicitudes(
            [self.viga], [self.columna, self.columna_sin_host], [self.muro], [self.losa],
            self.resultados_diseno, self.hosts_por_id,
        )
        ids_origen = {s.id_origen for s in solicitudes}
        self.assertEqual(ids_origen, {"VIG1", "COL1", "MUR1", "LOS1"})

    def test_elemento_sin_host_queda_fuera_con_aviso(self):
        solicitudes, avisos = construir_todas_las_solicitudes(
            [self.viga], [self.columna, self.columna_sin_host], [self.muro], [self.losa],
            self.resultados_diseno, self.hosts_por_id,
        )
        self.assertFalse(any(s.id_origen == "COL2" for s in solicitudes))
        self.assertTrue(any("COL2" in a for a in avisos))

    def test_elemento_sin_resultado_diseno_queda_fuera_con_aviso(self):
        resultados_incompletos = dict(self.resultados_diseno)
        del resultados_incompletos["MUR1"]
        solicitudes, avisos = construir_todas_las_solicitudes(
            [self.viga], [self.columna], [self.muro], [self.losa], resultados_incompletos, self.hosts_por_id,
        )
        self.assertFalse(any(s.id_origen == "MUR1" for s in solicitudes))
        self.assertTrue(any("MUR1" in a and "diseno" in a for a in avisos))


class TestCrearRefuerzoEnRevit(unittest.TestCase):
    def test_agrega_resultados_con_creador_falso(self):
        solicitudes, _ = construir_todas_las_solicitudes(
            [], [DatoColumna(
                story="N1", label="C1", unique_name="COL1", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
                altura_libre_cm=270, as_total_cm2=12.0, punto_inicial=(0, 0, 0), punto_final=(0, 0, 3),
            )], [], [],
            {"COL1": design_engine.disenar_columna(as_req_total_cm2=12, b_cm=40, h_cm=40, altura_libre_cm=270, fc_mpa=21, fy_mpa=420)},
            {"COL1": "r_col1"},
        )
        resumen = crear_refuerzo_en_revit(doc=None, solicitudes=solicitudes, creador=_creador_falso)

        self.assertEqual(len(resumen.resultados), 2)  # longitudinal + estribo
        self.assertEqual(len(resumen.fallidos), 1)  # el estribo de columna, simulado como fallido
        self.assertEqual(len(resumen.creados), 1)
        self.assertIn("tipo de barra no encontrado", resumen.avisos[0])

    def test_conteo_por_rol(self):
        solicitudes, _ = construir_todas_las_solicitudes(
            [DatoViga(
                story="N1", label="B1", unique_name="VIG1", b_cm=30, h_cm=50, fc_mpa=21, fy_mpa=420,
                punto_inicial=(0, 0, 3), punto_final=(6, 0, 3),
            )], [], [], [],
            {"VIG1": design_engine.disenar_viga(as_req_top_cm2=10, as_req_bottom_cm2=8, b_cm=30, d_cm=45, h_cm=50, fc_mpa=21, fy_mpa=420)},
            {"VIG1": "r_vig1"},
        )
        resumen = crear_refuerzo_en_revit(doc=None, solicitudes=solicitudes, creador=_creador_falso)
        conteo = resumen.conteo_por_rol()
        self.assertEqual(conteo["longitudinal_top"], {"creados": 1, "fallidos": 0})
        self.assertEqual(conteo["estribo"], {"creados": 1, "fallidos": 0})


if __name__ == "__main__":
    unittest.main()
