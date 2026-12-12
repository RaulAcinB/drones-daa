"""Gráficas de los resultados (necesita matplotlib).

    tiempo_vs_n.png    tiempo medio frente a N, en escala logarítmica
    hipervolumen.png   hipervolumen dominado por cada técnica
    diversidad.png     distancia media entre las soluciones del frente
    calidad.png        hipervolumen y diversidad juntos (para la memoria)
    frentes.png        frentes distancia-riesgo de cada instancia (relleno = menos recargas)
    mapa_<n>.png       mapa con zonas, estaciones y la ruta más corta encontrada

Todos los textos van a 11 puntos con la figura a su tamaño real (ancho
máximo 6,5 pulgadas), para que en la memoria se lean a 11 pt.
"""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from nucleo.instancia import cargar  # noqa: E402

ORDEN = ("exact_bb", "geo_heuristic", "metaheuristic")
ETIQUETAS = {"exact_bb": "Ramificación y poda", "geo_heuristic": "Heurística geométrica",
             "metaheuristic": "Recocido simulado"}
COLORES = {"exact_bb": "#2a6f97", "geo_heuristic": "#e07a1f", "metaheuristic": "#3a9d5d"}
MARCAS = {"exact_bb": "s", "geo_heuristic": "^", "metaheuristic": "o"}

plt.rcParams.update({"font.size": 11, "axes.titlesize": 11, "axes.labelsize": 11,
                     "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 11,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.03})


def _cargar(carpeta):
    with open(os.path.join(carpeta, "resultados.json"), encoding="utf-8") as f:
        return json.load(f)


def _leyenda_abajo(fig, ax, ncol=3, y=-0.02):
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=ncol,
               frameon=False, bbox_to_anchor=(0.5, y), handlelength=1.4, columnspacing=1.2)


def tiempo_vs_n(res, salida):
    fig, ax = plt.subplots(figsize=(6.5, 2.7))
    ns = [i["n"] for i in res["instancias"]]
    for alg in ORDEN:
        medias = [i["algoritmos"][alg]["tiempo_medio_s"] for i in res["instancias"]]
        desv = [i["algoritmos"][alg]["tiempo_desv_s"] for i in res["instancias"]]
        ax.errorbar(ns, medias, yerr=desv, marker=MARCAS[alg], color=COLORES[alg],
                    label=ETIQUETAS[alg], capsize=3)
        if alg == "exact_bb":
            for x, y, inst in zip(ns, medias, res["instancias"]):
                if not all(e.get("completo") for e in inst["algoritmos"][alg]["extra"]):
                    ax.plot(x, y, marker="s", markersize=11, markerfacecolor="white",
                            markeredgecolor=COLORES[alg], zorder=5)
    ax.axhline(res["limite_bb_s"], color="#888888", linestyle=":", linewidth=1)
    ax.text(ns[0] - 0.3, res["limite_bb_s"] * 2.0, "límite (%g s); cuadrado hueco: no terminó"
            % res["limite_bb_s"], color="#555555")
    ax.set_yscale("log")
    ax.set_ylim(top=res["limite_bb_s"] * 4)
    ax.set_xticks(ns)
    ax.set_xlabel("N (destinos)")
    ax.set_ylabel("Tiempo medio (s)")
    _leyenda_abajo(fig, ax, y=-0.06)
    fig.savefig(os.path.join(salida, "tiempo_vs_n.png"))
    plt.close(fig)


def _barras(ax, res, clave, desv_clave, ylabel):
    ns = [i["n"] for i in res["instancias"]]
    ancho = 0.26
    for k, alg in enumerate(ORDEN):
        vals = [i["algoritmos"][alg][clave] for i in res["instancias"]]
        err = [i["algoritmos"][alg][desv_clave] for i in res["instancias"]]
        xs = [j + (k - 1) * ancho for j in range(len(ns))]
        ax.bar(xs, vals, ancho, yerr=err, capsize=2, color=COLORES[alg], label=ETIQUETAS[alg])
    if clave == "hipervolumen":
        for j, inst in enumerate(res["instancias"]):
            v = inst["hv_referencia"]
            ax.plot([j - 1.6 * ancho, j + 1.6 * ancho], [v, v], color="#333333",
                    linestyle="--", linewidth=1)
        ax.plot([], [], color="#333333", linestyle="--", linewidth=1, label="Referencia")
    ax.set_xticks(range(len(ns)))
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_xlabel("N (destinos)")
    ax.set_ylabel(ylabel)


def calidad(res, salida):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.5, 2.7))
    _barras(a1, res, "hipervolumen", "hipervolumen_desv", "Hipervolumen")
    _barras(a2, res, "diversidad", "diversidad_desv", "Diversidad")
    fig.subplots_adjust(wspace=0.35)
    _leyenda_abajo(fig, a1, ncol=2, y=-0.04)
    fig.savefig(os.path.join(salida, "calidad.png"))
    plt.close(fig)
    for clave, desv, nombre, etiqueta in (
            ("hipervolumen", "hipervolumen_desv", "hipervolumen.png", "Hipervolumen"),
            ("diversidad", "diversidad_desv", "diversidad.png", "Diversidad (distancia media)")):
        fig, ax = plt.subplots(figsize=(6.5, 2.7))
        _barras(ax, res, clave, desv, etiqueta)
        _leyenda_abajo(fig, ax, ncol=2, y=-0.06)
        fig.savefig(os.path.join(salida, nombre))
        plt.close(fig)


def frentes(res, salida):
    insts = res["instancias"]
    filas = (len(insts) + 1) // 2
    fig, ejes = plt.subplots(filas, 2, figsize=(6.5, 2.25 * filas))
    ejes = ejes.ravel()
    for ax, inst in zip(ejes, insts):
        todos = [s["objetivos"] for alg in ORDEN for f in inst["algoritmos"][alg]["frentes"]
                 for s in f]
        kmin = min(p[2] for p in todos)
        for alg in ORDEN:
            pts = {}
            for frente in inst["algoritmos"][alg]["frentes"]:
                for s in frente:
                    pts[tuple(round(v, 6) for v in s["objetivos"])] = s["objetivos"]
            for p in pts.values():
                lleno = p[2] == kmin
                ax.scatter(p[0], p[1], s=26 if lleno else 16, marker=MARCAS[alg],
                           facecolors=COLORES[alg] if lleno else "none",
                           edgecolors=COLORES[alg], linewidths=0.9, alpha=0.85)
        ax.set_title("N = %d (relleno: %d recargas)" % (inst["n"], kmin))
        ax.set_xlabel("Distancia (km)")
        ax.set_ylabel("Riesgo")
    fig.tight_layout(h_pad=0.6, w_pad=1.0)
    manejadores = [plt.Line2D([], [], marker=MARCAS[a], color=COLORES[a], linestyle="")
                   for a in ORDEN]
    fig.legend(manejadores, [ETIQUETAS[a] for a in ORDEN], loc="upper center", ncol=3,
               frameon=False, bbox_to_anchor=(0.5, 0.0), handlelength=1.0)
    fig.savefig(os.path.join(salida, "frentes.png"))
    plt.close(fig)


def mapa(res, salida, nombre_inst):
    inst = next(i for i in res["instancias"] if i["nombre"] == nombre_inst)
    m = cargar(os.path.join(RAIZ, "datos", inst["archivo"]))
    sols = [s for alg in ORDEN for f in inst["algoritmos"][alg]["frentes"] for s in f]
    mejor = min(sols, key=lambda s: s["objetivos"][0])
    fig, ax = plt.subplots(figsize=(3.4, 3.4))
    for z in m.sensibles:
        ax.add_patch(plt.Circle((z["x"], z["y"]), z["radio"], color="#f2b8b5",
                                alpha=0.2 + 0.08 * z["peso"] / 6, linewidth=0))
    for poli in m.zonas:
        ax.fill([p[0] for p in poli], [p[1] for p in poli], color="#555555", alpha=0.8)
    paradas = m.detalle(mejor["ruta"])
    for a, b in zip(paradas, paradas[1:]):
        cam = m.camino(a, b)
        ax.plot([p[0] for p in cam], [p[1] for p in cam], color="#2a6f97", linewidth=1.2)
    ax.scatter([p[0] for p in m.destinos], [p[1] for p in m.destinos], s=12, color="#222222",
               zorder=3)
    ax.scatter([p[0] for p in m.estaciones], [p[1] for p in m.estaciones], s=45, marker="P",
               color="#3a9d5d", zorder=3)
    ax.scatter([m.hub[0]], [m.hub[1]], s=90, marker="*", color="#e07a1f", zorder=4)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_aspect("equal")
    ax.set_xticks([0, 5, 10])
    ax.set_yticks([0, 5, 10])
    ax.set_xlabel("km")
    fig.savefig(os.path.join(salida, "mapa_%s.png" % nombre_inst))
    plt.close(fig)


def dibujar(carpeta, salida):
    os.makedirs(salida, exist_ok=True)
    res = _cargar(carpeta)
    tiempo_vs_n(res, salida)
    calidad(res, salida)
    frentes(res, salida)
    nombres = [i["nombre"] for i in res["instancias"]]
    for nombre in ("n15", "n25"):
        if nombre in nombres:
            mapa(res, salida, nombre)
    print("Gráficas en", salida)


if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "resultados")
    dibujar(carpeta, os.path.join(carpeta, "figuras"))
