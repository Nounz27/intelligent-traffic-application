# Backend - API de cálculo de rutas

Esta carpeta contiene el servicio Flask que calcula rutas sobre la red vial de Lima Metropolitana. Expone una API REST JSON para que el frontend pueda obtener establecimientos, calcular recorridos con A* o Dijkstra y comparar ambos algoritmos.

El backend carga los datos procesados al iniciar, construye una red vial dirigida con congestión estimada por tramo y devuelve distancias, tiempos, geometrías, métricas de ejecución y un resumen comparativo.

## Tecnologías y dependencias

Las dependencias están en `requirements.txt`:

- **Flask** para la API HTTP.
- **Flask-Cors** para permitir las peticiones del frontend Vue.
- **pandas** para leer los CSV procesados.
- **pytest** para las pruebas unitarias.

En tiempo de ejecución no se usan OSMnx, NetworkX ni Shapely. El backend carga un artefacto compacto (`red_vial_lima_compact.pkl.gz`) que se genera offline desde el GraphML con `backend/scripts/build_compact_graph.py`.

## Estructura del código

```text
backend/
├── app/
│   ├── __init__.py                 # create_app, CORS, carga de datos, health
│   ├── config.py                   # rutas de datos y configuración general
│   ├── api/
│   │   ├── establishments.py       # catálogo de establecimientos
│   │   └── routes.py               # cálculo y comparación de rutas
│   ├── schemas/
│   │   └── route_schema.py         # validación de la solicitud
│   ├── algorithms/
│   │   ├── astar.py                # búsqueda A*
│   │   └── dijkstra.py             # búsqueda Dijkstra
│   ├── services/
│   │   ├── data_service.py         # carga de CSV de establecimientos
│   │   ├── road_network_service.py # red vial, tráfico y convergencia
│   │   └── route_service.py        # orquestación de rutas y métricas
│   └── utils/
│       └── geo.py                  # distancia Haversine
├── tests/
├── scripts/
│   ├── build_compact_graph.py      # convierte el GraphML en el artefacto compacto
│   └── requirements-build.txt      # dependencias solo para esa conversión
├── run.py
└── requirements.txt
```

## Instalación y ejecución

Desde esta carpeta:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
python run.py
```

El servidor queda disponible en `http://127.0.0.1:5000`. `run.py` activa el modo debug, por lo que se reinicia automáticamente al cambiar el código.

### Regenerar la red vial compacta

El despliegue usa `data/processed/red_vial_lima_compact.pkl.gz`. Solo hace falta regenerarlo si cambia `data/processed/red_vial_lima.graphml`. Desde la raíz del repositorio:

```bash
pip install -r backend/scripts/requirements-build.txt
python backend/scripts/build_compact_graph.py
```

### Configuración

`app/config.py` define:

- `NODES_FILE` y `EDGES_FILE`: CSV de establecimientos y aristas modeladas.
- `ROAD_GRAPH_FILE`: artefacto compacto `red_vial_lima_compact.pkl.gz`.
- `ROAD_MAPPING_FILE`: correspondencia entre establecimientos y nodos viales.
- `FRONTEND_ORIGIN`: orígenes permitidos por CORS. Por defecto acepta `localhost:5173` y `127.0.0.1:5173`; puede sobrescribirse con la variable de entorno `FRONTEND_ORIGIN`.
- `HEURISTIC_SPEED_KPH`: velocidad optimista de 60 km/h usada por la heurística de A*.
- `DEFAULT_WEIGHT`: constante heredada (`tiempo_estimado_min`); actualmente no interviene en el cálculo de rutas sobre la red vial.

Todas las rutas de datos se resuelven respecto a `data/processed/` del proyecto. Si falta alguno de los archivos, `create_app()` falla al iniciar.

## Datos cargados al iniciar

`create_app()` prepara dos estructuras en `app.extensions`:

- **`graph_data`**: proviene de los CSV. Contiene información de establecimientos, coordenadas y un grafo abstracto usado principalmente por el catálogo y las pruebas de topología.
- **`road_data`**: proviene del artefacto compacto y del CSV de contraste vial. Contiene el grafo dirigido de Lima, coordenadas de nodos viales, catálogo de aristas con atributos de tráfico y el mapeo de cada establecimiento a su nodo vial cercano.

El GraphML original ocupa aproximadamente 197 MB y contiene más de 360 mil aristas dirigidas. Cargarlo con NetworkX exige más de 2.5 GB de RAM, por encima de lo disponible en un plan gratuito de Vercel. Por eso se usa `red_vial_lima_compact.pkl.gz` (~20 MB), que guarda solo los campos necesarios y se carga en unos 15 segundos con un pico de ~500 MB. `get_traffic_network()` mantiene en caché una sola combinación de escenario y franja horaria para no duplicar esa memoria; la comparación de algoritmos usa la misma combinación.

## Endpoints

| Método | Ruta | Descripción |
| --- | --- | --- |
| `GET` | `/api/health` | Estado del backend y conteo de nodos/aristas cargados |
| `GET` | `/api/establishments` | Lista de establecimientos; filtros `type` y `q` |
| `POST` | `/api/routes/compute` | Calcula una ruta con el algoritmo indicado |
| `POST` | `/api/routes/compare` | Calcula A* y Dijkstra y devuelve un resumen comparativo |

### Cuerpo de una solicitud de ruta

```json
{
  "origin_id": "L-001",
  "destination_id": "F-00100",
  "waypoint_ids": [],
  "algorithm": "astar",
  "include_return": true,
  "traffic_scenario": "moderado",
  "traffic_profile": "hora_punta"
}
```

| Campo | Valores | Descripción |
| --- | --- | --- |
| `origin_id` | ID `L-...` | Laboratorio de origen |
| `destination_id` | ID `F-...` | Farmacia o botica de destino |
| `waypoint_ids` | lista de IDs | Farmacias intermedias en orden |
| `algorithm` | `astar`, `dijkstra` | Algoritmo a ejecutar en `/compute` |
| `include_return` | boolean | Solicita calcular también el retorno |
| `traffic_scenario` | `fluido`, `moderado`, `alto` | Escenario general de congestión |
| `traffic_profile` | `hora_punta`, `valle`, `noche` | Franja horaria |

`RouteRequest.from_dict()` valida tipos, IDs no repetidos y valores permitidos. Las respuestas de error usan HTTP 400 con un campo `error`.

### Respuesta de `/routes/compute`

```json
{
  "outbound": { "...": "..." },
  "return_route": null,
  "return_available": null,
  "return_message": null,
  "traffic_scenario": "moderado",
  "traffic_scenario_label": "Moderado",
  "traffic_profile": "hora_punta",
  "traffic_profile_label": "Hora punta (7-9 / 17-20)"
}
```

Cada ruta contiene:

- `algorithm`, `algorithm_label` y `objective`.
- `path`: secuencia de IDs de establecimientos.
- `road_node_path`: secuencia de nodos viales.
- `stops`: detalles de origen, intermedios y destino, con su acceso vial.
- `geometry` y `traffic_segments`: geometría de la ruta y detalles por tramo.
- `congestion_summary`: conteo de tramos por nivel interno.
- `metrics`: métricas principales.

Métricas disponibles:

| Métrica | Descripción |
| --- | --- |
| `distance_km` | Distancia vial total |
| `road_time_min` | Tiempo de circulación |
| `service_time_min` | Tiempo de entregas en farmacias intermedias |
| `time_min` | Tiempo total estimado |
| `explored_nodes` | Nodos explorados por el algoritmo |
| `evaluated_edges` | Aristas evaluadas |
| `execution_time_ms` | Tiempo de cómputo |
| `road_edges` | Aristas viales recorridas |
| `segments` | Tramos entre establecimientos |
| `return_time_min` | Tiempo estimado de retorno, si se solicitó |
| `return_distance_km` | Distancia estimada de retorno, si se solicitó |

Cuando `include_return` es `true`, `outbound.metrics.return_time_min` se completa con el tiempo de la ruta inversa para que el frontend pueda mostrarlo sin otra petición.

### Respuesta de `/routes/compare`

```json
{
  "astar": { "...": "..." },
  "dijkstra": { "...": "..." },
  "summary": {
    "same_road_path": false,
    "faster_algorithm": "astar",
    "shorter_algorithm": "dijkstra",
    "time_difference_min": 10.093,
    "distance_difference_km": 3.925,
    "explored_difference": 13036,
    "astar_objective": "A* · menor tiempo con tráfico por tramo",
    "dijkstra_objective": "Dijkstra · menor distancia vial"
  }
}
```

`summary` permite explicar al usuario cuál ruta es más rápida, cuál es más corta, si difieren en nodos viales y cuánto difieren en exploración.

## Algoritmos

Ambos algoritmos usan una cola de prioridad (`heapq`) sobre la adyacencia de la red vial y devuelven ruta, costo, nodos explorados, aristas evaluadas y tiempo de ejecución.

- **A\*** (`algorithms/astar.py`): prioriza `costo acumulado + heurística`. La heurística es la distancia Haversine al destino convertida a minutos con una velocidad optimista de 60 km/h, por lo que es admisible. En la aplicación optimiza `time`, es decir, minutos con tráfico.
- **Dijkstra** (`algorithms/dijkstra.py`): prioriza solo el costo acumulado. En la aplicación optimiza `distance`, es decir, kilómetros de vía.

La diferencia de objetivos es intencional: la ruta más corta no siempre es la más rápida cuando se modela la congestión por avenida y tramo. Aun así, las métricas de tiempo de ambas rutas se calculan con el mismo modelo de tráfico.

Complejidad práctica: `O((V + E) log V)` con una cola binaria, donde `V` son nodos viales y `E` aristas dirigidas accesibles.

## Modelo de tráfico

`services/road_network_service.py` convierte cada arista vial en un costo de tiempo:

```text
factor = clase_vial × corredor × tramo × escenario × franja_horaria
velocidad_efectiva = velocidad_base / factor
tiempo_min = distancia_km / velocidad_efectiva × 60
```

El factor final se limita al rango `[0.60, 3.50]`.

- **Clase vial**: autopistas, vías expresas, avenidas primarias, secundarias, calles residenciales, etc.
- **Corredor**: factor adicional para avenidas y ejes saturados como Javier Prado, Latin America, Paseo de la República, Túpac Amaru, Universitaria, Circunvalación o Panamericana.
- **Tramo**: variación determinista por arista (hash estable) y ajuste por cantidad de carriles. El mismo tramo mantiene su condición entre solicitudes y entre algoritmos.
- **Escenario**: multiplicador general de la ciudad.
- **Franja horaria**: multiplicador por hora punta, valle o noche.

| Escenario | Multiplicador | Franja | Multiplicador |
| --- | --- | --- | --- |
| `fluido` | 0.95 | `hora_punta` | 1.25 |
| `moderado` | 1.15 | `valle` | 1.00 |
| `alto` | 1.40 | `noche` | 0.82 |

Los niveles internos de congestión son `low`, `moderate`, `high` y `severe`, con colores verde, amarillo, naranja y rojo. La leyenda del frontend muestra solo los tres primeros porque son los niveles habituales en los escenarios de la aplicación.

> El modelo es académico y determinista. No consulta tráfico en tiempo real.

## Pruebas

Desde esta carpeta, con el entorno virtual activado:

```bash
python -m pytest -q
```

Las pruebas cubren:

- ruta esperada y costo en A* y Dijkstra con grafos sintéticos;
- topología del dataset de establecimientos;
- direccionalidad de la ruta de retorno;
- objetivos distintos de A* y Dijkstra;
- variación de tráfico por corredor y franja;
- exposición de `return_time_min`;
- resumen de comparación y validación de `traffic_profile`.

## Notas operativas

- La carga del grafo vial es la parte más costosa del arranque; las peticiones posteriores reutilizan la red en memoria.
- Solo se mantiene en caché la combinación `(traffic_scenario, traffic_profile)` más reciente. Esto es suficiente porque `/routes/compare` calcula ambos algoritmos con la misma combinación.
- Para depurar rutas de retorno se incluye el script auxiliar `check_return.py`.
