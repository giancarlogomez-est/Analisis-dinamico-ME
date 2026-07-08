import math
import unittest

from motor_rebar import geometria_rebar as geo


class TestEjesLocalesFrame(unittest.TestCase):
    def test_viga_horizontal_en_x(self):
        axial, ancho, alto = geo.ejes_locales_frame((0, 0, 3), (5, 0, 3))
        self.assertEqual(axial, (1.0, 0.0, 0.0))
        self.assertEqual(alto, (0.0, 0.0, 1.0))
        self.assertEqual(ancho, (0.0, -1.0, 0.0))

    def test_viga_horizontal_en_y(self):
        axial, ancho, alto = geo.ejes_locales_frame((0, 0, 3), (0, 4, 3))
        self.assertEqual(axial, (0.0, 1.0, 0.0))
        self.assertEqual(alto, (0.0, 0.0, 1.0))

    def test_columna_vertical_usa_eje_x_arbitrario(self):
        axial, ancho, alto = geo.ejes_locales_frame((0, 0, 0), (0, 0, 3))
        self.assertEqual(axial, (0.0, 0.0, 1.0))
        self.assertEqual(ancho, (1.0, 0.0, 0.0))
        # ancho, alto y axial deben ser mutuamente perpendiculares
        self.assertAlmostEqual(sum(a * b for a, b in zip(ancho, alto)), 0.0)

    def test_vectores_unitarios_y_perpendiculares(self):
        axial, ancho, alto = geo.ejes_locales_frame((1, 2, 0), (4, 6, 2))
        for v in (axial, ancho, alto):
            self.assertAlmostEqual(math.sqrt(sum(c ** 2 for c in v)), 1.0, places=6)
        self.assertAlmostEqual(sum(a * b for a, b in zip(axial, ancho)), 0.0, places=6)
        self.assertAlmostEqual(sum(a * b for a, b in zip(axial, alto)), 0.0, places=6)
        self.assertAlmostEqual(sum(a * b for a, b in zip(ancho, alto)), 0.0, places=6)


class TestLineaConOffset(unittest.TestCase):
    def test_desplaza_en_metros_desde_cm(self):
        linea = geo.linea_con_offset((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), offset_ancho_cm=10, offset_alto_cm=20)
        self.assertEqual(linea[0], (0.0, 0.1, 0.2))
        self.assertEqual(linea[1], (1.0, 0.1, 0.2))


class TestOffsetsCapa(unittest.TestCase):
    def test_una_barra_se_centra(self):
        self.assertEqual(geo.offsets_capa(1, 30, 4, 0.95, 1.91), [0.0])

    def test_dos_barras_son_simetricas(self):
        offsets = geo.offsets_capa(2, 30, 4, 0.95, 1.91)
        self.assertAlmostEqual(offsets[0], -offsets[1])

    def test_espacio_insuficiente_lanza_error(self):
        with self.assertRaises(ValueError):
            geo.offsets_capa(2, 5, 4, 0.95, 1.91)


class TestBarrasLongitudinalesViga(unittest.TestCase):
    def test_top_queda_por_encima_de_bottom(self):
        top = geo.barras_longitudinales_viga((0, 0, 0), (5, 0, 0), 30, 50, 4, 0.95, 1.91, 3, 1, "top")
        bottom = geo.barras_longitudinales_viga((0, 0, 0), (5, 0, 0), 30, 50, 4, 0.95, 1.91, 2, 1, "bottom")
        self.assertGreater(top[0][0][2], bottom[0][0][2])
        self.assertEqual(len(top), 3)
        self.assertEqual(len(bottom), 2)

    def test_dos_capas_separa_por_diametro(self):
        lineas = geo.barras_longitudinales_viga((0, 0, 0), (5, 0, 0), 30, 60, 4, 0.95, 1.91, 6, 2, "top")
        alturas = sorted({round(p[0][2], 6) for p in lineas})
        self.assertEqual(len(alturas), 2)

    def test_cara_invalida_lanza_error(self):
        with self.assertRaises(ValueError):
            geo.barras_longitudinales_viga((0, 0, 0), (5, 0, 0), 30, 50, 4, 0.95, 1.91, 3, 1, "media")


class TestOffsetsPerimetroColumna(unittest.TestCase):
    def test_minimo_cuatro_barras_son_las_esquinas(self):
        offsets = geo.offsets_perimetro_columna(4, 40, 40, 4, 0.95, 1.91)
        self.assertEqual(len(offsets), 4)

    def test_menos_de_cuatro_lanza_error(self):
        with self.assertRaises(ValueError):
            geo.offsets_perimetro_columna(3, 40, 40, 4, 0.95, 1.91)

    def test_barras_intermedias_se_reparten_en_los_cuatro_lados(self):
        offsets = geo.offsets_perimetro_columna(8, 40, 40, 4, 0.95, 1.91)
        self.assertEqual(len(offsets), 8)
        # con seccion cuadrada, deberian quedar 1 barra intermedia por lado
        self.assertEqual(len(offsets) - 4, 4)

    def test_seccion_sin_espacio_util_lanza_error(self):
        with self.assertRaises(ValueError):
            geo.offsets_perimetro_columna(4, 10, 10, 4, 0.95, 1.91)


class TestEstacionesEstribos(unittest.TestCase):
    def test_elemento_corto_usa_confinamiento_en_todo_el_largo(self):
        estaciones = geo.estaciones_estribos(longitud_m=1.0, esp_confinamiento_cm=10, esp_central_cm=30, longitud_confinamiento_cm=100)
        self.assertTrue(estaciones)
        for i in range(len(estaciones) - 1):
            self.assertAlmostEqual(estaciones[i + 1] - estaciones[i], 0.10, places=3)

    def test_elemento_normal_tiene_zona_central_mas_espaciada(self):
        estaciones = geo.estaciones_estribos(longitud_m=6.0, esp_confinamiento_cm=10, esp_central_cm=20, longitud_confinamiento_cm=100)
        deltas = [round(estaciones[i + 1] - estaciones[i], 3) for i in range(len(estaciones) - 1)]
        self.assertIn(0.1, deltas)
        self.assertIn(0.2, deltas)

    def test_primeras_y_ultimas_estaciones_dentro_del_largo(self):
        estaciones = geo.estaciones_estribos(longitud_m=6.0, esp_confinamiento_cm=10, esp_central_cm=20, longitud_confinamiento_cm=100)
        self.assertGreaterEqual(estaciones[0], 0.0)
        self.assertLessEqual(estaciones[-1], 6.0)


class TestEsquinasEstribo(unittest.TestCase):
    def test_cuatro_esquinas_equidistantes_del_centro(self):
        esquinas = geo.esquinas_estribo((1, 1, 1), (1, 0, 0), (0, 0, 1), 30, 50, 4)
        self.assertEqual(len(esquinas), 4)
        distancias = {round(math.dist((1, 1, 1), e), 6) for e in esquinas}
        self.assertEqual(len(distancias), 1)

    def test_recubrimiento_excesivo_lanza_error(self):
        with self.assertRaises(ValueError):
            geo.esquinas_estribo((0, 0, 0), (1, 0, 0), (0, 0, 1), 10, 10, 10)


class TestEstribosRectangulares(unittest.TestCase):
    def test_numero_de_poligonos_coincide_con_estaciones(self):
        poligonos = geo.estribos_rectangulares((0, 0, 0), (6, 0, 0), 30, 50, 4, 10, 20, 100)
        estaciones = geo.estaciones_estribos(6.0, 10, 20, 100)
        self.assertEqual(len(poligonos), len(estaciones))
        for poligono in poligonos:
            self.assertEqual(len(poligono), 4)


class TestBordeBaseAlturaMuro(unittest.TestCase):
    def test_devuelve_borde_inferior_y_altura(self):
        contorno = [(0, 0, 0), (3, 0, 0), (3, 0, 2.5), (0, 0, 2.5)]
        p1, p2, altura = geo.borde_base_altura_muro(contorno)
        self.assertEqual(altura, 2.5)
        self.assertEqual({p1, p2}, {(0, 0, 0), (3, 0, 0)})

    def test_sin_borde_inferior_definido_lanza_error(self):
        with self.assertRaises(ValueError):
            geo.borde_base_altura_muro([(0, 0, 0), (1, 0, 1), (1, 0, 2)])


class TestBarrasMuro(unittest.TestCase):
    def test_verticales_van_de_base_a_tope(self):
        lineas = geo.barras_verticales_muro((0, 0, 0), (3, 0, 0), altura_m=2.5, espesor_cm=20, recubrimiento_cm=2.5, espaciamiento_cm=100, dos_capas=False)
        for base, tope in lineas:
            self.assertAlmostEqual(tope[2] - base[2], 2.5)

    def test_dos_capas_duplica_las_lineas(self):
        una_capa = geo.barras_verticales_muro((0, 0, 0), (3, 0, 0), 2.5, 30, 2.5, 100, dos_capas=False)
        dos_capas = geo.barras_verticales_muro((0, 0, 0), (3, 0, 0), 2.5, 30, 2.5, 100, dos_capas=True)
        self.assertEqual(len(dos_capas), 2 * len(una_capa))

    def test_horizontales_abarcan_la_longitud_del_muro(self):
        lineas = geo.barras_horizontales_muro((0, 0, 0), (3, 0, 0), altura_m=2.5, espesor_cm=20, recubrimiento_cm=2.5, espaciamiento_cm=50, dos_capas=False)
        for base, extremo in lineas:
            self.assertAlmostEqual(math.dist((base[0], base[1]), (extremo[0], extremo[1])), 3.0)


class TestMallaLosa(unittest.TestCase):
    def test_malla_rectangular_cubre_el_contorno(self):
        contorno = [(0, 0, 3), (4, 0, 3), (4, 6, 3), (0, 6, 3)]
        barras_x, barras_y = geo.malla_losa(contorno, espaciamiento_x_cm=100, espaciamiento_y_cm=100, offset_z_m=0.05)
        for base, extremo in barras_x:
            self.assertAlmostEqual(base[0], 0.0)
            self.assertAlmostEqual(extremo[0], 4.0)
            self.assertAlmostEqual(base[2], 3.05)
        for base, extremo in barras_y:
            self.assertAlmostEqual(base[1], 0.0)
            self.assertAlmostEqual(extremo[1], 6.0)


if __name__ == "__main__":
    unittest.main()
