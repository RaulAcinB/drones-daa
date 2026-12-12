"""Dominancia, frentes de Pareto y métricas de calidad.

* Dominancia y frente: Ideas clave del tema 9 (§9.2) y Entrenamientos 1 y 4
  del tema 5.
* Distancia de hacinamiento (crowding distance): la de NSGA-II (tema 9, §9.5),
  usada para acotar el tamaño del archivo de la metaheurística.
* Hipervolumen: no está en el material del curso. Definición de Zitzler y
  Thiele (1999): volumen del espacio de objetivos dominado por el frente y
  acotado por un punto de referencia.
* Diversidad: distancia media entre las soluciones del frente, como pide el
  enunciado.

Todos los objetivos se minimizan. Un punto es una tupla de números.
"""

import math


def domina(a, b):
    """¿a domina a b? (no peor en todo y mejor en algo)."""
    mejor = False
    for x, y in zip(a, b):
        if x > y + 1e-9:
            return False
        if x < y - 1e-9:
            mejor = True
    return mejor


def domina_debil(a, b):
    """¿a es menor o igual que b en todos los objetivos?"""
    return all(x <= y + 1e-9 for x, y in zip(a, b))


def no_dominados(puntos):
    """Puntos no dominados, sin repetidos (O(m²), suficiente para frentes pequeños)."""
    unicos = []
    vistos = set()
    for p in puntos:
        clave = tuple(round(v, 9) for v in p)
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(p)
    return [p for p in unicos if not any(domina(q, p) for q in unicos)]


class Archivo:
    """Conjunto de soluciones no dominadas con su recorrido asociado.

    Si se fija ``maximo``, al superarlo se elimina la solución con menor
    distancia de hacinamiento (la más «apiñada»), como en NSGA-II.
    """

    def __init__(self, maximo=None):
        self.maximo = maximo
        self.objetivos = []
        self.rutas = []

    def __len__(self):
        return len(self.objetivos)

    def dominado_por_alguno(self, punto):
        """¿Algún punto del archivo es menor o igual que ``punto`` en todo?"""
        for q in self.objetivos:
            if domina_debil(q, punto):
                return True
        return False

    def insertar(self, punto, ruta):
        """Añade el punto si nadie lo domina (ni lo iguala). Devuelve si entró."""
        if self.dominado_por_alguno(punto):
            return False
        conservar = [i for i, q in enumerate(self.objetivos) if not domina(punto, q)]
        self.objetivos = [self.objetivos[i] for i in conservar]
        self.rutas = [self.rutas[i] for i in conservar]
        self.objetivos.append(tuple(punto))
        self.rutas.append(list(ruta))
        if self.maximo is not None and len(self.objetivos) > self.maximo:
            dist = distancia_hacinamiento(self.objetivos)
            peor = min(range(len(dist)), key=lambda i: dist[i])
            del self.objetivos[peor]
            del self.rutas[peor]
        return True

    def soluciones(self):
        """Pares (objetivos, ruta) ordenados por el primer objetivo."""
        return sorted(zip(self.objetivos, self.rutas), key=lambda par: par[0])


def distancia_hacinamiento(puntos):
    """Distancia de hacinamiento de NSGA-II; los extremos valen infinito."""
    m = len(puntos)
    if m == 0:
        return []
    dist = [0.0] * m
    for k in range(len(puntos[0])):
        orden = sorted(range(m), key=lambda i: puntos[i][k])
        lo, hi = puntos[orden[0]][k], puntos[orden[-1]][k]
        dist[orden[0]] = dist[orden[-1]] = math.inf
        if hi - lo < 1e-12:
            continue
        for j in range(1, m - 1):
            dist[orden[j]] += (puntos[orden[j + 1]][k] - puntos[orden[j - 1]][k]) / (hi - lo)
    return dist


def normalizar(puntos, ideal, nadir):
    """Lleva cada objetivo a [0, 1] con el punto ideal y el nadir de referencia."""
    rango = [n - i if n - i > 1e-12 else 1.0 for i, n in zip(ideal, nadir)]
    return [tuple((p[k] - ideal[k]) / rango[k] for k in range(len(p))) for p in puntos]


def hipervolumen_2d(puntos, ref):
    """Área dominada por puntos 2D (minimización) y acotada por ``ref``."""
    pts = [p for p in puntos if p[0] < ref[0] and p[1] < ref[1]]
    pts = sorted(no_dominados(pts))
    area = 0.0
    for i, (x, y) in enumerate(pts):
        x_sig = pts[i + 1][0] if i + 1 < len(pts) else ref[0]
        area += (x_sig - x) * (ref[1] - y)
    return area


def hipervolumen_3d(puntos, ref):
    """Volumen dominado en 3D por cortes en el tercer objetivo.

    Entre dos valores consecutivos z_i < z_{i+1} del tercer objetivo, la
    sección es el área 2D dominada por los puntos con z <= z_i.
    """
    pts = [p for p in puntos if all(p[k] < ref[k] for k in range(3))]
    if not pts:
        return 0.0
    cortes = sorted(set(p[2] for p in pts))
    volumen = 0.0
    for i, z in enumerate(cortes):
        z_sig = cortes[i + 1] if i + 1 < len(cortes) else ref[2]
        seccion = [(p[0], p[1]) for p in pts if p[2] <= z]
        volumen += (z_sig - z) * hipervolumen_2d(seccion, (ref[0], ref[1]))
    return volumen


def diversidad(puntos):
    """Distancia euclídea media entre todos los pares de soluciones."""
    m = len(puntos)
    if m < 2:
        return 0.0
    total = 0.0
    for i in range(m):
        for j in range(i + 1, m):
            total += math.dist(puntos[i], puntos[j])
    return total / (m * (m - 1) / 2)
