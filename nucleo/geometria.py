"""Primitivas de geometría computacional en el plano.

Todo se basa en el producto vectorial (giro), como en las Ideas clave del
tema 5 (§5.5, intersección de segmentos) y el vídeo 07.02 de la asignatura:

* ``orientacion``: signo del giro p -> q -> r (antihorario, horario o colineal).
* ``segmentos_intersectan``: cada segmento cubre la línea del otro, o un
  extremo cae sobre el otro segmento (caso límite).
* ``punto_en_poligono``: regla par-impar (rayo horizontal).
* ``envolvente_convexa``: cadena monótona de Andrew, variante del Graham scan.

Los puntos son tuplas ``(x, y)`` en kilómetros.
"""

import math

EPS = 1e-9


def orientacion(p, q, r):
    """Producto vectorial (q - p) x (r - p).

    > 0: giro antihorario; < 0: horario; 0: colineales.
    """
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def _signo(v):
    if v > EPS:
        return 1
    if v < -EPS:
        return -1
    return 0


def en_segmento(p, q, r):
    """¿El punto r, colineal con p y q, cae dentro del segmento pq?"""
    return (min(p[0], q[0]) - EPS <= r[0] <= max(p[0], q[0]) + EPS
            and min(p[1], q[1]) - EPS <= r[1] <= max(p[1], q[1]) + EPS)


def segmentos_intersectan(p1, p2, p3, p4):
    """¿Se tocan o se cruzan los segmentos p1p2 y p3p4?

    Incluye los casos límite (un extremo sobre el otro segmento y segmentos
    colineales solapados), así que es una prueba conservadora.
    """
    d1 = _signo(orientacion(p3, p4, p1))
    d2 = _signo(orientacion(p3, p4, p2))
    d3 = _signo(orientacion(p1, p2, p3))
    d4 = _signo(orientacion(p1, p2, p4))
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    if d1 == 0 and en_segmento(p3, p4, p1):
        return True
    if d2 == 0 and en_segmento(p3, p4, p2):
        return True
    if d3 == 0 and en_segmento(p1, p2, p3):
        return True
    if d4 == 0 and en_segmento(p1, p2, p4):
        return True
    return False


def punto_en_poligono(pt, poligono):
    """Regla par-impar: cuenta los cruces de un rayo horizontal hacia la derecha."""
    x, y = pt
    dentro = False
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_corte = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x_corte > x:
                dentro = not dentro
    return dentro


def segmento_cruza_poligono(a, b, poligono):
    """¿El segmento ab entra en el polígono o toca su borde?

    Se comprueba la intersección con cada lado (prueba de giros) y, para el
    caso de un segmento que quede entero dentro, el punto medio.
    """
    n = len(poligono)
    for i in range(n):
        if segmentos_intersectan(a, b, poligono[i], poligono[(i + 1) % n]):
            return True
    medio = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
    return punto_en_poligono(medio, poligono)


def centroide(poligono):
    """Centroide de los vértices (basta para un polígono convexo)."""
    n = len(poligono)
    return (sum(p[0] for p in poligono) / n, sum(p[1] for p in poligono) / n)


def ampliar_poligono(poligono, margen):
    """Homotecia desde el centroide para que cada vértice se aleje al menos ``margen``.

    En un polígono convexo, la homotecia con razón > 1 y centro interior
    contiene al original sin tocarlo: sus vértices sirven de «esquinas
    seguras» para rodear la zona prohibida.
    """
    c = centroide(poligono)
    radio_min = min(math.hypot(p[0] - c[0], p[1] - c[1]) for p in poligono)
    s = 1.0 + margen / radio_min
    return [(c[0] + s * (p[0] - c[0]), c[1] + s * (p[1] - c[1])) for p in poligono]


def envolvente_convexa(puntos):
    """Cadena monótona de Andrew: devuelve los vértices en sentido antihorario."""
    pts = sorted(set(puntos))
    if len(pts) <= 2:
        return pts
    inferior = []
    for p in pts:
        while len(inferior) >= 2 and orientacion(inferior[-2], inferior[-1], p) <= EPS:
            inferior.pop()
        inferior.append(p)
    superior = []
    for p in reversed(pts):
        while len(superior) >= 2 and orientacion(superior[-2], superior[-1], p) <= EPS:
            superior.pop()
        superior.append(p)
    return inferior[:-1] + superior[:-1]


def longitud_en_circulo(a, b, centro, radio):
    """Longitud del segmento ab que queda dentro de un círculo (solución analítica)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    fx, fy = a[0] - centro[0], a[1] - centro[1]
    aa = dx * dx + dy * dy
    if aa < EPS:
        return 0.0
    bb = 2.0 * (fx * dx + fy * dy)
    cc = fx * fx + fy * fy - radio * radio
    disc = bb * bb - 4.0 * aa * cc
    if disc <= 0.0:
        return 0.0
    raiz = math.sqrt(disc)
    t1 = (-bb - raiz) / (2.0 * aa)
    t2 = (-bb + raiz) / (2.0 * aa)
    t1, t2 = max(t1, 0.0), min(t2, 1.0)
    if t2 <= t1:
        return 0.0
    return (t2 - t1) * math.sqrt(aa)
