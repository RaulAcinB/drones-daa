"""Recocido simulado multiobjetivo con archivo de Pareto (metaheurística aleatorizada).

Recocido simulado: Ideas clave del tema 8 (§8.5) y Entrenamiento 2 del tema 9.
Se acepta siempre un vecino mejor y uno peor con probabilidad exp(-delta / T),
y la temperatura baja geométricamente (T <- alfa * T).

Versión multiobjetivo:
* parte de las rutas de la heurística geométrica, que refina;
* lanza una cadena por cada vector de pesos (w_d, w_r, w_k) de la suma
  ponderada w_d * distancia + w_r * riesgo + w_k * recargas (normalizados;
  Entrenamiento 2 del tema 5), para cubrir distintas zonas del frente;
* cada ruta evaluada se ofrece a un archivo de Pareto en (distancia, riesgo,
  recargas); si el archivo se llena, se descarta la solución más apiñada
  según la distancia de hacinamiento de NSGA-II (tema 9, §9.5).

Vecindario: 2-opt (invertir un tramo), Or-opt (mover un bloque de 1 a 3
destinos) o intercambiar dos destinos.
Es estocástico: la semilla fija la secuencia de números aleatorios.
"""

import math
import random

from geo_heuristic import geometrico
from nucleo.pareto import Archivo


def _vecino(ruta, rng):
    n = len(ruta)
    i, j = sorted(rng.sample(range(n), 2))
    tipo = rng.random()
    nueva = list(ruta)
    if tipo < 0.5:
        nueva[i:j + 1] = reversed(nueva[i:j + 1])
    elif tipo < 0.8:
        # Or-opt: mover un bloque de 1 a 3 destinos a otra posición.
        largo = min(rng.randint(1, 3), n - i)
        bloque = nueva[i:i + largo]
        del nueva[i:i + largo]
        pos = rng.randint(0, len(nueva))
        nueva[pos:pos] = bloque
    else:
        nueva[i], nueva[j] = nueva[j], nueva[i]
    return nueva


PESOS = [(1.0, 0.0, 0.0), (0.75, 0.25, 0.0), (0.5, 0.5, 0.0), (0.25, 0.75, 0.0),
         (0.0, 1.0, 0.0), (0.45, 0.1, 0.45), (0.1, 0.45, 0.45)]


def resolver(mapa, semilla=1, iteraciones_por_cadena=None, pesos=PESOS, maximo_archivo=80):
    """Devuelve el archivo de Pareto refinado."""
    rng = random.Random(semilla)
    inicial = geometrico.resolver(mapa)
    archivo = Archivo(maximo=maximo_archivo)
    for obj, ruta in inicial.soluciones():
        archivo.insertar(obj, ruta)
    d_ref = min(o[0] for o in archivo.objetivos)
    r_ref = max(min(o[1] for o in archivo.objetivos), 1e-9)
    k_ref = max(min(o[2] for o in archivo.objetivos), 1)
    iteraciones = iteraciones_por_cadena or 1000 * mapa.n

    def f(obj, w):
        return (w[0] * obj[0] / d_ref + w[1] * obj[1] / r_ref + w[2] * obj[2] / k_ref
                + 0.001 * (obj[0] / d_ref + obj[1] / r_ref))

    for lam in pesos:
        ruta = list(min(archivo.rutas, key=lambda r: f(mapa.evaluar(r), lam)))
        actual = f(mapa.evaluar(ruta), lam)
        # Temperatura inicial: que un empeoramiento medio se acepte con p = 0,5.
        subidas = []
        for _ in range(30):
            o = mapa.evaluar(_vecino(ruta, rng))
            if o is not None and f(o, lam) > actual:
                subidas.append(f(o, lam) - actual)
        t0 = (sum(subidas) / len(subidas)) / math.log(2) if subidas else 1e-2
        alfa = (1e-3) ** (1.0 / iteraciones)
        temp = t0
        for _ in range(iteraciones):
            cand = _vecino(ruta, rng)
            o = mapa.evaluar(cand)
            if o is not None:
                archivo.insertar(o, cand)
                delta = f(o, lam) - actual
                if delta <= 0 or rng.random() < math.exp(-delta / temp):
                    ruta, actual = cand, actual + delta
            temp *= alfa
    return archivo
