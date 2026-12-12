"""Heurística geométrica: rutas factibles rápidas con visibilidad e intersección.

Pasos:
1. Los arcos ya esquivan las zonas no-fly: son caminos del grafo de
   visibilidad (``nucleo/instancia.py``), cuyos segmentos se validan con la
   prueba de intersección de segmentos.
2. Construcción geométrica de rutas candidatas:
   * barrido angular alrededor del hub (orden por ángulo polar, como el
     Graham scan del tema 7), en los dos sentidos;
   * vecino más próximo (tema 6) con un coste escalarizado
     lambda * distancia + (1 - lambda) * riesgo, para 11 valores de lambda
     (suma ponderada, Entrenamiento 2 del tema 5).
3. Mejora con 2-opt guiado por cruces: primero se deshacen los pares de
   tramos que se cortan (prueba de intersección de segmentos), porque en el
   plano una ruta con cruces se puede acortar; después, 2-opt completo.
4. Todas las rutas evaluadas pasan por un archivo de Pareto; se devuelve el
   frente no dominado en (distancia, riesgo, recargas).

Es determinista: misma instancia, mismo resultado.
"""

import math

from nucleo import geometria as geo
from nucleo.pareto import Archivo

LAMBDAS = [i / 10 for i in range(11)]


def _escalar(obj, lam, d_ref, r_ref):
    return lam * obj[0] / d_ref + (1 - lam) * obj[1] / r_ref + 0.01 * obj[2]


def barrido_angular(mapa):
    """Destinos ordenados por ángulo polar alrededor del hub."""
    hx, hy = mapa.hub
    return sorted(range(1, mapa.n + 1),
                  key=lambda v: math.atan2(mapa.terminales[v][1] - hy, mapa.terminales[v][0] - hx))


def vecino_mas_proximo(mapa, lam):
    """Ruta voraz con el coste de arco lam * D/Dmax + (1 - lam) * R/Rmax."""
    n = mapa.n
    dmax = max(max(f[:n + 1]) for f in mapa.D[:n + 1])
    rmax = max(max(f[:n + 1]) for f in mapa.R[:n + 1]) or 1.0
    pendientes = set(range(1, n + 1))
    ruta, actual = [], 0
    while pendientes:
        sig = min(pendientes, key=lambda v: (lam * mapa.D[actual][v] / dmax
                                             + (1 - lam) * mapa.R[actual][v] / rmax, v))
        ruta.append(sig)
        pendientes.remove(sig)
        actual = sig
    return ruta


def cruces(mapa, ruta):
    """Pares (i, j) de 2-opt que deshacen tramos rectos que se cortan."""
    pts = [mapa.terminales[v] for v in [0] + ruta + [0]]
    pares = []
    for a in range(len(pts) - 1):
        for b in range(a + 2, len(pts) - 1):
            if a == 0 and b == len(pts) - 2:
                continue  # tramos que comparten el hub
            if geo.segmentos_intersectan(pts[a], pts[a + 1], pts[b], pts[b + 1]):
                pares.append((a, b - 1))
    return pares


def dos_opt(mapa, ruta, lam, d_ref, r_ref, archivo):
    """Mejora 2-opt (primera mejora), empezando por los cruces."""
    n = len(ruta)
    obj = mapa.evaluar(ruta)
    mejor = _escalar(obj, lam, d_ref, r_ref)
    archivo.insertar(obj, ruta)

    def probar(i, j):
        nonlocal ruta, mejor
        nueva = ruta[:i] + ruta[i:j + 1][::-1] + ruta[j + 1:]
        o = mapa.evaluar(nueva)
        if o is None:
            return False
        archivo.insertar(o, nueva)
        valor = _escalar(o, lam, d_ref, r_ref)
        if valor < mejor - 1e-12:
            ruta, mejor = nueva, valor
            return True
        return False

    mejorado = True
    while mejorado:
        mejorado = False
        for i, j in cruces(mapa, ruta):
            if probar(i, j):
                mejorado = True
        for i in range(n - 1):
            for j in range(i + 1, n):
                if probar(i, j):
                    mejorado = True
    return ruta


def resolver(mapa, lambdas=LAMBDAS):
    """Devuelve el archivo de Pareto con las rutas encontradas."""
    archivo = Archivo()
    barrido = barrido_angular(mapa)
    ref = mapa.evaluar(barrido)
    d_ref, r_ref = ref[0], max(ref[1], 1e-9)
    candidatas = [(barrido, lam) for lam in (0.0, 0.5, 1.0)]
    candidatas += [(barrido[::-1], lam) for lam in (0.0, 0.5, 1.0)]
    candidatas += [(vecino_mas_proximo(mapa, lam), lam) for lam in lambdas]
    for ruta, lam in candidatas:
        dos_opt(mapa, list(ruta), lam, d_ref, r_ref, archivo)
    return archivo
