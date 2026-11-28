from app.algorithms.astar import a_star
from app.algorithms.dijkstra import dijkstra
from app.schemas.route_schema import RouteRequest
from app.services.road_network_service import (
    TRAFFIC_PROFILES,
    corridor_factor,
    get_traffic_network,
)
from app.services.route_service import calculate_route, summarize_comparison


def _flat_coordinates():
    return {
        node: {"latitud": 0.0, "longitud": 0.0}
        for node in ("A", "B", "C", "D")
    }


def _adjacency():
    """La ruta corta es lenta; la ruta larga es rápida."""
    return {
        "A": [
            {"destination": "B", "time": 10.0, "distance": 1.0},
            {"destination": "C", "time": 2.0, "distance": 5.0},
        ],
        "B": [{"destination": "D", "time": 1.0, "distance": 1.0}],
        "C": [{"destination": "D", "time": 1.0, "distance": 1.0}],
        "D": [],
    }


def test_algorithms_use_different_objectives():
    adjacency = _adjacency()
    coordinates = _flat_coordinates()

    fastest = a_star("A", "D", adjacency, coordinates, 1000.0, weight_key="time")
    shortest = dijkstra("A", "D", adjacency, weight_key="distance")

    assert fastest["path"] == ["A", "C", "D"]
    assert shortest["path"] == ["A", "B", "D"]
    assert fastest["objective"] == "time"
    assert shortest["objective"] == "distance"


def test_traffic_model_varies_by_road_and_profile():
    road_data = {
        "coordinates": {},
        "scenario_cache": {},
        "edge_catalog": [
            {
                "origin": 1, "destination": 2,
                "length_km": 1.0, "speed_kph": 50.0,
                "road_class": "primary", "road_name": "Avenida Javier Prado",
                "base_congestion_factor": 1.22,
                "corridor_factor": corridor_factor("Avenida Javier Prado"),
                "segment_factor": 1.05,
                "geometry_object": None,
            },
            {
                "origin": 2, "destination": 3,
                "length_km": 1.0, "speed_kph": 50.0,
                "road_class": "residential", "road_name": "Calle 2",
                "base_congestion_factor": 1.38,
                "corridor_factor": corridor_factor("Calle 2"),
                "segment_factor": 0.92,
                "geometry_object": None,
            },
        ],
    }

    peak = get_traffic_network(road_data, "moderado", "hora_punta")
    night = get_traffic_network(road_data, "moderado", "noche")

    assert corridor_factor("Avenida Javier Prado") > corridor_factor("Calle 2")
    assert TRAFFIC_PROFILES["hora_punta"]["multiplier"] > TRAFFIC_PROFILES["noche"]["multiplier"]
    assert peak["edge_by_pair"][(1, 2)]["time"] > night["edge_by_pair"][(1, 2)]["time"]
    assert peak["edge_by_pair"][(1, 2)]["time"] != peak["edge_by_pair"][(2, 3)]["time"]
    assert peak["traffic_profile"] == "hora_punta"


def _synthetic_route_data():
    coordinates = {
        node: {"latitud": -12.0 - node * 0.001, "longitud": -77.0}
        for node in (1, 2, 3)
    }
    edge_catalog = []
    pairs = [(1, 2), (2, 1), (2, 3), (3, 2)]
    for origin, destination in pairs:
        edge_catalog.append({
            "origin": origin,
            "destination": destination,
            "length_km": 1.0,
            "speed_kph": 40.0,
            "road_class": "primary",
            "road_name": "Avenida Prueba",
            "base_congestion_factor": 1.22,
            "corridor_factor": 1.0,
            "segment_factor": 1.0,
            "geometry_object": None,
        })
    road_data = {
        "coordinates": coordinates,
        "edge_catalog": edge_catalog,
        "scenario_cache": {},
        "establishment_road_nodes": {"L-1": 1, "F-1": 2, "F-2": 3},
        "snap_distances": {"L-1": 10.0, "F-1": 10.0, "F-2": 10.0},
    }
    nodes = {
        "L-1": {"tipo": "laboratorio_farmaceutico", "nombre": "Lab",
                "latitud": -12.001, "longitud": -77.0},
        "F-1": {"tipo": "farmacia_botica", "nombre": "Farmacia 1",
                "latitud": -12.002, "longitud": -77.0},
        "F-2": {"tipo": "farmacia_botica", "nombre": "Farmacia 2",
                "latitud": -12.003, "longitud": -77.0},
    }
    return {"nodes": nodes}, road_data


def test_return_time_is_exposed_as_outbound_metric():
    graph_data, road_data = _synthetic_route_data()

    result = calculate_route(
        origin_id="L-1",
        destination_id="F-1",
        waypoint_ids=[],
        algorithm="astar",
        include_return=True,
        graph_data=graph_data,
        road_data=road_data,
        traffic_scenario="moderado",
        traffic_profile="valle",
    )

    assert result["return_route"] is not None
    assert result["outbound"]["metrics"]["return_time_min"] == (
        result["return_route"]["metrics"]["time_min"]
    )


def test_comparison_summary_detects_distinct_routes():
    graph_data, road_data = _synthetic_route_data()

    astar = calculate_route(
        "L-1", "F-2", [], "astar", False,
        graph_data, road_data, "moderado", "valle"
    )
    dijkstra = calculate_route(
        "L-1", "F-2", [], "dijkstra", False,
        graph_data, road_data, "moderado", "valle"
    )
    summary = summarize_comparison(astar, dijkstra)

    assert summary["same_road_path"] in (True, False)
    assert summary["astar_objective"] != summary["dijkstra_objective"]
    assert "time_difference_min" in summary


def test_schema_accepts_and_validates_traffic_profile():
    base = {
        "origin_id": "L-1",
        "destination_id": "F-1",
        "traffic_profile": "hora_punta",
    }
    request = RouteRequest.from_dict(base)
    assert request.traffic_profile == "hora_punta"

    try:
        RouteRequest.from_dict({**base, "traffic_profile": "rush"})
    except ValueError as error:
        assert "traffic_profile" in str(error)
    else:
        raise AssertionError("Perfil de tráfico inválido debería fallar.")
