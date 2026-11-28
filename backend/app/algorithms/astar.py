import heapq
import math
import time

from app.utils.geo import haversine_km


def a_star(
    origin_id: str,
    destination_id: str,
    adjacency: dict,
    coordinates: dict,
    heuristic_speed_kph: float = 60.0,
    weight_key: str = "time",
) -> dict:
    """Busca una ruta de menor costo usando costo acumulado + heurística admisible.

    ``weight_key`` define el objetivo de la búsqueda:
      - ``time``: minutos de circulación con tráfico (heurística en minutos).
      - ``distance``: kilómetros de vía (heurística en kilómetros).

    Se mantiene ``time`` como valor predeterminado para conservar compatibilidad
    con las pruebas unitarias y con llamadas directas al algoritmo.
    """
    if origin_id not in coordinates:
        raise ValueError(f"No existe el nodo de origen: {origin_id}")
    if destination_id not in coordinates:
        raise ValueError(f"No existe el nodo de destino: {destination_id}")
    if not math.isfinite(heuristic_speed_kph) or heuristic_speed_kph <= 0:
        raise ValueError("La velocidad de la heurística debe ser mayor que cero.")
    if weight_key not in ("time", "distance"):
        raise ValueError("weight_key debe ser 'time' o 'distance'.")

    started_at = time.perf_counter()

    if origin_id == destination_id:
        return {
            "path": [origin_id],
            "cost": 0.0,
            "objective": weight_key,
            "explored_nodes": 0,
            "evaluated_edges": 0,
            "execution_time_ms": 0.0,
        }

    destination = coordinates[destination_id]

    def heuristic(node_id: str) -> float:
        current = coordinates[node_id]
        distance_km = haversine_km(
            current["latitud"], current["longitud"],
            destination["latitud"], destination["longitud"]
        )
        if weight_key == "distance":
            # La distancia en línea recta nunca excede la distancia vial.
            return distance_km
        # La heurística se expresa en minutos, igual que el costo de las aristas.
        return distance_km / heuristic_speed_kph * 60.0

    frontier = [(heuristic(origin_id), 0.0, origin_id)]
    costs = {origin_id: 0.0}
    previous = {origin_id: None}
    explored = set()
    evaluated_edges = 0

    while frontier:
        _, current_cost, current_id = heapq.heappop(frontier)

        if current_cost > costs.get(current_id, math.inf):
            continue
        if current_id in explored:
            continue

        explored.add(current_id)

        if current_id == destination_id:
            path = []
            node_id = destination_id
            while node_id is not None:
                path.append(node_id)
                node_id = previous[node_id]
            path.reverse()
            return {
                "path": path,
                "cost": current_cost,
                "objective": weight_key,
                "explored_nodes": len(explored),
                "evaluated_edges": evaluated_edges,
                "execution_time_ms": round(
                    (time.perf_counter() - started_at) * 1000, 4
                ),
            }

        for edge in adjacency.get(current_id, []):
            evaluated_edges += 1
            neighbor_id = edge["destination"]
            edge_cost = edge.get(weight_key, edge.get("time", 0.0))
            new_cost = current_cost + edge_cost

            if new_cost < costs.get(neighbor_id, math.inf):
                costs[neighbor_id] = new_cost
                previous[neighbor_id] = current_id
                heapq.heappush(
                    frontier,
                    (new_cost + heuristic(neighbor_id), new_cost, neighbor_id)
                )

    raise ValueError(f"No se encontró una ruta entre {origin_id} y {destination_id}.")
