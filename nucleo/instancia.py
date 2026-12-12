"""Modelo del problema: mapa, grafo de visibilidad, pesos vectoriales y batería.

Terminales (índices de las matrices):
    0            hub central (salida y llegada)
    1 .. n       destinos de entrega
    n+1 .. n+S   estaciones de recarga

Cada arco dirigido (u, v) entre terminales es el camino más corto que evita
las zonas no-fly. Se obtiene con un grafo de visibilidad (fuente externa: de
Berg et al., 2008, cap. 15): sus nodos son los terminales y las esquinas de
las zonas ampliadas, y une dos nodos si el segmento no cruza ninguna zona
(prueba de intersección de segmentos). Sobre él se aplica Dijkstra.

El arco lleva el vector de pesos w(u, v) = <distancia, riesgo, energía>:
    distancia  longitud del camino (km);
    riesgo     riesgo_base * km + suma de peso * km dentro de cada zona sensible;
    energía    consumo_km * km * (1 - alfa * cos(rumbo, viento)): con viento a
               favor se gasta menos, así que E(u, v) != E(v, u) (grafo dirigido).

Política de recarga (forma parte de la función de evaluación): el dron sale
con la batería llena y en cada tramo u -> v vuela directo si, al llegar a v,
aún podría alcanzar la estación más cercana; si no, se desvía por la estación
que menos alarga el tramo y recarga al 100 %.
"""

import heapq
import json
import math

from nucleo import geometria as geo


class Mapa:
    """Instancia cargada y preprocesada."""

    def __init__(self, datos):
        self.nombre = datos["nombre"]
        self.datos = datos
        self.hub = tuple(datos["hub"])
        self.destinos = [tuple(p) for p in datos["destinos"]]
        self.estaciones = [tuple(p) for p in datos["estaciones"]]
        self.zonas = [[tuple(p) for p in poli] for poli in datos["zonas_no_fly"]]
        self.sensibles = datos["zonas_sensibles"]
        self.riesgo_base = datos["riesgo_base"]
        bat = datos["bateria"]
        self.capacidad = bat["capacidad"]
        self.consumo_km = bat["consumo_km"]
        viento = datos["viento"]
        ang = math.radians(viento["direccion_grados"])
        self.viento = (math.cos(ang), math.sin(ang))
        self.alfa = viento["alfa"]
        self.margen = datos["margen_seguridad_km"]

        self.n = len(self.destinos)
        self.terminales = [self.hub] + self.destinos + self.estaciones
        self.idx_estaciones = list(range(self.n + 1, len(self.terminales)))
        self._construir_visibilidad()
        self._calcular_matrices()
        self._preparar_recarga()

    # ------------------------------------------------------------------
    # Grafo de visibilidad y caminos más cortos
    # ------------------------------------------------------------------
    def _construir_visibilidad(self):
        esquinas = []
        for poli in self.zonas:
            esquinas.extend(geo.ampliar_poligono(poli, self.margen))
        self.nodos = list(self.terminales) + esquinas
        m = len(self.nodos)
        self.adyacencia = [[] for _ in range(m)]
        self.aristas_visibles = 0
        for i in range(m):
            for j in range(i + 1, m):
                a, b = self.nodos[i], self.nodos[j]
                if not any(geo.segmento_cruza_poligono(a, b, poli) for poli in self.zonas):
                    d = math.dist(a, b)
                    self.adyacencia[i].append((j, d))
                    self.adyacencia[j].append((i, d))
                    self.aristas_visibles += 1

    def _dijkstra(self, origen):
        m = len(self.nodos)
        dist = [math.inf] * m
        previo = [-1] * m
        dist[origen] = 0.0
        cola = [(0.0, origen)]
        while cola:
            d, u = heapq.heappop(cola)
            if d > dist[u]:
                continue
            for v, w in self.adyacencia[u]:
                nd = d + w
                if nd < dist[v] - 1e-12:
                    dist[v] = nd
                    previo[v] = u
                    heapq.heappush(cola, (nd, v))
        return dist, previo

    def _calcular_matrices(self):
        t = len(self.terminales)
        self.D = [[0.0] * t for _ in range(t)]
        self.R = [[0.0] * t for _ in range(t)]
        self.E = [[0.0] * t for _ in range(t)]
        self._previos = []
        for u in range(t):
            dist, previo = self._dijkstra(u)
            self._previos.append(previo)
            for v in range(t):
                if u == v:
                    continue
                if math.isinf(dist[v]):
                    raise ValueError("Terminal %d inalcanzable desde %d" % (v, u))
                camino = self.camino(u, v, previo)
                self.D[u][v] = dist[v]
                self.R[u][v] = sum(self._riesgo_segmento(camino[k], camino[k + 1])
                                   for k in range(len(camino) - 1))
                self.E[u][v] = sum(self._energia_segmento(camino[k], camino[k + 1])
                                   for k in range(len(camino) - 1))

    def camino(self, u, v, previo=None):
        """Polilínea (lista de puntos) del arco u -> v."""
        previo = previo if previo is not None else self._previos[u]
        nodos = [v]
        while nodos[-1] != u:
            nodos.append(previo[nodos[-1]])
        return [self.nodos[i] for i in reversed(nodos)]

    def _riesgo_segmento(self, a, b):
        riesgo = self.riesgo_base * math.dist(a, b)
        for z in self.sensibles:
            riesgo += z["peso"] * geo.longitud_en_circulo(a, b, (z["x"], z["y"]), z["radio"])
        return riesgo

    def _energia_segmento(self, a, b):
        largo = math.dist(a, b)
        if largo < 1e-12:
            return 0.0
        rumbo = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
        coseno = rumbo[0] * self.viento[0] + rumbo[1] * self.viento[1]
        return self.consumo_km * largo * (1.0 - self.alfa * coseno)

    # ------------------------------------------------------------------
    # Batería
    # ------------------------------------------------------------------
    def _preparar_recarga(self):
        t = len(self.terminales)
        est = self.idx_estaciones
        # Energía mínima para llegar desde v a alguna estación.
        self.alcance = [min(self.E[v][s] for s in est) if v not in est else 0.0
                        for v in range(t)]
        self.alcance[0] = 0.0  # al hub solo se llega al final de la ruta
        # Para cada tramo, estaciones ordenadas por lo que alargan el recorrido.
        self.opciones = [[None] * t for _ in range(t)]
        for u in range(self.n + 1):
            for v in range(self.n + 1):
                if u != v:
                    self.opciones[u][v] = sorted(
                        est, key=lambda s: self.D[u][s] + self.D[s][v] - self.D[u][v])

    def necesidad(self, v, final):
        """Batería que debe quedar al llegar a v (0 si v es el hub final)."""
        return 0.0 if final else self.alcance[v]

    def tramo(self, u, v, bateria, final=False):
        """Aplica la política de recarga al tramo u -> v.

        Devuelve (distancia, riesgo, recargas, batería al llegar) o None si el
        tramo es imposible con esa batería.
        """
        reserva = self.necesidad(v, final)
        if bateria - self.E[u][v] >= reserva - 1e-9:
            return self.D[u][v], self.R[u][v], 0, bateria - self.E[u][v]
        for s in self.opciones[u][v]:
            if self.E[u][s] <= bateria + 1e-9 and self.capacidad - self.E[s][v] >= reserva - 1e-9:
                return (self.D[u][s] + self.D[s][v], self.R[u][s] + self.R[s][v], 1,
                        self.capacidad - self.E[s][v])
        return None

    def evaluar(self, ruta):
        """Objetivos (distancia, riesgo, recargas) de una ruta, o None si no es factible.

        ``ruta`` es una permutación de los destinos 1..n; el hub se añade al
        principio y al final.
        """
        bateria = self.capacidad
        d = r = 0.0
        k = 0
        actual = 0
        ultimo = len(ruta)
        for i, v in enumerate(ruta + [0]):
            res = self.tramo(actual, v, bateria, final=(i == ultimo))
            if res is None:
                return None
            d += res[0]
            r += res[1]
            k += res[2]
            bateria = res[3]
            actual = v
        return (d, r, k)

    def detalle(self, ruta):
        """Lista de paradas reales (con las estaciones de recarga) de una ruta."""
        paradas = [0]
        bateria = self.capacidad
        actual = 0
        ultimo = len(ruta)
        for i, v in enumerate(ruta + [0]):
            final = (i == ultimo)
            reserva = self.necesidad(v, final)
            if bateria - self.E[actual][v] < reserva - 1e-9:
                for s in self.opciones[actual][v]:
                    if (self.E[actual][s] <= bateria + 1e-9
                            and self.capacidad - self.E[s][v] >= reserva - 1e-9):
                        paradas.append(s)
                        bateria = self.capacidad - self.E[s][v]
                        break
            else:
                bateria -= self.E[actual][v]
            paradas.append(v)
            actual = v
        return paradas


def cargar(ruta_json):
    """Lee un archivo de instancia .json y devuelve el Mapa preprocesado."""
    with open(ruta_json, encoding="utf-8") as f:
        return Mapa(json.load(f))
