"""Grafo peatonal + matriz de tiempos de caminata (Dijkstra)."""
from __future__ import annotations

import math
from pathlib import Path

import networkx as nx
import osmnx as ox

from tools import reglas_guia as R

RAIZ = Path(__file__).resolve().parent.parent
GRAFO_PATH = RAIZ / "datos_mapa" / "grafo_centro_historico_walk.graphml"
VELOCIDAD_PLANA_KMH = R.VELOCIDAD_PLANA_KMH      # guía operativa, sección 2
VELOCIDAD_PENDIENTE_KMH = R.VELOCIDAD_PENDIENTE_KMH

# SUPUESTO: el grafo no trae altitud. Se marca como "pendiente" cada tramo cuyo punto medio
# cae en estos círculos aproximados (lat, lon, radio m) de las zonas que nombra la guía.
ZONAS_PENDIENTE = {
    "El Panecillo": (-0.2290, -78.5187, 500),
    "San Juan": (-0.2125, -78.5110, 400),
    "La Loma Grande": (-0.2255, -78.5085, 250),
    "El Itchimbía": (-0.2200, -78.5020, 400),
}

_CACHE: dict = {}


def _dist_m(lat1, lon1, lat2, lon2):
    return 6371000 * math.hypot(math.radians(lat2 - lat1),
                                math.radians(lon2 - lon1) * math.cos(math.radians(lat1)))


def cargar_grafo(movilidad_reducida: bool = False):
    """ox.load_graphml + atributo `tiempo_min` por tramo (plano 3,5 km/h, pendiente 2,5 km/h).
    movilidad_reducida=True quita La Ronda y las calles de San Juan (Recomendaciones, sección 6).
    Se guarda en caché: cargarlo toma ~1 s."""
    clave = "movilidad" if movilidad_reducida else "base"
    if clave in _CACHE:
        return _CACHE[clave]
    if "base" not in _CACHE:
        G = ox.load_graphml(GRAFO_PATH)
        v_plana = VELOCIDAD_PLANA_KMH * 1000 / 60
        v_pend = VELOCIDAD_PENDIENTE_KMH * 1000 / 60
        for u, v, k, d in G.edges(keys=True, data=True):
            lat = (G.nodes[u]["y"] + G.nodes[v]["y"]) / 2
            lon = (G.nodes[u]["x"] + G.nodes[v]["x"]) / 2
            d["pendiente"] = any(_dist_m(lat, lon, a, b) <= r for a, b, r in ZONAS_PENDIENTE.values())
            d["tiempo_min"] = d["length"] / (v_pend if d["pendiente"] else v_plana)
        _CACHE["base"] = G
    if movilidad_reducida:
        H = _CACHE["base"].copy()
        quitar = []
        for u, v, k, d in H.edges(keys=True, data=True):
            nombre = d.get("name", "")
            nombre = " ".join(nombre) if isinstance(nombre, list) else (nombre or "")
            n = nombre.lower()
            if any(c in n for c in R.CALLES_EVITAR_MOVILIDAD):
                quitar.append((u, v, k))
        H.remove_edges_from(quitar)
        _CACHE["movilidad"] = H
    return _CACHE[clave]


def nodos_cercanos(G, puntos: list[tuple[float, float]]) -> list:
    """Nodo del grafo más cercano a cada (lat, lon)."""
    return list(ox.distance.nearest_nodes(G, X=[p[1] for p in puntos], Y=[p[0] for p in puntos]))


def matriz_tiempos(G, puntos: list[tuple[float, float]]) -> list[list[float]]:
    """Nodo más cercano por punto + Dijkstra -> minutos a pie. matriz[i][j] = de i a j
    (math.inf si no hay camino)."""
    nodos = nodos_cercanos(G, puntos)
    matriz = []
    for n in nodos:
        dist = nx.single_source_dijkstra_path_length(G, n, weight="tiempo_min")
        matriz.append([dist.get(m, math.inf) for m in nodos])
    return matriz


def camino_coordenadas(G, a: tuple[float, float], b: tuple[float, float]) -> list[list[float]]:
    """Coordenadas [lat, lon] de la ruta a pie más rápida entre dos puntos."""
    na, nb = nodos_cercanos(G, [a, b])
    nodos = nx.shortest_path(G, na, nb, weight="tiempo_min")
    return [[round(G.nodes[n]["y"], 6), round(G.nodes[n]["x"], 6)] for n in nodos]
