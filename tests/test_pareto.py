"""Pruebas de dominancia, archivo de Pareto, hipervolumen y diversidad."""

import math
import unittest

from nucleo import pareto as p


class TestPareto(unittest.TestCase):
    def test_dominancia(self):
        self.assertTrue(p.domina((1, 2), (2, 2)))
        self.assertFalse(p.domina((1, 2), (1, 2)))
        self.assertFalse(p.domina((1, 3), (2, 2)))

    def test_no_dominados(self):
        pts = [(2, 8), (4, 5), (3, 7), (6, 3), (5, 4), (5, 6), (7, 7)]
        self.assertEqual(sorted(p.no_dominados(pts)), [(2, 8), (3, 7), (4, 5), (5, 4), (6, 3)])
        # Ojo: con los datos del Entrenamiento 4 del tema 5 los cinco puntos son
        # no dominados: a (3, 7) no lo domina (4, 5) porque 3 < 4; el temario da F0 = {1, 2, 5}.

    def test_archivo(self):
        a = p.Archivo()
        self.assertTrue(a.insertar((2, 2, 1), [1]))
        self.assertFalse(a.insertar((3, 3, 1), [2]))   # dominado
        self.assertFalse(a.insertar((2, 2, 1), [3]))   # repetido
        self.assertTrue(a.insertar((1, 3, 1), [4]))
        self.assertTrue(a.insertar((1, 1, 1), [5]))    # domina a los dos
        self.assertEqual(a.objetivos, [(1, 1, 1)])

    def test_archivo_acotado(self):
        a = p.Archivo(maximo=3)
        for i in range(6):
            a.insertar((i, 5 - i, 0), [i])
        self.assertEqual(len(a), 3)
        self.assertIn((0, 5, 0), a.objetivos)   # los extremos se conservan
        self.assertIn((5, 0, 0), a.objetivos)

    def test_hipervolumen(self):
        self.assertAlmostEqual(p.hipervolumen_2d([(1, 3), (2, 2), (3, 1)], (4, 4)), 6.0)
        self.assertAlmostEqual(p.hipervolumen_3d([(0, 0, 0)], (1, 1, 1)), 1.0)
        # Dos puntos: (0,0,1) y (0.5,0.5,0) con referencia (1,1,2):
        # z in [0,1): solo el 2º -> 0.25; z in [1,2): los dos -> 1.0; total 1.25
        self.assertAlmostEqual(p.hipervolumen_3d([(0, 0, 1), (0.5, 0.5, 0)], (1, 1, 2)), 1.25)

    def test_diversidad_y_hacinamiento(self):
        self.assertAlmostEqual(p.diversidad([(0, 0), (3, 4)]), 5.0)
        self.assertEqual(p.diversidad([(1, 1)]), 0.0)
        d = p.distancia_hacinamiento([(0, 2), (1, 1), (2, 0)])
        self.assertTrue(math.isinf(d[0]) and math.isinf(d[2]))
        self.assertAlmostEqual(d[1], 2.0)

    def test_normalizar(self):
        self.assertEqual(p.normalizar([(2, 5, 3)], (1, 5, 3), (3, 5, 3)), [(0.5, 0.0, 0.0)])


if __name__ == "__main__":
    unittest.main()
