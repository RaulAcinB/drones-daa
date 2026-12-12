"""Ramificación y poda multiobjetivo con cotas inferiores vectoriales.

Árbol de búsqueda (backtracking, tema 4 §4.3; Laboratorio 2): cada nivel
fija el siguiente destino de la ruta. El recorrido es en profundidad (LIFO),
probando primero el destino más cercano, para encontrar pronto rutas
completas que sirvan para podar.

Poda (ramificación y poda, tema 4 §4.4): en cada nodo se calcula una cota
inferior *vectorial* de cualquier ruta que lo complete,

    LB = (d + LB_d, r + LB_r, k + LB_k),

y se poda si algún punto del archivo de Pareto es menor o igual que LB en los
tres objetivos: ninguna ruta de esa rama podría entrar en el frente.

* LB_d y LB_r: cada destino pendiente tiene que recibir un arco desde otro
  pendiente o desde la posición actual, y hay que volver al hub. Se suma el
  arco de entrada más barato de cada uno, contando también el desvío por una
  estación (por eso la cota sigue siendo válida con la política de recarga).
* LB_k: con la energía mínima pendiente E y la batería actual b, hacen falta
  al menos ceil((E - b) / capacidad) recargas.

El archivo se puede inicializar con las rutas de la heurística geométrica
(arranque en caliente): cuanto mejor es el frente inicial, más se poda.

Si se agota el tiempo límite, devuelve el mejor frente encontrado e indica
que la búsqueda no terminó (el frente ya no está demostrado como exacto).
"""

import math
import sys
import time

from geo_heuristic import geometrico
from nucleo.pareto import Archivo


class _TiempoAgotado(Exception):
    pass


def _matrices_con_desvio(mapa):
    """Coste mínimo de ir de w a v, directo o pasando por una estación."""
    n = mapa.n
    est = mapa.idx_estaciones
    rango = range(n + 1)
    Dt = [[0.0] * (n + 1) for _ in rango]
    Rt = [[0.0] * (n + 1) for _ in rango]
    Et = [[0.0] * (n + 1) for _ in rango]
    for w in rango:
        for v in rango:
            if w == v:
                continue
            Dt[w][v] = mapa.D[w][v]  # la distancia es una métrica: el desvío nunca acorta
            Rt[w][v] = min([mapa.R[w][v]] + [mapa.R[w][s] + mapa.R[s][v] for s in est])
            Et[w][v] = min([mapa.E[w][v]] + [mapa.E[w][s] + mapa.E[s][v] for s in est])
    return Dt, Rt, Et


def resolver(mapa, limite_s=10.0, arranque=True):
    """Devuelve (archivo, estadísticas) con el frente encontrado."""
    inicio = time.perf_counter()
    n = mapa.n
    archivo = Archivo()
    if arranque:
        inicial = geometrico.resolver(mapa)
        for obj, ruta in inicial.soluciones():
            archivo.insertar(obj, ruta)

    Dt, Rt, Et = _matrices_con_desvio(mapa)
    # Arcos de entrada de cada destino, ordenados de menor a mayor coste.
    ent = {}
    for nombre, M in (("d", Dt), ("r", Rt), ("e", Et)):
        ent[nombre] = [None] + [sorted((M[w][v], w) for w in range(n + 1) if w != v)
                                for v in range(1, n + 1)]
        ent[nombre + "_vuelta"] = sorted((M[w][0], w) for w in range(1, n + 1))

    libre = [False] + [True] * n
    stats = {"nodos": 0, "podas": 0, "hojas": 0, "completo": True}
    limite = inicio + limite_s
    cap = mapa.capacidad

    def minimo(lista, actual):
        for valor, w in lista:
            if libre[w] or w == actual:
                return valor
        return 0.0

    def cota(actual, bateria):
        lb = [0.0, 0.0, 0.0]
        for v in range(1, n + 1):
            if libre[v]:
                lb[0] += minimo(ent["d"][v], actual)
                lb[1] += minimo(ent["r"][v], actual)
                lb[2] += minimo(ent["e"][v], actual)
        for i, clave in enumerate(("d_vuelta", "r_vuelta", "e_vuelta")):
            for valor, w in ent[clave]:
                if libre[w]:
                    lb[i] += valor
                    break
        recargas = max(0, math.ceil((lb[2] - bateria) / cap - 1e-9))
        return lb[0], lb[1], recargas

    ruta = []

    def explorar(actual, bateria, d, r, k, pendientes):
        stats["nodos"] += 1
        if stats["nodos"] % 2048 == 0 and time.perf_counter() > limite:
            raise _TiempoAgotado
        if pendientes == 0:
            res = mapa.tramo(actual, 0, bateria, final=True)
            if res is not None:
                stats["hojas"] += 1
                archivo.insertar((d + res[0], r + res[1], k + res[2]), ruta)
            return
        lb = cota(actual, bateria)
        if archivo.dominado_por_alguno((d + lb[0], r + lb[1], k + lb[2])):
            stats["podas"] += 1
            return
        hijos = sorted((v for v in range(1, n + 1) if libre[v]), key=lambda v: mapa.D[actual][v])
        for v in hijos:
            res = mapa.tramo(actual, v, bateria)
            if res is None:
                continue
            libre[v] = False
            ruta.append(v)
            explorar(v, res[3], d + res[0], r + res[1], k + res[2], pendientes - 1)
            ruta.pop()
            libre[v] = True

    limite_recursion = sys.getrecursionlimit()
    sys.setrecursionlimit(max(limite_recursion, 10 * n + 100))
    try:
        explorar(0, mapa.capacidad, 0.0, 0.0, 0, n)
    except _TiempoAgotado:
        stats["completo"] = False
    finally:
        sys.setrecursionlimit(limite_recursion)
    stats["segundos"] = time.perf_counter() - inicio
    return archivo, stats
