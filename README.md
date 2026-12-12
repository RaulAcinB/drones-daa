# Rutas multiobjetivo de drones en entornos urbanos

Actividad 2 de *Diseño Avanzado de Algoritmos* (UNIPRO, 2026-27). Autor: Raúl Acín Bordes.

Planifica el circuito de un dron que sale de un hub, visita todos los destinos una vez y vuelve. Minimiza a la vez la **distancia**, el **riesgo** sobre zonas sensibles y las **paradas de recarga**, sin cruzar las **zonas no-fly**. Se comparan tres enfoques:

| Carpeta | Enfoque | Idea |
|---|---|---|
| `exact_bb/` | Ramificación y poda multiobjetivo | Árbol de rutas en profundidad con cotas inferiores vectoriales; poda si el archivo de Pareto domina la cota |
| `geo_heuristic/` | Heurística geométrica | Grafo de visibilidad y pruebas de intersección de segmentos; rutas por barrido angular y vecino más próximo, mejoradas con 2-opt guiado por cruces |
| `metaheuristic/` | Recocido simulado multiobjetivo | Refina las rutas anteriores con varias sumas ponderadas y un archivo de Pareto acotado con la distancia de hacinamiento de NSGA-II |

## Requisitos
- Python 3.9 o superior. El núcleo solo usa la biblioteca estándar.
- matplotlib, solo para las gráficas: `python3 -m pip install matplotlib`.

## Uso (un solo comando)
```bash
python3 main.py                  # experimento completo: 4 instancias × 3 algoritmos × 5 repeticiones
python3 main.py --rapido         # comprobación rápida (1 repetición, límites cortos)
python3 main.py resolver datos/n15.json --algoritmo exact_bb --limite-bb 30
python3 main.py pruebas          # 19 pruebas unitarias
python3 main.py generar          # regenera las instancias (semillas fijas)
python3 main.py graficas         # gráficas a partir de resultados/
```
Opciones del experimento:
- `--repeticiones` (5 por defecto);
- `--limite-bb` (segundos por ejecución de la ramificación y poda; 10 por defecto);
- `--instancias` (archivos `.json`);
- `--salida` (carpeta de resultados).

## Dataset (`datos/`)
Cuatro instancias de 10 × 10 km con N = 10, 15, 20 y 25 destinos. Cada una tiene 3 o 4 zonas no-fly convexas, 4 o 5 estaciones de recarga, entre 5 y 8 zonas sensibles y viento. Formato JSON:

| Campo | Contenido |
|---|---|
| `hub`, `destinos`, `estaciones` | Coordenadas `[x, y]` en km |
| `zonas_no_fly` | Polígonos convexos (lista de vértices en sentido antihorario) |
| `zonas_sensibles` | Círculos `{x, y, radio, peso}`: el riesgo suma `peso` por km recorrido dentro |
| `riesgo_base` | Riesgo por km en cualquier punto |
| `viento` | `direccion_grados` (hacia dónde sopla) y `alfa`: la energía de un tramo es `consumo_km · km · (1 − alfa · cos(rumbo, viento))` |
| `bateria` | `capacidad` (100 %) y `consumo_km` (% de batería por km) |
| `margen_seguridad_km` | Distancia mínima a la que se rodean las zonas no-fly |

## Modelo
- Cada arco u → v entre terminales es el camino más corto que no cruza ninguna zona no-fly. Se obtiene con un grafo de visibilidad y Dijkstra.
- Cada arco lleva el vector de pesos ⟨distancia, riesgo, energía⟩. El grafo es dirigido, porque la energía depende del viento.
- **Política de recarga**, que forma parte de la evaluación: antes de cada tramo, si al llegar el dron no podría alcanzar ninguna estación, se desvía por la estación que menos alarga el tramo y recarga al 100 %.
- El generador ajusta el consumo para que cualquier orden de visita sea factible.

## Resultados (`resultados/`)
- `resultados.json`: frentes con sus rutas, tiempos y memoria de cada repetición, y datos del equipo.
- `resumen.csv`: una fila por instancia y algoritmo.
- `figuras/`: tiempo frente a N (escala logarítmica), hipervolumen, diversidad, frentes y mapa.

Las métricas de calidad se calculan con los objetivos normalizados con el ideal y el nadir de todos los frentes de la instancia:
- hipervolumen con punto de referencia (1,1; 1,1; 1,1);
- diversidad como distancia media entre soluciones.

## Estructura
```
main.py                 punto de entrada
nucleo/geometria.py     giros, intersección de segmentos, punto en polígono, envolvente convexa
nucleo/instancia.py     grafo de visibilidad, matrices de pesos y política de recarga
nucleo/pareto.py        dominancia, archivo de Pareto, hacinamiento, hipervolumen y diversidad
exact_bb/               ramificación y poda multiobjetivo
geo_heuristic/          heurística geométrica
metaheuristic/          recocido simulado multiobjetivo
experimentos/           generador de instancias, experimento y gráficas
tests/                  pruebas unitarias (unittest)
datos/                  instancias .json
```

## Referencias
- Material de la asignatura: temas 4 a 9 y vídeos de los temas 7 y 12.
- de Berg, M., Cheong, O., van Kreveld, M. y Overmars, M. (2008). *Computational Geometry: Algorithms and Applications* (3.ª ed.), cap. 15 (grafos de visibilidad). Springer.
- Zitzler, E. y Thiele, L. (1999). Multiobjective evolutionary algorithms: a comparative case study and the strength Pareto approach. *IEEE Transactions on Evolutionary Computation, 3*(4), 257–271 (hipervolumen).
- Deb, K., Pratap, A., Agarwal, S. y Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation, 6*(2), 182–197 (distancia de hacinamiento).
