# Data - Establecimientos y Red Vial

Esta carpeta contiene los datos procesados que consume el backend. La aplicación no descarga ni genera información en tiempo de ejecución: al iniciar Flask, `app/config.py` apunta a estos archivos y `create_app()` los carga en memoria.

Todos los archivos están en `data/processed/`.

## Archivos disponibles

| Archivo | Registros | Tamaño aprox. | Función principal |
| --- | --- | --- | --- |
| `nodos_establecimientos_lima.csv` | 1,480 | 0.34 MB | Catálogo de laboratorios y farmacias |
| `aristas_rutas_modeladas.csv` | 9,618 | 1.23 MB | Grafo abstracto de establecimientos con distancias y tiempos modelados |
| `establecimientos_contraste_vial.csv` | 1,480 | 0.37 MB | Asocia cada establecimiento con un nodo de la red vial OSM |
| `red_vial_lima.graphml` | 137,902 nodos / 360,846 aristas | 196.75 MB | Fuente original de la red vial; no se carga en el despliegue |
| `red_vial_lima_compact.pkl.gz` | 137,902 nodos / 360,846 aristas | 20.2 MB | Artefacto que carga el backend para calcular las rutas |

## Relación entre los archivos

```text
Establecimiento (L-... / F-...)
        │
        │  establecimientos_contraste_vial.csv
        ▼
Nodo vial OSM (ID numérico)
        │
        │  red_vial_lima.graphml
        ▼
Ruta por avenidas y calles de Lima
```

`nodos_establecimientos_lima.csv` describe los puntos de interés. `establecimientos_contraste_vial.csv` indica a qué nodo vial cercano pertenece cada punto. `red_vial_lima.graphml` aporta las calles, avenidas y vías expresas por las que realmente se calcula el recorrido; `red_vial_lima_compact.pkl.gz` contiene esa misma red en el formato compacto que carga el backend.

`aristas_rutas_modeladas.csv` conserva un modelo más simple entre establecimientos. El backend lo carga para el grafo abstracto, el catálogo y pruebas de topología, pero el cálculo principal de rutas usa la red vial compacta.

## 1. nodos_establecimientos_lima.csv

Columnas obligatorias para `data_service.py`:

| Columna | Descripción |
| --- | --- |
| `id_nodo` | Identificador único, por ejemplo `L-001` o `F-00100` |
| `tipo` | `laboratorio_farmaceutico` o `farmacia_botica` |
| `nombre` | Nombre del establecimiento |
| `latitud`, `longitud` | Coordenadas geográficas |
| `distrito` | Distrito de Lima Metropolitana |
| `direccion` | Dirección textual |

También incluye columnas de procedencia y validación como `fuente_id`, `categoria_fuente`, `confianza_fuente`, `fuente` y `estado_validacion`.

Los ID con prefijo `L-` son laboratorios de origen; los de prefijo `F-` son farmacias o boticas. El backend rechaza una solicitud si el origen no es laboratorio o si algún destino/intermedio no es farmacia.

## 2. aristas_rutas_modeladas.csv

Columnas obligatorias:

| Columna | Descripción |
| --- | --- |
| `origen` | ID del establecimiento de salida |
| `destino` | ID del establecimiento de llegada |
| `distancia_ruta_estimada_km` | Distancia modelada entre establecimientos |
| `tiempo_estimado_min` | Tiempo modelado entre establecimientos |

Columnas adicionales: `tipo_conexion`, `distancia_haversine_km`, `factor_desvio_vial`, `velocidad_modelada_kph`, `escenario`, `factor_congestion` y `fuente_arista`. Estas columnas documentan un modelo de congestión anterior basado en pares de establecimientos; el modelo actual de tráfico por tramo se calcula en tiempo de ejecución sobre el grafo vial.

## 3. establecimientos_contraste_vial.csv

Es el puente entre los establecimientos y la red vial. Columnas usadas por `road_network_service.py`:

| Columna | Descripción |
| --- | --- |
| `id_nodo` | ID del establecimiento |
| `nodo_vial_cercano` | ID numérico del nodo OSM más cercano |
| `distancia_establecimiento_a_nodo_vial_m` | Distancia desde el establecimiento hasta ese nodo |

Columnas de contraste: `nombre_establecimiento`, `direccion_dataset`, `u_vial`, `v_vial`, `key_vial`, `nombre_via_osm`, `tipo_via_osm`, `oneway_osm`, `maxspeed_osm`, `longitud_arista_m`, `distancia_establecimiento_a_via_m`, `contraste_textual_direccion_via` y `revision_espacial`.

Estas columnas permiten auditar que la dirección textual del establecimiento coincide razonablemente con la vía OSM seleccionada. Si un establecimiento no aparece en este archivo, `create_app()` falla porque no puede asociarlo a la red vial.

## 4. red_vial_lima.graphml

Grafo dirigido exportado desde OpenStreetMap mediante OSMnx. Cada nodo representa una intersección vial y cada arista un tramo dirigido de una vía.

Atributos relevantes de las aristas:

| Atributo | Uso |
| --- | --- |
| `length` | Longitud en metros; se convierte a kilómetros |
| `speed_kph` | Velocidad base estimada |
| `highway` | Clase vial (`motorway`, `primary`, `residential`, etc.) |
| `name` | Nombre de la avenida o calle; permite detectar corredores |
| `lanes` | Cantidad de carriles; ajusta el factor de congestión |
| `maxspeed`, `oneway`, `ref` | Atributos descriptivos de OSM |
| `geometry` | Geometría LineString/MultiLineString para dibujar el tramo en el mapa |

Atributos de nodos: `x` (longitud) e `y` (latitud).

El archivo es grande (~197 MB) y NetworkX requiere más de 2.5 GB de RAM para cargarlo, así que no se usa directamente en el despliegue. El backend carga `red_vial_lima_compact.pkl.gz`, un artefacto derivado que conserva nodos, aristas y geometrías en el formato compacto descrito en `backend/scripts/build_compact_graph.py`. Si cambia el GraphML, regenera el artefacto desde la raíz del repositorio:

```bash
pip install -r backend/scripts/requirements-build.txt
python backend/scripts/build_compact_graph.py
```

## Cómo se usa la información de tráfico

La congestión no está guardada como un valor fijo en estos archivos. `road_network_service.py` combina en tiempo de ejecución:

```text
clase vial × corredor × variación del tramo × escenario × franja horaria
```

La variación del tramo es determinista: se calcula con un hash de `(nodo_origen, nodo_destino, clave_de_arista)`, de modo que el mismo tramo recibe siempre el mismo ajuste. El resultado se convierte en una velocidad efectiva y luego en minutos por arista.

> Los datos y los tiempos son modelados con fines académicos. No representan tráfico en vivo ni reportes oficiales de congestión de Lima.
