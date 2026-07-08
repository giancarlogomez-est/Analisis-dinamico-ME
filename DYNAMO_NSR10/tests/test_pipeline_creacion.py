import unittest

from motor_creacion.modelo import ResultadoCreacion, ResumenCreacion
from motor_creacion.pipeline import crear_elementos_desde_etabs, resultados_emparejamiento
from motor_etabs.modelo_datos import DatoColumna, DatoLosa, DatoMuro, DatoViga


def _creador_falso_columna(doc, dato, mapa_niveles, simbolo_base, nombres_parametros=None):
    if dato.story not in mapa_niveles:
        return ResultadoCreacion(
            id=dato.unique_name, tipo="columna", nivel=dato.story, creado=False,
            aviso=f"sin nivel para {dato.story}",
        )
    return ResultadoCreacion(
        id=dato.unique_name, tipo="columna", nivel=dato.story, creado=True,
        revit_element_id=f"revit_{dato.unique_name}", punto=dato.punto_insercion, etiqueta=dato.label,
    )


def _creador_falso_viga(doc, dato, mapa_niveles, simbolo_base, nombres_parametros=None):
    return ResultadoCreacion(
        id=dato.unique_name, tipo="viga", nivel=dato.story, creado=True,
        revit_element_id=f"revit_{dato.unique_name}", punto=dato.punto_medio, etiqueta=dato.label,
    )


def _creador_falso_muro(doc, dato, mapa_niveles, tipo_base):
    return ResultadoCreacion(
        id=dato.unique_name, tipo="muro", nivel=dato.story, creado=True,
        revit_element_id=f"revit_{dato.unique_name}", punto=dato.centroide, etiqueta=dato.pier,
    )


def _creador_falso_losa(doc, dato, mapa_niveles, tipo_base):
    return ResultadoCreacion(
        id=dato.unique_name, tipo="losa", nivel=dato.story, creado=True,
        revit_element_id=f"revit_{dato.unique_name}", punto=dato.centroide,
    )


class TestCrearElementosDesdeEtabs(unittest.TestCase):
    def setUp(self):
        self.columnas = [
            DatoColumna(
                story="N1", label="C1", unique_name="COL1", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
                altura_libre_cm=270, as_total_cm2=12.0, punto_insercion=(0, 0, 0),
            ),
            DatoColumna(
                story="SIN_NIVEL", label="C2", unique_name="COL2", b_cm=40, h_cm=40, fc_mpa=21, fy_mpa=420,
                altura_libre_cm=270, as_total_cm2=12.0, punto_insercion=(5, 5, 0),
            ),
        ]
        self.vigas = [
            DatoViga(story="N1", label="B1", unique_name="VIG1", b_cm=30, h_cm=50, fc_mpa=21, fy_mpa=420, punto_medio=(2, 0, 0)),
        ]
        self.muros = [
            DatoMuro(
                story="N1", pier="P1", unique_name="MUR1", espesor_cm=20, longitud_cm=300,
                fc_mpa=21, fy_mpa=420, as_vertical_cm2_m=5.0, as_horizontal_cm2_m=5.0, centroide=(0, 3, 0),
            ),
        ]
        self.losas = [
            DatoLosa(
                story="N1", unique_name="LOS1", h_cm=15, fc_mpa=21, fy_mpa=420,
                as_top_x_cm2_m=3, as_top_y_cm2_m=3, as_bottom_x_cm2_m=3, as_bottom_y_cm2_m=3, centroide=(2, 2, 0),
            ),
        ]
        self.mapa_niveles = {"N1": object()}

    def _crear(self):
        return crear_elementos_desde_etabs(
            doc=None,
            vigas=self.vigas,
            columnas=self.columnas,
            muros=self.muros,
            losas=self.losas,
            mapa_niveles=self.mapa_niveles,
            creador_columna=_creador_falso_columna,
            creador_viga=_creador_falso_viga,
            creador_muro=_creador_falso_muro,
            creador_losa=_creador_falso_losa,
        )

    def test_crea_los_elementos_con_nivel_valido(self):
        resumen = self._crear()
        self.assertEqual(len(resumen.resultados), 5)
        self.assertEqual(len(resumen.creados), 4)
        self.assertEqual(len(resumen.fallidos), 1)

    def test_elemento_sin_nivel_queda_como_fallido_con_aviso(self):
        resumen = self._crear()
        fallido = resumen.fallidos[0]
        self.assertEqual(fallido.id, "COL2")
        self.assertIn("sin nivel", fallido.aviso)

    def test_conteo_por_tipo(self):
        resumen = self._crear()
        conteo = resumen.conteo_por_tipo()
        self.assertEqual(conteo["columna"], {"creados": 1, "fallidos": 1})
        self.assertEqual(conteo["viga"], {"creados": 1, "fallidos": 0})
        self.assertEqual(conteo["muro"], {"creados": 1, "fallidos": 0})
        self.assertEqual(conteo["losa"], {"creados": 1, "fallidos": 0})

    def test_tasa_exito(self):
        resumen = self._crear()
        self.assertAlmostEqual(resumen.tasa_exito, 4 / 5)


class TestResultadosEmparejamiento(unittest.TestCase):
    def test_elemento_creado_queda_resuelto(self):
        resumen = ResumenCreacion(
            resultados=[
                ResultadoCreacion(
                    id="COL1", tipo="columna", nivel="N1", creado=True,
                    revit_element_id="revit_COL1", punto=(1, 2, 0), etiqueta="C1",
                )
            ]
        )
        salida = resultados_emparejamiento(resumen)
        self.assertEqual(len(salida), 1)
        self.assertTrue(salida[0].resuelto)
        self.assertEqual(salida[0].destino.id, "revit_COL1")
        self.assertEqual(salida[0].criterio, "creacion_directa")

    def test_elemento_fallido_queda_sin_resolver(self):
        resumen = ResumenCreacion(
            resultados=[
                ResultadoCreacion(id="COL2", tipo="columna", nivel="N1", creado=False, aviso="sin nivel")
            ]
        )
        salida = resultados_emparejamiento(resumen)
        self.assertFalse(salida[0].resuelto)
        self.assertIsNone(salida[0].destino)
        self.assertEqual(salida[0].criterio, "creacion_fallida")

    def test_punto_por_defecto_cuando_falta(self):
        resumen = ResumenCreacion(
            resultados=[ResultadoCreacion(id="COL3", tipo="columna", nivel="N1", creado=True, revit_element_id="r3")]
        )
        salida = resultados_emparejamiento(resumen)
        self.assertEqual(salida[0].origen.punto, (0.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
