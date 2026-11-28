from flask import Blueprint, current_app, jsonify, request

from app.schemas.route_schema import RouteRequest
from app.services.route_service import calculate_route, summarize_comparison

routes_bp = Blueprint(
    "routes",
    __name__,
    url_prefix="/api/routes"
)


def get_route_request():
    """Obtiene y valida los datos JSON de una solicitud."""

    data = request.get_json(silent=True)

    if data is None:
        raise ValueError("Debes enviar un cuerpo JSON válido.")

    return RouteRequest.from_dict(data)


def calculate_for_algorithm(route_request, algorithm: str):
    """Ejecuta el cálculo con un algoritmo específico."""

    graph_data = current_app.extensions["graph_data"]
    road_data = current_app.extensions["road_data"]

    return calculate_route(
        origin_id=route_request.origin_id,
        destination_id=route_request.destination_id,
        waypoint_ids=route_request.waypoint_ids,
        algorithm=algorithm,
        include_return=route_request.include_return,
        graph_data=graph_data,
        road_data=road_data,
        traffic_scenario=route_request.traffic_scenario,
        traffic_profile=route_request.traffic_profile,
    )


@routes_bp.post("/compute")
def compute_route():
    """Calcula una ruta con el algoritmo seleccionado."""

    try:
        route_request = get_route_request()

        result = calculate_for_algorithm(
            route_request,
            route_request.algorithm
        )

        return jsonify(result), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400


@routes_bp.post("/compare")
def compare_routes():
    """Compara A* y Dijkstra para la misma solicitud."""

    try:
        route_request = get_route_request()

        astar_result = calculate_for_algorithm(
            route_request,
            "astar"
        )

        dijkstra_result = calculate_for_algorithm(
            route_request,
            "dijkstra"
        )

        return jsonify({
            "astar": astar_result,
            "dijkstra": dijkstra_result,
            "summary": summarize_comparison(astar_result, dijkstra_result),
        }), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400
