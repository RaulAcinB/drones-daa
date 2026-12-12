"""Pruebas de las primitivas geométricas (intersección de segmentos, polígonos, círculos)."""

import math
import unittest

from nucleo import geometria as g


class TestGeometria(unittest.TestCase):
    def test_orientacion(self):
        self.assertGreater(g.orientacion((0, 0), (1, 0), (0, 1)), 0)   # antihorario
        self.assertLess(g.orientacion((0, 0), (0, 1), (1, 0)), 0)      # horario
        self.assertEqual(g.orientacion((0, 0), (1, 1), (2, 2)), 0)     # colineales

    def test_segmentos(self):
        self.assertTrue(g.segmentos_intersectan((0, 0), (2, 2), (0, 2), (2, 0)))   # se cruzan
        self.assertTrue(g.segmentos_intersectan((0, 0), (2, 0), (1, 0), (1, 1)))   # extremo encima
        # colineales solapados
        self.assertTrue(g.segmentos_intersectan((0, 0), (2, 0), (1, 0), (3, 0)))
        # colineales separados
        self.assertFalse(g.segmentos_intersectan((0, 0), (1, 0), (2, 0), (3, 0)))
        self.assertFalse(g.segmentos_intersectan((0, 0), (2, 0), (0, 1), (2, 1)))  # paralelos

    def test_poligonos(self):
        cuadrado = [(0, 0), (2, 0), (2, 2), (0, 2)]
        self.assertTrue(g.punto_en_poligono((1, 1), cuadrado))
        self.assertFalse(g.punto_en_poligono((3, 1), cuadrado))
        self.assertTrue(g.segmento_cruza_poligono((-1, 1), (3, 1), cuadrado))
        # segmento entero dentro
        self.assertTrue(g.segmento_cruza_poligono((0.5, 0.5), (1.5, 1.5), cuadrado))
        self.assertFalse(g.segmento_cruza_poligono((-1, 3), (3, 3), cuadrado))

    def test_envolvente(self):
        pts = [(0, 0), (2, 0), (2, 2), (0, 2), (1, 1), (1, 0)]
        self.assertEqual(sorted(g.envolvente_convexa(pts)), [(0, 0), (0, 2), (2, 0), (2, 2)])

    def test_ampliar(self):
        poli = [(0, 0), (3, 0), (3, 1), (0, 2)]
        grande = g.ampliar_poligono(poli, 0.2)
        for p in poli:
            self.assertTrue(g.punto_en_poligono(p, grande))
        for a, b in zip(grande, grande[1:] + grande[:1]):
            self.assertFalse(g.segmento_cruza_poligono(a, b, poli))

    def test_circulo(self):
        self.assertAlmostEqual(g.longitud_en_circulo((-2, 0), (2, 0), (0, 0), 1), 2.0)
        self.assertAlmostEqual(g.longitud_en_circulo((0, 0), (2, 0), (0, 0), 1), 1.0)
        self.assertEqual(g.longitud_en_circulo((-2, 2), (2, 2), (0, 0), 1), 0.0)
        cuerda = g.longitud_en_circulo((-2, 0.5), (2, 0.5), (0, 0), 1)
        self.assertAlmostEqual(cuerda, 2 * math.sqrt(0.75))


if __name__ == "__main__":
    unittest.main()
