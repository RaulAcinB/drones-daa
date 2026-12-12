"""Generador reproducible de instancias (mapas de 10 x 10 km).

Cada instancia tiene:
* el hub en el centro y N destinos al azar fuera de las zonas no-fly;
* al menos 3 zonas no-fly convexas: envolvente convexa (tema 7) de puntos
  al azar dentro de un círculo, sin solaparse entre sí;
* estaciones de recarga repartidas por sectores alrededor del hub;
* zonas sensibles circulares (colegios, hospitales...) que suman riesgo;
* viento, que hace que la energía de u -> v no sea la de v -> u.

El consumo por km se ajusta para que cualquier ruta sea factible con la
política de recarga (ver ``nucleo/instancia.py``) y aun así haga falta
recargar varias veces.

Uso: ``python3 experimentos/generar_instancias.py [carpeta_salida]``
"""

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo import geometria as geo  # noqa: E402
from nucleo.instancia import Mapa  # noqa: E402

LADO = 10.0
MARGEN = 0.15
TAMANOS = (10, 15, 20, 25)


def _poligonos(rng, k, hub):
    zonas, circulos = [], []
    intentos = 0
    while len(zonas) < k:
        intentos += 1
        if intentos > 10000:
            raise RuntimeError("No caben las zonas no-fly")
        radio = rng.uniform(0.7, 1.4)
        c = (rng.uniform(1.5, LADO - 1.5), rng.uniform(1.5, LADO - 1.5))
        if math.dist(c, hub) < radio + 1.0:
            continue
        if any(math.dist(c, c2) < radio + r2 + 4 * MARGEN + 0.4 for c2, r2 in circulos):
            continue
        puntos = []
        for _ in range(9):
            ang = rng.uniform(0, 2 * math.pi)
            rr = radio * math.sqrt(rng.uniform(0.35, 1.0))
            puntos.append((round(c[0] + rr * math.cos(ang), 3),
                           round(c[1] + rr * math.sin(ang), 3)))
        poli = geo.envolvente_convexa(puntos)
        if len(poli) < 4:
            continue
        zonas.append(poli)
        circulos.append((c, radio))
    return zonas


def _libre(p, zonas, otros, separacion):
    for poli in zonas:
        if geo.punto_en_poligono(p, geo.ampliar_poligono(poli, 3 * MARGEN)):
            return False
    return all(math.dist(p, q) >= separacion for q in otros)


def generar(n, semilla):
    """Devuelve el diccionario JSON de una instancia con n destinos."""
    rng = random.Random(semilla)
    hub = (LADO / 2, LADO / 2)
    zonas = _poligonos(rng, 3 + (n - 10) // 10, hub)

    estaciones = []
    s = 3 + n // 10
    for i in range(s):
        while True:
            ang = 2 * math.pi * (i + rng.uniform(0.2, 0.8)) / s
            rr = rng.uniform(2.5, 4.0)
            p = (round(hub[0] + rr * math.cos(ang), 3), round(hub[1] + rr * math.sin(ang), 3))
            if _libre(p, zonas, estaciones + [hub], 1.0):
                estaciones.append(p)
                break

    destinos = []
    while len(destinos) < n:
        p = (round(rng.uniform(0.5, LADO - 0.5), 3), round(rng.uniform(0.5, LADO - 0.5), 3))
        if _libre(p, zonas, destinos + estaciones + [hub], 0.4):
            destinos.append(p)

    sensibles = []
    for _ in range(3 + n // 5):
        sensibles.append({"x": round(rng.uniform(1.0, LADO - 1.0), 3),
                          "y": round(rng.uniform(1.0, LADO - 1.0), 3),
                          "radio": round(rng.uniform(0.8, 1.8), 3),
                          "peso": round(rng.uniform(2.0, 6.0), 2)})

    datos = {
        "nombre": "n%d" % n,
        "semilla": semilla,
        "descripcion": "Mapa de %g x %g km con %d destinos" % (LADO, LADO, n),
        "unidades": {"coordenadas": "km", "bateria": "% de la capacidad"},
        "hub": list(hub),
        "destinos": [list(p) for p in destinos],
        "estaciones": [list(p) for p in estaciones],
        "zonas_no_fly": [[list(p) for p in poli] for poli in zonas],
        "zonas_sensibles": sensibles,
        "riesgo_base": 0.1,
        "viento": {"direccion_grados": round(rng.uniform(0, 360), 1),
                   "alfa": round(rng.uniform(0.15, 0.3), 2)},
        "margen_seguridad_km": MARGEN,
        "bateria": {"capacidad": 100.0, "consumo_km": 1.0},
    }

    # Ajuste del consumo: con 1 unidad/km se mide la peor necesidad y se
    # escala para que la capacidad la cubra con un 10 % de holgura.
    m = Mapa(datos)
    est = m.idx_estaciones
    peor = max(
        max(m.E[e][v] + m.alcance[v] for e in est for v in range(1, n + 1)),
        max(m.E[e][0] for e in est),
        max(m.E[0][e] for e in est),
    )
    datos["bateria"]["consumo_km"] = math.floor(100.0 / (peor * 1.1) * 100) / 100
    return datos


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    for n in TAMANOS:
        datos = generar(n, semilla=1000 + n)
        ruta = os.path.join(carpeta, "n%d.json" % n)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
        print("Instancia escrita:", ruta)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "datos"))
