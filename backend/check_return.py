from collections import deque

from app import create_app
from app.services.road_network_service import get_traffic_network


def descendants(adjacency, start):
    """Nodos alcanzables desde ``start`` usando la lista de adyacencia."""

    reachable = set()
    pending = deque([start])

    while pending:
        current = pending.popleft()
        for edge in adjacency.get(current, []):
            neighbor = edge["destination"]
            if neighbor not in reachable:
                reachable.add(neighbor)
                pending.append(neighbor)

    return reachable


app = create_app()

graph_data = app.extensions["graph_data"]
road_data = app.extensions["road_data"]
traffic_network = get_traffic_network(road_data)
adjacency = traffic_network["adjacency"]

reverse_adjacency = {}
for origin, edges in adjacency.items():
    for edge in edges:
        reverse_adjacency.setdefault(edge["destination"], []).append({
            "destination": origin,
        })

establishments = graph_data["nodes"]

mapping = road_data["establishment_road_nodes"]

candidate = None

laboratories = [
    node_id
    for node_id, node in establishments.items()
    if node["tipo"] == "laboratorio_farmaceutico"
]

pharmacies = [
    node_id
    for node_id, node in establishments.items()
    if node["tipo"] == "farmacia_botica"
]

for laboratory_id in laboratories:

    laboratory_node = mapping[laboratory_id]

    # Nodos alcanzables desde el laboratorio.
    reachable_from_lab = (
        descendants(adjacency, laboratory_node)
        | {laboratory_node}
    )

    # Nodos desde los cuales se puede regresar al laboratorio.
    can_reach_lab = (
        descendants(reverse_adjacency, laboratory_node)
        | {laboratory_node}
    )

    for pharmacy_id in pharmacies:

        pharmacy_node = mapping[pharmacy_id]

        outbound_exists = (
            pharmacy_node in reachable_from_lab
        )

        return_exists = (
            pharmacy_node in can_reach_lab
        )

        if outbound_exists and return_exists:

            candidate = (
                laboratory_id,
                pharmacy_id
            )

            break

    if candidate:
        break


if candidate is None:

    print("No se encontró una combinación con ida y retorno.")

else:

    laboratory_id, pharmacy_id = candidate

    print("Combinación encontrada:")
    print("Laboratorio:", laboratory_id)
    print("Farmacia:", pharmacy_id)

    client = app.test_client()

    response = client.post(
        "/api/routes/compute",
        json={
            "origin_id": laboratory_id,
            "destination_id": pharmacy_id,
            "waypoint_ids": [],
            "algorithm": "astar",
            "include_return": True
        }
    )

    result = response.get_json()

    print("\nResultado de la API:")
    print("Código HTTP:", response.status_code)

    print(
        "Retorno disponible:",
        result["return_available"]
    )

    print(
        "Ruta de retorno:",
        result["return_route"]
    )