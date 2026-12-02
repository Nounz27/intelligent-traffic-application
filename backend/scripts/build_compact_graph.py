"""Genera el artefacto compacto que usa el backend en tiempo de ejecución.

El GraphML original es útil para regenerar los datos, pero NetworkX necesita
mucha memoria para convertirlo en objetos Python. Este script extrae solo los
campos que consume la API y guarda el resultado comprimido con gzip.

Uso, desde la raíz del repositorio:

    python backend/scripts/build_compact_graph.py
"""

from __future__ import annotations

import gzip
import pickle
from pathlib import Path

import networkx as nx
from shapely import wkt


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
SOURCE_FILE = DATA_DIR / "red_vial_lima.graphml"
TARGET_FILE = DATA_DIR / "red_vial_lima_compact.pkl.gz"

FORMAT_NAME = "intelligent-traffic-compact-graph"
FORMAT_VERSION = 1


def _edge_key(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return str(value)


def _geometry_points(value) -> list[tuple[float, float]]:
    if not value:
        return []

    geometry = wkt.loads(value) if isinstance(value, str) else value
    if geometry.is_empty:
        return []

    parts = geometry.geoms if geometry.geom_type == "MultiLineString" else [geometry]
    points: list[tuple[float, float]] = []
    for part in parts:
        points.extend(
            (round(float(lat), 6), round(float(lon), 6))
            for lon, lat in part.coords
        )
    return points


def build_compact_graph() -> None:
    if not SOURCE_FILE.exists():
        raise SystemExit(f"No se encontró el GraphML: {SOURCE_FILE}")

    print(f"Leyendo {SOURCE_FILE.name}...")
    graph = nx.read_graphml(SOURCE_FILE)
    if not graph.is_directed():
        raise SystemExit("La red vial debe ser dirigida.")

    nodes = [
        (
            int(node_id),
            round(float(data["x"]), 6),
            round(float(data["y"]), 6),
        )
        for node_id, data in graph.nodes(data=True)
    ]

    edges = []
    for origin, destination, key, data in graph.edges(keys=True, data=True):
        edges.append(
            (
                int(origin),
                int(destination),
                _edge_key(key),
                data.get("length", ""),
                data.get("speed_kph", ""),
                data.get("highway", ""),
                data.get("name", ""),
                data.get("lanes", ""),
                _geometry_points(data.get("geometry")),
            )
        )

    payload = {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "nodes": nodes,
        "edges": edges,
    }

    TARGET_FILE.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(TARGET_FILE, "wb", compresslevel=6) as destination:
        pickle.dump(payload, destination, protocol=pickle.HIGHEST_PROTOCOL)

    size_mb = TARGET_FILE.stat().st_size / 1024 / 1024
    print(
        f"Listo: {TARGET_FILE.relative_to(ROOT)} "
        f"({len(nodes):,} nodos, {len(edges):,} aristas, {size_mb:.1f} MB)"
    )


if __name__ == "__main__":
    build_compact_graph()
