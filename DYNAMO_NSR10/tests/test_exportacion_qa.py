import csv
import os
import tempfile
import unittest

from motor_qa.exportacion import (
    exportar_csv,
    exportar_txt,
    filas_alertas_criticas,
    filas_resumen,
    texto_resumen,
)
from motor_qa.modelo import ElementoConDeficit, InformeQA, ResumenTipo


def _informe_sin_alertas():
    return InformeQA(
        diseno_etabs_actualizado=True,
        resumen_por_tipo={"viga": ResumenTipo(total=2, ok=1, revisar=1)},
        elementos_a_revisar=["viga 'V1' (nivel 'N1')"],
    )


def _informe_con_deficit():
    deficit = ElementoConDeficit(
        id="V_BUG", tipo="viga", campo="Top", as_provisto_cm2=1.29, as_requerido_cm2=10.0, ratio=0.129
    )
    return InformeQA(
        diseno_etabs_actualizado=False,
        resumen_por_tipo={"viga": ResumenTipo(total=1, revisar=1)},
        elementos_con_deficit=[deficit],
    )


class TestFilas(unittest.TestCase):
    def test_filas_resumen_encabezado_y_datos(self):
        filas = filas_resumen(_informe_sin_alertas())
        self.assertEqual(filas[0], ["Tipo", "Total", "OK", "Revisar", "Sin emparejar", "Ambiguos"])
        self.assertEqual(filas[1], ["viga", "2", "1", "1", "0", "0"])

    def test_filas_alertas_criticas(self):
        filas = filas_alertas_criticas(_informe_con_deficit())
        self.assertEqual(filas[0], ["Tipo", "Elemento", "Campo", "As_Provisto_cm2", "As_Requerido_cm2", "Ratio"])
        self.assertEqual(filas[1], ["viga", "V_BUG", "Top", "1.29", "10.00", "0.129"])

    def test_filas_alertas_criticas_vacio_cuando_no_hay_deficit(self):
        filas = filas_alertas_criticas(_informe_sin_alertas())
        self.assertEqual(len(filas), 1)  # solo el encabezado


class TestTextoResumen(unittest.TestCase):
    def test_sin_deficit_ni_desactualizado(self):
        texto = texto_resumen(_informe_sin_alertas())
        self.assertIn("Diseno ETABS vigente: Si", texto)
        self.assertIn("Sin deficits detectados", texto)
        self.assertIn("Revisado por:", texto)

    def test_con_deficit_y_diseno_desactualizado(self):
        texto = texto_resumen(_informe_con_deficit())
        self.assertIn("NO -- volver a correr el diseno", texto)
        self.assertIn("ALERTA CRITICA", texto)
        self.assertIn("V_BUG", texto)


class TestExportarArchivos(unittest.TestCase):
    def test_exportar_txt_escribe_archivo_legible(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, "informe.txt")
            exportar_txt(_informe_sin_alertas(), ruta)
            with open(ruta, encoding="utf-8") as f:
                contenido = f.read()
            self.assertIn("Informe QA", contenido)

    def test_exportar_csv_escribe_dos_archivos_parseables(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta_resumen = os.path.join(tmp, "resumen.csv")
            ruta_alertas = os.path.join(tmp, "alertas.csv")
            exportar_csv(_informe_con_deficit(), ruta_resumen, ruta_alertas)

            with open(ruta_resumen, newline="", encoding="utf-8") as f:
                filas = list(csv.reader(f))
            self.assertEqual(filas[0][0], "Tipo")

            with open(ruta_alertas, newline="", encoding="utf-8") as f:
                filas = list(csv.reader(f))
            self.assertEqual(filas[1][1], "V_BUG")


if __name__ == "__main__":
    unittest.main()
