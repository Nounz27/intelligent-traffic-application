import heapq
import math
import time


def dijkstra(
    origin_id: str,
    destination_id: str,
    adjacency: dict,
    weight_key: str = "time",
) -> dict:
    """Busca la ruta de menor costo acumulado sin usar heurística.

    ``weight_key`` permite comparar objetivos distintos:
      - ``time``: minutos de circulación (valor predeterminado).
      - ``distance``: kilómetros de vía, sin considerar la congestión.
    """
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

    frontier = [(0.0, origin_id)]
    costs = {origin_id: 0.0}
    previous = {}
    explored = set()
    evaluated_edges = 0

    while frontier:
        current_cost, current_id = heapq.heappop(frontier)

        if current_cost > costs.get(current_id, math.inf):
            continue
        if current_id in explored:
            continue

        explored.add(current_id)

        if current_id == destination_id:
            path = []
            node_id = destination_id
            while node_id != origin_id:
                path.append(node_id)
                node_id = previous[node_id]
            path.append(origin_id)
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
                heapq.heappush(frontier, (new_cost, neighbor_id))

    raise ValueError(f"No se encontró una ruta entre {origin_id} y {destination_id}.")
