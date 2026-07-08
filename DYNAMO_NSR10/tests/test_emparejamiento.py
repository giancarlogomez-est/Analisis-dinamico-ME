import unittest

from motor_correlacion.emparejamiento import (
    emparejar_elemento,
    emparejar_todos,
    generar_reporte_excepciones,
)
from motor_correlacion.modelo import ElementoDestino, ElementoOrigen


class TestEmparejarElemento(unittest.TestCase):
    def test_match_unico_por_geometria(self):
        origen = ElementoOrigen(id="C1_etabs", tipo="columna", nivel="Nivel 1", punto=(10, 10, 0))
        destinos = [
            ElementoDestino(id="D1", tipo="columna", nivel="Nivel 1", punto=(10.05, 10.02, 0), etiqueta="C1"),
        ]
        r = emparejar_elemento(origen, destinos)
        self.assertEqual(r.criterio, "geometria")
        self.assertEqual(r.destino.id, "D1")
        self.assertTrue(r.resuelto)

    def test_sin_candidatos_por_nivel_distinto(self):
        origen = ElementoOrigen(id="C1_etabs", tipo="columna", nivel="Nivel 1", punto=(10, 10, 0))
        destinos = [
            ElementoDestino(id="D1", tipo="columna", nivel="Nivel 2", punto=(10.05, 10.02, 0)),
        ]
        r = emparejar_elemento(origen, destinos)
        self.assertEqual(r.criterio, "sin_candidatos")
        self.assertFalse(r.resuelto)

    def test_sin_candidatos_por_distancia_excesiva(self):
        origen = ElementoOrigen(id="C1_etabs", tipo="columna", nivel="Nivel 1", punto=(10, 10, 0))
        destinos = [
            ElementoDestino(id="D1", tipo="columna", nivel="Nivel 1", punto=(10.5, 10.5, 0)),
        ]
        r = emparejar_elemento(origen, destinos, tolerancia_m=0.10)
        self.assertEqual(r.criterio, "sin_candidatos")

    def test_ambiguo_sin_desempate_posible(self):
        origen = ElementoOrigen(id="V1_etabs", tipo="viga", nivel="N1", punto=(0, 0, 0))
        destinos = [
            ElementoDestino(id="D1", tipo="viga", nivel="N1", punto=(0.03, 0, 0), etiqueta="V1"),
            ElementoDestino(id="D2", tipo="viga", nivel="N1", punto=(0.05, 0, 0), etiqueta="V2"),
        ]
        r = emparejar_elemento(origen, destinos)
        self.assertEqual(r.criterio, "ambiguo")
        self.assertFalse(r.resuelto)
        self.assertEqual(len(r.candidatos_ambiguos), 2)

    def test_ambiguo_resuelto_por_etiqueta(self):
        origen = ElementoOrigen(id="V1_etabs", tipo="viga", nivel="N1", punto=(0, 0, 0), etiqueta="V1")
        destinos = [
            ElementoDestino(id="D1", tipo="viga", nivel="N1", punto=(0.03, 0, 0), etiqueta="V1"),
            ElementoDestino(id="D2", tipo="viga", nivel="N1", punto=(0.05, 0, 0), etiqueta="V2"),
        ]
        r = emparejar_elemento(origen, destinos)
        self.assertEqual(r.criterio, "geometria+etiqueta")
        self.assertEqual(r.destino.id, "D1")

    def test_ambiguo_resuelto_por_margen_de_distancia(self):
        origen = ElementoOrigen(id="V1_etabs", tipo="viga", nivel="N1", punto=(0, 0, 0))
        destinos = [
            ElementoDestino(id="D1", tipo="viga", nivel="N1", punto=(0.01, 0, 0)),
            ElementoDestino(id="D2", tipo="viga", nivel="N1", punto=(0.09, 0, 0)),
        ]
        r = emparejar_elemento(origen, destinos)
        self.assertEqual(r.criterio, "geometria")
        self.assertEqual(r.destino.id, "D1")


class TestEmparejarTodosYReporte(unittest.TestCase):
    def test_reporte_incluye_solo_no_resueltos(self):
        origenes = [
            ElementoOrigen(id="OK", tipo="columna", nivel="N1", punto=(0, 0, 0)),
            ElementoOrigen(id="SINMATCH", tipo="columna", nivel="N1", punto=(50, 50, 0)),
            ElementoOrigen(id="AMBIGUO", tipo="viga", nivel="N1", punto=(5, 5, 0)),
        ]
        destinos = [
            ElementoDestino(id="D_OK", tipo="columna", nivel="N1", punto=(0.02, 0, 0)),
            ElementoDestino(id="D_A1", tipo="viga", nivel="N1", punto=(5.03, 5, 0)),
            ElementoDestino(id="D_A2", tipo="viga", nivel="N1", punto=(5.05, 5, 0)),
        ]
        resultados = emparejar_todos(origenes, destinos)
        reporte = generar_reporte_excepciones(resultados)

        self.assertEqual(len(reporte), 2)
        self.assertTrue(any("SINMATCH" in linea and "SIN MATCH" in linea for linea in reporte))
        self.assertTrue(any("AMBIGUO" in linea and "D_A1" in linea and "D_A2" in linea for linea in reporte))


if __name__ == "__main__":
    unittest.main()
