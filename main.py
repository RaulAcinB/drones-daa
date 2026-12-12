"""Punto de entrada único del proyecto.

    python3 main.py                      experimento completo (las 4 instancias de datos/)
    python3 main.py --rapido             comprobación rápida (1 repetición, límites cortos)
    python3 main.py resolver datos/n10.json --algoritmo exact_bb
    python3 main.py generar              regenera las instancias de datos/
    python3 main.py graficas             gráficas a partir de resultados/ (necesita matplotlib)
    python3 main.py pruebas              pruebas unitarias

Solo usa la biblioteca estándar de Python (3.9 o superior), salvo las
gráficas, que necesitan matplotlib.
"""

import argparse
import glob
import os
import sys
import time
import unittest

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)


def _instancias(rutas):
    if rutas:
        return rutas
    return sorted(glob.glob(os.path.join(RAIZ, "datos", "n*.json")),
                  key=lambda r: int(os.path.basename(r)[1:-5]))


def cmd_experimento(args):
    from experimentos import ejecutar
    reps = 1 if args.rapido else args.repeticiones
    limite = 2.0 if args.rapido else args.limite_bb
    salida = args.salida or os.path.join(RAIZ, "resultados_rapido" if args.rapido else "resultados")
    inicio = time.perf_counter()
    print("Experimento: %d repeticiones, límite de ramificación y poda %.0f s" % (reps, limite))
    ejecutar.ejecutar(_instancias(args.instancias), salida, repeticiones=reps, limite_bb=limite)
    print("Resultados en %s (%.0f s en total)" % (salida, time.perf_counter() - inicio))
    import importlib.util
    if importlib.util.find_spec("matplotlib") is None:
        print("matplotlib no está instalado: instálalo y ejecuta «python3 main.py graficas».")
        return
    from experimentos import graficas
    graficas.dibujar(salida, os.path.join(salida, "figuras"))


def cmd_resolver(args):
    from experimentos.ejecutar import ejecutar_algoritmo
    from nucleo.instancia import cargar
    mapa = cargar(args.instancia)
    t0 = time.perf_counter()
    archivo, extra = ejecutar_algoritmo(args.algoritmo, mapa, args.semilla, args.limite_bb)
    print("%s con %s: %d soluciones en %.3f s %s" % (
        mapa.nombre, args.algoritmo, len(archivo), time.perf_counter() - t0, extra or ""))
    print("%10s %10s %8s  ruta (0 = hub; las estaciones de recarga van entre corchetes)"
          % ("distancia", "riesgo", "recargas"))
    for obj, ruta in archivo.soluciones():
        paradas = mapa.detalle(ruta)
        texto = " ".join("[%d]" % p if p in mapa.idx_estaciones else str(p) for p in paradas)
        print("%10.2f %10.2f %8d  %s" % (obj[0], obj[1], obj[2], texto))


def cmd_generar(_args):
    from experimentos import generar_instancias
    generar_instancias.main(os.path.join(RAIZ, "datos"))


def cmd_graficas(args):
    from experimentos import graficas
    salida = args.salida or os.path.join(RAIZ, "resultados")
    graficas.dibujar(salida, os.path.join(salida, "figuras"))


def cmd_pruebas(_args):
    suite = unittest.defaultTestLoader.discover(os.path.join(RAIZ, "tests"), top_level_dir=RAIZ)
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)


def main():
    p = argparse.ArgumentParser(description="Rutas multiobjetivo de drones (DAA, Actividad 2)")
    p.add_argument("--repeticiones", type=int, default=5)
    p.add_argument("--limite-bb", type=float, default=10.0,
                   help="segundos máximos de la ramificación y poda por ejecución")
    p.add_argument("--rapido", action="store_true", help="1 repetición y límites cortos")
    p.add_argument("--salida", help="carpeta de resultados")
    p.add_argument("--instancias", nargs="*", help="archivos .json (por defecto, datos/n*.json)")
    sub = p.add_subparsers(dest="orden")
    r = sub.add_parser("resolver", help="resuelve una instancia con un algoritmo")
    r.add_argument("instancia")
    r.add_argument("--algoritmo", default="geo_heuristic",
                   choices=["exact_bb", "geo_heuristic", "metaheuristic"])
    r.add_argument("--semilla", type=int, default=1)
    r.add_argument("--limite-bb", type=float, default=10.0)
    sub.add_parser("generar", help="regenera las instancias de datos/")
    g = sub.add_parser("graficas", help="dibuja las gráficas de una carpeta de resultados")
    g.add_argument("--salida")
    sub.add_parser("pruebas", help="ejecuta las pruebas unitarias")
    args = p.parse_args()
    acciones = {"resolver": cmd_resolver, "generar": cmd_generar,
                "graficas": cmd_graficas, "pruebas": cmd_pruebas}
    acciones.get(args.orden, cmd_experimento)(args)


if __name__ == "__main__":
    main()
