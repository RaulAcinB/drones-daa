"""Experimentos: tiempo, memoria pico y calidad del frente de los tres algoritmos.

Para cada instancia y cada algoritmo:
* tiempo medio y desviación de ``repeticiones`` ejecuciones (reloj de pared,
  ``time.perf_counter``);
* memoria pico de una ejecución aparte con ``tracemalloc`` (memoria de los
  objetos de Python que crea el algoritmo; el mapa ya está cargado);
* frente de Pareto en (distancia, riesgo, recargas) de cada ejecución.

Calidad del frente, por instancia: se juntan todos los frentes obtenidos (de
todos los algoritmos y repeticiones) para fijar el punto ideal y el nadir, se
normalizan los objetivos a [0, 1] y se calculan
* el hipervolumen con punto de referencia (1,1; 1,1; 1,1);
* la diversidad (distancia media entre soluciones del frente normalizado);
* cuántas soluciones de cada frente están en el frente de referencia (los no
  dominados de la unión).
"""

import json
import os
import platform
import statistics
import time
import tracemalloc

from exact_bb import ramificacion_poda
from geo_heuristic import geometrico
from metaheuristic import recocido
from nucleo.instancia import cargar
from nucleo.pareto import diversidad, hipervolumen_3d, no_dominados, normalizar

REFERENCIA = (1.1, 1.1, 1.1)
ORDEN = ("exact_bb", "geo_heuristic", "metaheuristic")


def ejecutar_algoritmo(nombre, mapa, repeticion, limite_bb):
    """Lanza un algoritmo y devuelve (archivo, estadísticas extra)."""
    if nombre == "exact_bb":
        return ramificacion_poda.resolver(mapa, limite_s=limite_bb)
    if nombre == "geo_heuristic":
        return geometrico.resolver(mapa), {}
    if nombre == "metaheuristic":
        return recocido.resolver(mapa, semilla=repeticion), {}
    raise ValueError(nombre)


def equipo():
    """Datos de la máquina, para la memoria."""
    return {"sistema": platform.platform(), "maquina": platform.machine(),
            "procesador": platform.processor(), "python": platform.python_version(),
            "nucleos": os.cpu_count(), "fecha": time.strftime("%Y-%m-%d %H:%M")}


def media_y_desviacion(valores):
    if len(valores) == 1:
        return valores[0], 0.0
    return statistics.mean(valores), statistics.stdev(valores)


def ejecutar(instancias, salida, repeticiones=5, limite_bb=10.0, informar=print):
    """Ejecuta el experimento completo y escribe resultados.json y resumen.csv."""
    os.makedirs(salida, exist_ok=True)
    resultados = {"equipo": equipo(), "repeticiones": repeticiones,
                  "limite_bb_s": limite_bb, "instancias": []}
    for ruta_json in instancias:
        t0 = time.perf_counter()
        mapa = cargar(ruta_json)
        carga = time.perf_counter() - t0
        informar("== %s: %d destinos, %d zonas no-fly, %d estaciones (preproceso %.3f s)"
                 % (mapa.nombre, mapa.n, len(mapa.zonas), len(mapa.idx_estaciones), carga))
        inst = {"nombre": mapa.nombre, "archivo": os.path.basename(ruta_json), "n": mapa.n,
                "preproceso_s": carga, "nodos_visibilidad": len(mapa.nodos),
                "aristas_visibilidad": mapa.aristas_visibles, "algoritmos": {}}
        for nombre in ORDEN:
            tiempos, frentes, extras = [], [], []
            for rep in range(1, repeticiones + 1):
                t0 = time.perf_counter()
                archivo, extra = ejecutar_algoritmo(nombre, mapa, rep, limite_bb)
                tiempos.append(time.perf_counter() - t0)
                frentes.append([{"objetivos": list(o), "ruta": r} for o, r in archivo.soluciones()])
                extras.append(extra)
            tracemalloc.start()
            ejecutar_algoritmo(nombre, mapa, 1, limite_bb)
            _, pico = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            media, desv = media_y_desviacion(tiempos)
            inst["algoritmos"][nombre] = {"tiempos_s": tiempos, "tiempo_medio_s": media,
                                          "tiempo_desv_s": desv, "memoria_pico_kb": pico / 1024,
                                          "frentes": frentes, "extra": extras}
            informar("   %-14s %8.3f s (+- %.3f)  %8.1f kB  |frente| %s"
                     % (nombre, media, desv, pico / 1024, [len(f) for f in frentes]))
        _calidad(inst)
        resultados["instancias"].append(inst)
    with open(os.path.join(salida, "resultados.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=1)
    _resumen_csv(resultados, os.path.join(salida, "resumen.csv"))
    return resultados


def _calidad(inst):
    todos = [tuple(s["objetivos"]) for alg in inst["algoritmos"].values()
             for frente in alg["frentes"] for s in frente]
    ideal = [min(p[k] for p in todos) for k in range(3)]
    nadir = [max(p[k] for p in todos) for k in range(3)]
    referencia = set(tuple(round(v, 9) for v in p) for p in no_dominados(todos))
    inst["ideal"], inst["nadir"] = ideal, nadir
    inst["frente_referencia"] = len(referencia)
    inst["hv_referencia"] = hipervolumen_3d(
        normalizar([p for p in todos if tuple(round(v, 9) for v in p) in referencia], ideal, nadir),
        REFERENCIA)
    for alg in inst["algoritmos"].values():
        hvs, divs, tams, aportes = [], [], [], []
        for frente in alg["frentes"]:
            pts = [tuple(s["objetivos"]) for s in frente]
            norm = normalizar(pts, ideal, nadir)
            hvs.append(hipervolumen_3d(norm, REFERENCIA))
            divs.append(diversidad(norm))
            tams.append(len(pts))
            aportes.append(sum(tuple(round(v, 9) for v in p) in referencia for p in pts))
        alg["hipervolumen"], alg["hipervolumen_desv"] = media_y_desviacion(hvs)
        alg["diversidad"], alg["diversidad_desv"] = media_y_desviacion(divs)
        alg["tam_frente"] = statistics.mean(tams)
        alg["en_referencia"] = statistics.mean(aportes)
        alg["hipervolumenes"] = hvs


def _resumen_csv(resultados, ruta):
    columnas = ["instancia", "n", "algoritmo", "tiempo_medio_s", "tiempo_desv_s",
                "memoria_pico_kb", "tam_frente", "en_referencia", "hipervolumen",
                "hipervolumen_desv", "diversidad", "diversidad_desv", "bb_completo"]
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(",".join(columnas) + "\n")
        for inst in resultados["instancias"]:
            for nombre in ORDEN:
                a = inst["algoritmos"][nombre]
                completo = ""
                if nombre == "exact_bb":
                    completo = str(all(e.get("completo", False) for e in a["extra"]))
                fila = [inst["nombre"], inst["n"], nombre, "%.6f" % a["tiempo_medio_s"],
                        "%.6f" % a["tiempo_desv_s"], "%.1f" % a["memoria_pico_kb"],
                        "%.1f" % a["tam_frente"], "%.1f" % a["en_referencia"],
                        "%.4f" % a["hipervolumen"], "%.4f" % a["hipervolumen_desv"],
                        "%.4f" % a["diversidad"], "%.4f" % a["diversidad_desv"], completo]
                f.write(",".join(str(x) for x in fila) + "\n")
