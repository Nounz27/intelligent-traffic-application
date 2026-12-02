import gzip
import hashlib
import math
import pickle
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import pandas as pd


# Escenario general de circulación: modela qué tan cargada está la ciudad.
TRAFFIC_SCENARIOS = {
    "fluido": {"label": "Fluido", "multiplier": 0.95},
    "moderado": {"label": "Moderado", "multiplier": 1.15},
    "alto": {"label": "Alto", "multiplier": 1.40},
}

# Franja horaria: en Lima la congestión varía mucho entre hora punta,
# hora valle y noche. Se combina con el escenario general.
TRAFFIC_PROFILES = {
    "hora_punta": {"label": "Hora punta (7-9 / 17-20)", "multiplier": 1.25},
    "valle": {"label": "Hora valle", "multiplier": 1.0},
    "noche": {"label": "Noche", "multiplier": 0.82},
}

DEFAULT_SCENARIO = "moderado"
DEFAULT_PROFILE = "hora_punta"

# Factores de referencia por clase vial. Son supuestos del modelo académico,
# no mediciones de tráfico ni datos de congestión en tiempo real.
ROAD_CLASS_FACTORS = {
    "motorway": 1.08, "motorway_link": 1.12,
    "trunk": 1.14, "trunk_link": 1.18,
    "primary": 1.22, "primary_link": 1.25,
    "secondary": 1.28, "secondary_link": 1.30,
    "tertiary": 1.32, "tertiary_link": 1.35,
    "residential": 1.38, "living_street": 1.42,
    "unclassified": 1.35, "service": 1.30,
    "busway": 1.16,
}

# Corredores viales de Lima Metropolitana con congestión estructuralmente
# mayor. Se busca el nombre de la vía (sin tildes) y se aplica el factor
# más alto que coincida. No es tráfico en vivo.
CORRIDOR_FACTORS = (
    (("javier prado",), 1.24),
    (("latin america", "latinamerica"), 1.22),
    (("paseo de la republica",), 1.20),
    (("28 de julio",), 1.18),
    (("tupac amaru",), 1.18),
    (("universitaria",), 1.16),
    (("circunvalacion",), 1.20),
    (("jose carlos mariategui", "mariategui"), 1.16),
    (("panamericana",), 1.14),
    (("salaverry",), 1.14),
    (("la marina",), 1.13),
    (("angamos",), 1.14),
    (("primavera",), 1.13),
    (("benavides",), 1.12),
    (("brasil",), 1.12),
    (("venezuela",), 1.12),
    (("tacna",), 1.11),
    (("dos de mayo",), 1.11),
    (("gamarra",), 1.15),
    (("separadora industrial",), 1.12),
)


def _first_value(value, default=None):
    if isinstance(value, list):
        return value[0] if value else default
    return default if value is None else value


def _road_class(value):
    return str(_first_value(value, "unclassified"))


def _normalize_text(value):
    text = str(value or "").lower()
    text = "".join(
        char for char in unicodedata.normalize("NFD", text)
        if unicodedata.category(char) != "Mn"
    )
    return re.sub(r"\s+", " ", text).strip()


def corridor_factor(road_name):
    """Factor adicional para avenidas y corredores saturados de Lima."""
    normalized = _normalize_text(road_name)
    if not normalized:
        return 1.0

    factor = 1.0
    for keys, corridor_value in CORRIDOR_FACTORS:
        if any(key in normalized for key in keys):
            factor = max(factor, corridor_value)
    return factor


def _segment_variation(origin, destination, edge_key):
    """Variación determinista por tramo vial (0.88 a 1.12).

    Se usa un hash estable para que el mismo tramo tenga siempre la misma
    condición de tráfico entre solicitudes y entre algoritmos.
    """
    token = f"{origin}:{destination}:{edge_key}".encode("utf-8")
    digest = hashlib.blake2b(token, digest_size=8).digest()
    normalized = int.from_bytes(digest, "big") / (2 ** 64 - 1)
    return 0.88 + normalized * 0.24


def _lane_factor(lanes):
    """Vías con pocos carriles acumulan más tráfico."""
    text = str(_first_value(lanes, ""))
    match = re.search(r"\d+", text)
    if not match:
        return 1.04
    count = int(match.group())
    if count <= 1:
        return 1.10
    if count == 2:
        return 1.05
    if count >= 4:
        return 0.95
    return 1.0


def congestion_level(factor):
    if factor < 1.30:
        return "low", "#16A34A"
    if factor < 1.70:
        return "moderate", "#EAB308"
    if factor < 2.20:
        return "high", "#F97316"
    return "severe", "#DC2626"


def _load_compact_graph(graph_file: Path) -> dict:
    with gzip.open(graph_file, "rb") as source:
        payload = pickle.load(source)

    if (
        not isinstance(payload, dict)
        or payload.get("format") != "intelligent-traffic-compact-graph"
        or payload.get("version") != 1
    ):
        raise ValueError("El archivo de red vial no tiene el formato compacto esperado.")

    return payload


def load_road_network(graph_file: Path, mapping_file: Path, establishment_ids) -> dict:
    if not graph_file.exists():
        raise FileNotFoundError(f"No se encontró la red vial: {graph_file}")
    if not mapping_file.exists():
        raise FileNotFoundError(f"No se encontró el mapeo vial: {mapping_file}")

    compact = _load_compact_graph(graph_file)

    # El artefacto compacto guarda (id, longitud, latitud) por nodo.
    coordinates = {
        int(node_id): {
            "latitud": float(latitude),
            "longitud": float(longitude),
        }
        for node_id, longitude, latitude in compact["nodes"]
    }

    edge_catalog = []
    for raw_edge in compact["edges"]:
        (
            origin,
            destination,
            key,
            length_m,
            speed_kph,
            highway,
            name,
            lanes,
            geometry_points,
        ) = raw_edge

        try:
            length_m = float(length_m)
            speed_kph = float(speed_kph)
        except (TypeError, ValueError):
            continue

        if length_m <= 0 or speed_kph <= 0 or not math.isfinite(length_m + speed_kph):
            continue

        highway = _road_class(highway)
        road_name = _first_value(name, "Vía sin nombre")
        base_factor = ROAD_CLASS_FACTORS.get(highway, 1.35)
        corridor = corridor_factor(road_name)
        segment = (
            _segment_variation(int(origin), int(destination), key)
            * _lane_factor(lanes)
        )

        edge_catalog.append({
            "origin": int(origin),
            "destination": int(destination),
            "length_km": length_m / 1000.0,
            "speed_kph": speed_kph,
            "road_class": highway,
            "road_name": road_name,
            "base_congestion_factor": base_factor,
            "corridor_factor": corridor,
            "segment_factor": segment,
            "geometry_points": geometry_points or [],
        })

    mapping_df = pd.read_csv(mapping_file)
    required = {"id_nodo", "nodo_vial_cercano", "distancia_establecimiento_a_nodo_vial_m"}
    missing = required - set(mapping_df.columns)
    if missing:
        raise ValueError(f"Faltan columnas en el mapeo vial: {missing}")

    establishment_road_nodes = {}
    snap_distances = {}
    for row in mapping_df.to_dict(orient="records"):
        establishment_id = str(row["id_nodo"])
        road_node = int(row["nodo_vial_cercano"])
        if road_node not in coordinates:
            raise ValueError(f"El nodo vial {road_node} no existe.")
        establishment_road_nodes[establishment_id] = road_node
        snap_distances[establishment_id] = float(row["distancia_establecimiento_a_nodo_vial_m"])

    missing_establishments = set(establishment_ids) - set(establishment_road_nodes)
    if missing_establishments:
        raise ValueError("Hay establecimientos sin asociación vial.")

    return {
        "coordinates": coordinates,
        "edge_catalog": edge_catalog,
        "establishment_road_nodes": establishment_road_nodes,
        "snap_distances": snap_distances,
        "node_count": len(coordinates),
        "edge_count": len(compact["edges"]),
        "scenario_cache": {},
    }


def get_traffic_network(
    road_data: dict,
    scenario: str = DEFAULT_SCENARIO,
    traffic_profile: str = DEFAULT_PROFILE,
) -> dict:
    """Construye (o recupera de caché) la red con tiempos por tramo vial."""
    if scenario not in TRAFFIC_SCENARIOS:
        raise ValueError("El escenario de tráfico debe ser fluido, moderado o alto.")
    if traffic_profile not in TRAFFIC_PROFILES:
        raise ValueError("La franja horaria debe ser hora_punta, valle o noche.")

    cache_key = (scenario, traffic_profile)
    if cache_key in road_data["scenario_cache"]:
        return road_data["scenario_cache"][cache_key]

    # Mantener en memoria una sola combinación para no duplicar cientos de
    # miles de aristas. La comparación de algoritmos usa la misma combinación.
    road_data["scenario_cache"].clear()

    multiplier = (
        TRAFFIC_SCENARIOS[scenario]["multiplier"]
        * TRAFFIC_PROFILES[traffic_profile]["multiplier"]
    )
    best_edges = {}
    for raw in road_data["edge_catalog"]:
        factor = (
            raw["base_congestion_factor"]
            * raw["corridor_factor"]
            * raw["segment_factor"]
            * multiplier
        )
        factor = min(max(factor, 0.60), 3.50)
        effective_speed = raw["speed_kph"] / factor
        travel_time_min = raw["length_km"] / effective_speed * 60.0
        level, color = congestion_level(factor)
        edge = {
            "time": travel_time_min,
            "distance": raw["length_km"],
            "congestion_factor": factor,
            "congestion_level": level,
            "congestion_color": color,
            "speed_kph": raw["speed_kph"],
            "effective_speed_kph": effective_speed,
            "road_class": raw["road_class"],
            "road_name": raw["road_name"],
            "geometry_points": raw["geometry_points"],
        }
        pair = (raw["origin"], raw["destination"])
        if pair not in best_edges or travel_time_min < best_edges[pair]["time"]:
            best_edges[pair] = edge

    adjacency = defaultdict(list)
    for (origin, destination), edge in best_edges.items():
        adjacency[origin].append({
            "destination": destination,
            "time": edge["time"],
            "distance": edge["distance"],
        })

    max_effective_speed = max(
        edge["effective_speed_kph"] for edge in best_edges.values()
    )
    scenario_data = {
        "adjacency": dict(adjacency),
        "edge_by_pair": best_edges,
        "coordinates": road_data["coordinates"],
        "max_speed_kph": max_effective_speed,
        "scenario": scenario,
        "scenario_label": TRAFFIC_SCENARIOS[scenario]["label"],
        "traffic_profile": traffic_profile,
        "traffic_profile_label": TRAFFIC_PROFILES[traffic_profile]["label"],
        "traffic_multiplier": multiplier,
    }
    road_data["scenario_cache"][cache_key] = scenario_data
    return scenario_data


def get_traffic_options() -> dict:
    """Opciones válidas para los selectores de tráfico del frontend."""
    return {
        "scenarios": [
            {"id": key, "label": value["label"]}
            for key, value in TRAFFIC_SCENARIOS.items()
        ],
        "profiles": [
            {"id": key, "label": value["label"]}
            for key, value in TRAFFIC_PROFILES.items()
        ],
    }
