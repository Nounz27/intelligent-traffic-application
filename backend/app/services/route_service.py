from app.algorithms.astar import a_star
from app.algorithms.dijkstra import dijkstra
from app.services.road_network_service import (
    DEFAULT_PROFILE,
    DEFAULT_SCENARIO,
    get_traffic_network,
)

SERVICE_TIME_PER_WAYPOINT_MIN = 1.0

# Cada algoritmo optimiza un objetivo distinto para que la comparación sea
# visible: A* busca el menor tiempo considerando tráfico por tramo y Dijkstra
# busca la menor distancia vial. Las métricas de ambos se calculan siempre
# sobre el mismo modelo de tráfico.
OBJECTIVES = {
    "astar": {
        "weight_key": "time",
        "id": "tiempo_con_trafico",
        "label": "A* · menor tiempo con tráfico por tramo",
    },
    "dijkstra": {
        "weight_key": "distance",
        "id": "distancia",
        "label": "Dijkstra · menor distancia vial",
    },
}


def validate_establishments(origin_id, destination_id, waypoint_ids, nodes):
    selected_ids = [origin_id, *waypoint_ids, destination_id]
    if len(selected_ids) != len(set(selected_ids)):
        raise ValueError("No puedes seleccionar el mismo establecimiento más de una vez.")
    for node_id in selected_ids:
        if node_id not in nodes:
            raise ValueError(f"No existe el establecimiento con ID {node_id}.")
    if nodes[origin_id]["tipo"] != "laboratorio_farmaceutico":
        raise ValueError("El origen debe ser un laboratorio farmacéutico.")
    for pharmacy_id in [*waypoint_ids, destination_id]:
        if nodes[pharmacy_id]["tipo"] != "farmacia_botica":
            raise ValueError(f"El establecimiento {pharmacy_id} debe ser una farmacia.")


def execute_road_algorithm(algorithm, origin_node, destination_node, road_data, traffic_network):
    if algorithm not in OBJECTIVES:
        raise ValueError("Algoritmo no soportado.")

    weight_key = OBJECTIVES[algorithm]["weight_key"]
    if algorithm == "astar":
        return a_star(
            origin_node,
            destination_node,
            traffic_network["adjacency"],
            road_data["coordinates"],
            traffic_network["max_speed_kph"],
            weight_key=weight_key,
        )
    return dijkstra(
        origin_node,
        destination_node,
        traffic_network["adjacency"],
        weight_key=weight_key,
    )


def _edge_geometry(edge, origin_id, destination_id, traffic_network):
    geometry = edge.get("geometry_object")
    if geometry is None:
        coordinates = traffic_network["coordinates"]
        start = coordinates[origin_id]
        end = coordinates[destination_id]
        return [[start["latitud"], start["longitud"]], [end["latitud"], end["longitud"]]]

    parts = geometry.geoms if geometry.geom_type == "MultiLineString" else [geometry]
    points = []
    for part in parts:
        points.extend([[float(lat), float(lon)] for lon, lat in part.coords])

    if not points:
        coordinates = traffic_network["coordinates"]
        start = coordinates[origin_id]
        end = coordinates[destination_id]
        return [[start["latitud"], start["longitud"]], [end["latitud"], end["longitud"]]]

    start = traffic_network["coordinates"][origin_id]
    distance_to_first = (points[0][0] - start["latitud"]) ** 2 + (points[0][1] - start["longitud"]) ** 2
    distance_to_last = (points[-1][0] - start["latitud"]) ** 2 + (points[-1][1] - start["longitud"]) ** 2
    if distance_to_last < distance_to_first:
        points.reverse()
    return points


def calculate_path_metrics(path, traffic_network):
    total_distance = 0.0
    road_time = 0.0
    traffic_segments = []
    geometry = []
    edge_by_pair = traffic_network["edge_by_pair"]

    for origin_id, destination_id in zip(path, path[1:]):
        edge = edge_by_pair.get((origin_id, destination_id))
        if edge is None:
            raise ValueError(f"No existe la arista dirigida {origin_id} -> {destination_id}.")

        total_distance += edge["distance"]
        road_time += edge["time"]
        edge_geometry = _edge_geometry(edge, origin_id, destination_id, traffic_network)
        if edge_geometry:
            if geometry and geometry[-1] == edge_geometry[0]:
                geometry.extend(edge_geometry[1:])
            else:
                geometry.extend(edge_geometry)

        traffic_segments.append({
            "coordinates": edge_geometry,
            "road_name": edge["road_name"],
            "road_class": edge["road_class"],
            "distance_km": round(edge["distance"], 4),
            "travel_time_min": round(edge["time"], 4),
            "speed_kph": round(edge["speed_kph"], 2),
            "effective_speed_kph": round(edge["effective_speed_kph"], 2),
            "congestion_factor": round(edge["congestion_factor"], 3),
            "congestion_level": edge["congestion_level"],
            "color": edge["congestion_color"],
        })

    return {
        "distance_km": round(total_distance, 3),
        "road_time_min": round(road_time, 3),
        "geometry": geometry,
        "traffic_segments": traffic_segments,
    }


def calculate_ordered_road_route(stop_ids, algorithm, establishments, road_data, traffic_network):
    complete_path = []
    total_explored = 0
    total_evaluated = 0
    total_execution_ms = 0.0

    for start_id, end_id in zip(stop_ids, stop_ids[1:]):
        start_node = road_data["establishment_road_nodes"][start_id]
        end_node = road_data["establishment_road_nodes"][end_id]
        segment = execute_road_algorithm(
            algorithm, start_node, end_node, road_data, traffic_network
        )
        segment_path = segment["path"]
        complete_path.extend(segment_path[1:] if complete_path else segment_path)
        total_explored += segment["explored_nodes"]
        total_evaluated += segment["evaluated_edges"]
        total_execution_ms += segment["execution_time_ms"]

    metrics = calculate_path_metrics(complete_path, traffic_network)
    service_stops = max(0, len(stop_ids) - 2)
    service_time = service_stops * SERVICE_TIME_PER_WAYPOINT_MIN
    total_time = metrics["road_time_min"] + service_time

    stops = []
    for index, stop_id in enumerate(stop_ids):
        establishment = establishments[stop_id]
        road_node = road_data["establishment_road_nodes"][stop_id]
        road_coordinate = road_data["coordinates"][road_node]
        role = (
            "origin" if index == 0
            else "destination" if index == len(stop_ids) - 1
            else "waypoint"
        )
        stops.append({
            "id": stop_id,
            "name": establishment["nombre"],
            "tipo": establishment["tipo"],
            "latitud": float(establishment["latitud"]),
            "longitud": float(establishment["longitud"]),
            "road_access": [road_coordinate["latitud"], road_coordinate["longitud"]],
            "snap_distance_m": road_data["snap_distances"][stop_id],
            "role": role,
            "service_time_min": SERVICE_TIME_PER_WAYPOINT_MIN if role == "waypoint" else 0.0,
        })

    levels = {"low": 0, "moderate": 0, "high": 0, "severe": 0}
    for item in metrics["traffic_segments"]:
        levels[item["congestion_level"]] += 1

    objective = OBJECTIVES[algorithm]
    return {
        "algorithm": algorithm,
        "algorithm_label": objective["label"],
        "objective": objective["id"],
        "path": stop_ids,
        "road_node_path": complete_path,
        "stops": stops,
        "geometry": metrics["geometry"],
        "traffic_segments": metrics["traffic_segments"],
        "traffic_scenario": traffic_network["scenario"],
        "traffic_scenario_label": traffic_network["scenario_label"],
        "traffic_profile": traffic_network["traffic_profile"],
        "traffic_profile_label": traffic_network["traffic_profile_label"],
        "metrics": {
            "distance_km": metrics["distance_km"],
            "road_time_min": metrics["road_time_min"],
            "service_time_min": round(service_time, 3),
            "time_min": round(total_time, 3),
            "service_stops": service_stops,
            "explored_nodes": total_explored,
            "evaluated_edges": total_evaluated,
            "execution_time_ms": round(total_execution_ms, 4),
            "road_edges": max(0, len(complete_path) - 1),
            "segments": len(stop_ids) - 1,
            "return_time_min": None,
            "return_distance_km": None,
        },
        "congestion_summary": levels,
    }


def calculate_route(
    origin_id,
    destination_id,
    waypoint_ids,
    algorithm,
    include_return,
    graph_data,
    road_data,
    traffic_scenario=DEFAULT_SCENARIO,
    traffic_profile=DEFAULT_PROFILE,
):
    validate_establishments(origin_id, destination_id, waypoint_ids, graph_data["nodes"])
    traffic_network = get_traffic_network(road_data, traffic_scenario, traffic_profile)

    outbound_stops = [origin_id, *waypoint_ids, destination_id]
    outbound = calculate_ordered_road_route(
        outbound_stops, algorithm, graph_data["nodes"], road_data, traffic_network
    )

    return_route = None
    return_available = None
    return_message = None
    if include_return:
        try:
            return_route = calculate_ordered_road_route(
                [destination_id, origin_id], algorithm,
                graph_data["nodes"], road_data, traffic_network
            )
            return_available = True
            return_message = "Ruta de retorno encontrada."
        except ValueError as error:
            return_available = False
            return_message = str(error)

    # El tiempo de retorno se publica como métrica del resumen de ida para que
    # el card 'Resumen de ruta' pueda mostrarlo sin una petición adicional.
    outbound["metrics"]["return_time_min"] = (
        return_route["metrics"]["time_min"] if return_route else None
    )
    outbound["metrics"]["return_distance_km"] = (
        return_route["metrics"]["distance_km"] if return_route else None
    )

    return {
        "outbound": outbound,
        "return_route": return_route,
        "return_available": return_available,
        "return_message": return_message,
        "traffic_scenario": traffic_scenario,
        "traffic_scenario_label": traffic_network["scenario_label"],
        "traffic_profile": traffic_profile,
        "traffic_profile_label": traffic_network["traffic_profile_label"],
    }


def _metric(result, key):
    if not result or not result.get("outbound"):
        return None
    return result["outbound"]["metrics"].get(key)


def summarize_comparison(astar_result, dijkstra_result):
    """Resume las diferencias entre A* y Dijkstra para la interfaz."""
    a_time = _metric(astar_result, "time_min")
    d_time = _metric(dijkstra_result, "time_min")
    a_distance = _metric(astar_result, "distance_km")
    d_distance = _metric(dijkstra_result, "distance_km")
    a_explored = _metric(astar_result, "explored_nodes")
    d_explored = _metric(dijkstra_result, "explored_nodes")

    a_path = astar_result.get("outbound", {}).get("road_node_path", [])
    d_path = dijkstra_result.get("outbound", {}).get("road_node_path", [])
    same_road_path = bool(a_path) and a_path == d_path

    def pick_smaller(first, second, first_name, second_name):
        if first is None or second is None or first == second:
            return None
        return first_name if first < second else second_name

    return {
        "same_road_path": same_road_path,
        "faster_algorithm": pick_smaller(a_time, d_time, "astar", "dijkstra"),
        "shorter_algorithm": pick_smaller(a_distance, d_distance, "astar", "dijkstra"),
        "time_difference_min": (
            round(abs(a_time - d_time), 3)
            if a_time is not None and d_time is not None else None
        ),
        "distance_difference_km": (
            round(abs(a_distance - d_distance), 3)
            if a_distance is not None and d_distance is not None else None
        ),
        "explored_difference": (
            abs(a_explored - d_explored)
            if a_explored is not None and d_explored is not None else None
        ),
        "astar_objective": OBJECTIVES["astar"]["label"],
        "dijkstra_objective": OBJECTIVES["dijkstra"]["label"],
    }
