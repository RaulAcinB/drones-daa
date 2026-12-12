"""Pruebas del modelo (arcos, batería) y de los tres algoritmos."""

import itertools
import os
import random
import unittest

from experimentos.generar_instancias import generar
from exact_bb import ramificacion_poda
from geo_heuristic import geometrico
from metaheuristic import recocido
from nucleo import geometria as g
from nucleo.instancia import Mapa, cargar
from nucleo.pareto import domina, domina_debil, no_dominados

DATOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos")


def _redondear(puntos):
    return sorted(tuple(round(v, 6) for v in q) for q in puntos)


class TestModelo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapa = cargar(os.path.join(DATOS, "n10.json"))

    def test_arcos_evitan_zonas(self):
        m = self.mapa
        t = len(m.terminales)
        for u in range(t):
            for v in range(t):
                if u != v:
                    cam = m.camino(u, v)
                    for a, b in zip(cam, cam[1:]):
                        for poli in m.zonas:
                            self.assertFalse(g.segmento_cruza_poligono(a, b, poli))

    def test_grafo_dirigido(self):
        m = self.mapa
        self.assertTrue(any(abs(m.E[u][v] - m.E[v][u]) > 1e-6
                            for u in range(m.n + 1) for v in range(m.n + 1) if u != v))
        self.assertAlmostEqual(m.D[1][2], m.D[2][1])

    def test_bateria_nunca_negativa(self):
        m = self.mapa
        rng = random.Random(7)
        for _ in range(200):
            ruta = list(range(1, m.n + 1))
            rng.shuffle(ruta)
            obj = m.evaluar(ruta)
            self.assertIsNotNone(obj)
            paradas = m.detalle(ruta)
            self.assertEqual(sum(1 for p in paradas if p in m.idx_estaciones), obj[2])
            bateria = m.capacidad
            for a, b in zip(paradas, paradas[1:]):
                bateria -= m.E[a][b]
                self.assertGreaterEqual(bateria, -1e-9)
                if b in m.idx_estaciones:
                    bateria = m.capacidad


class TestAlgoritmos(unittest.TestCase):
    def _valida(self, mapa, archivo):
        self.assertGreater(len(archivo), 0)
        for obj, ruta in archivo.soluciones():
            self.assertEqual(sorted(ruta), list(range(1, mapa.n + 1)))
            self.assertEqual(_redondear([obj]), _redondear([mapa.evaluar(ruta)]))
        for a in archivo.objetivos:
            self.assertFalse(any(domina(b, a) for b in archivo.objetivos))

    def test_ramificacion_poda_es_exacta(self):
        for n, semilla in ((6, 1), (7, 2), (7, 5)):
            m = Mapa(generar(n, semilla))
            fuerza_bruta = no_dominados(
                [m.evaluar(list(p)) for p in itertools.permutations(range(1, n + 1))])
            archivo, stats = ramificacion_poda.resolver(m, limite_s=60)
            self.assertTrue(stats["completo"])
            self.assertEqual(_redondear(archivo.objetivos), _redondear(fuerza_bruta))
            self._valida(m, archivo)

    def test_heuristica_geometrica(self):
        m = cargar(os.path.join(DATOS, "n15.json"))
        a1 = geometrico.resolver(m)
        self._valida(m, a1)
        self.assertEqual(_redondear(a1.objetivos), _redondear(geometrico.resolver(m).objetivos))

    def test_recocido(self):
        m = cargar(os.path.join(DATOS, "n10.json"))
        a = recocido.resolver(m, semilla=3, iteraciones_por_cadena=500)
        self._valida(m, a)
        b = recocido.resolver(m, semilla=3, iteraciones_por_cadena=500)
        self.assertEqual(_redondear(a.objetivos), _redondear(b.objetivos))   # reproducible
        geo = geometrico.resolver(m)
        for p in geo.objetivos:   # refina: cada solución de la heurística sigue o está superada
            self.assertTrue(any(domina_debil(q, p) for q in a.objetivos))


if __name__ == "__main__":
    unittest.main()
