# Intelligent Traffic Application

![Application](docs/application-screenshot.png)

Aplicación web académica para la planificación y el cálculo de rutas de distribución de productos médicos entre laboratorios farmacéuticos y farmacias o boticas de Lima Metropolitana.

El proyecto utiliza algoritmos de búsqueda en grafos sobre la red vial de Lima Metropolitana para calcular recorridos considerando el tráfico estimado en cada tramo. El usuario elige A*, Dijkstra o ambos; solo al elegir ambos se muestra la comparación en vivo.

## Descripción del proyecto

La aplicación busca apoyar la planificación de recorridos de vehículos encargados de distribuir productos médicos desde un laboratorio farmacéutico hacia diferentes farmacias y boticas.

Para representar el problema se utiliza el grafo dirigido de la red vial de Lima (OpenStreetMap). Cada establecimiento se asocia al nodo vial más cercano y cada arista contiene distancia, velocidad, clase de vía, corredor y un factor de congestión estimado por tramo.

El usuario puede seleccionar un laboratorio de origen, una farmacia de destino y, opcionalmente, establecimientos intermedios por los que debe pasar el recorrido.

El sistema calcula la ruta solicitada mediante el algoritmo seleccionado y permite comparar los resultados de A* y Dijkstra para una misma configuración.

## Documentación por carpeta

- [`frontend/README.md`](frontend/README.md): interfaz Vue, componentes, flujo de uso y consumo de la API.
- [`backend/README.md`](backend/README.md): API Flask, algoritmos, servicios, modelo de tráfico y pruebas.
- [`data/README.md`](data/README.md): archivos procesados, columnas y relación entre establecimientos y red vial.

## Funcionalidades

- Consulta y carga de establecimientos farmacéuticos disponibles.

- Selección de un laboratorio como punto de origen.

- Selección de una farmacia o botica como destino.

- Incorporación, eliminación y reordenamiento de farmacias intermedias.

- Cálculo de rutas mediante el algoritmo A*.

- Cálculo de rutas mediante el algoritmo de Dijkstra.

- Comparación automática de A* y Dijkstra en cada cálculo, con tabla de métricas y visualización simultánea de ambos recorridos en el mapa.

- Modelado de tráfico por tramo vial: clase de vía, avenidas/corredores de Lima, cantidad de carriles y variación determinista por arista.

- Selección de escenario de congestión y franja horaria (hora punta, valle o noche).

- Obtención de métricas del recorrido, como distancia estimada, tiempo estimado, cantidad de nodos explorados y tiempo estimado de retorno.

- Opción para calcular un recorrido de retorno desde la farmacia de destino hasta el laboratorio de origen.

- Comunicación entre el frontend y el backend mediante una API REST.

## Tecnologías utilizadas

### Backend

- **Python**: lenguaje de programación.

- **Flask**: desarrollo de la API y gestión de solicitudes HTTP.

- **Flask-CORS**: configuración de la comunicación entre frontend y backend.

- **Pandas**: lectura y procesamiento de los archivos CSV.

- **Pytest**: ejecución de pruebas de los algoritmos.

### Frontend

- **Vue 3**: desarrollo de la interfaz de usuario.

- **JavaScript**: lógica de interacción y comunicación con la API.

- **Vite**: servidor de desarrollo y herramienta de compilación.

- **Lucide Vue Next**: iconografía.

- **CSS**: estilos y diseño de la interfaz.

## Arquitectura del proyecto

La aplicación está organizada en dos componentes principales:

- **Backend:** carga los datos, construye la representación del grafo, ejecuta los algoritmos y proporciona los resultados mediante endpoints.

- **Frontend:** permite configurar los recorridos, enviar solicitudes al backend y visualizar los resultados.

La comunicación entre ambos componentes se realiza mediante solicitudes HTTP con datos en formato JSON.

## Estructura de carpetas

```
intelligent-traffic-application/
│
├── backend/
│   ├── app/
│   │   ├── algorithms/
│   │   │   ├── astar.py
│   │   │   └── dijkstra.py
│   │   │
│   │   ├── api/
│   │   │   ├── establishments.py
│   │   │   └── routes.py
│   │   │
│   │   ├── schemas/
│   │   │   └── route_schema.py
│   │   │
│   │   ├── services/
│   │   │   ├── data_service.py
|   |   |   ├── road_network_service.py
│   │   │   └── route_service.py
│   │   │
│   │   ├── utils/
│   │   │   └── geo.py
│   │   │
│   │   ├── config.py
│   │   └── __init__.py
│   │
│   ├── tests/
│   │   ├── test_astar.py
|   |   ├── test_dataset_topolgy.py
|   |   ├── test_resturn_directionality.py
│   │   └── test_dijkstra.py
│   │
│   ├── requirements.txt
|   ├── check_return.py
│   ├── README.md
│   └── run.py
│
├── data/
│   ├── README.md
│   └── processed/
│       ├── nodos_establecimientos_lima.csv
│       ├── aristas_rutas_modeladas.csv
|       ├── establecimientos_contraste_vial.csv
|       ├── red_vial_lima.graphml
|       └── red_vial_lima_compact.pkl.gz
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── views/
│   │   │   └── HomeView.vue
│   │   ├── App.vue
│   │   └── main.js
│   │
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   ├── README.md
│   └── vite.config.js
│
└── README.md
```

## Dataset

La aplicación utiliza los archivos ubicados en `data/processed/`.

### 1. nodos_establecimientos_lima.csv

Contiene la información de los establecimientos que conforman los nodos del grafo.

Entre sus principales campos se encuentran:

- `id_nodo`: identificador único del establecimiento.

- `tipo`: clasificación del establecimiento.

- `nombre`: nombre del laboratorio, farmacia o botica.

- `latitud y longitud`: coordenadas geográficas.

- `distrito`: distrito donde se encuentra ubicado.

- `direccion`: dirección del establecimiento.

El archivo contiene **1,480 establecimientos**:

- 123 laboratorios farmacéuticos.

- 1,357 farmacias y boticas.

### 2. aristas_rutas_modeladas.csv

Contiene las conexiones dirigidas entre los establecimientos y los pesos utilizados para calcular los recorridos.

Entre sus principales campos se encuentran:

- `origen`: identificador del nodo de origen.

- `destino`: identificador del nodo de destino.

- `distancia_ruta_estimada_km`: distancia estimada del recorrido.

- `tiempo_estimado_min`: tiempo estimado de desplazamiento.

- `velocidad_modelada_kph`: velocidad utilizada en el escenario.

- `factor_congestion`: factor considerado para modelar la congestión.

- `escenario`: escenario de circulación utilizado.

El archivo contiene 9,618 conexiones dirigidas.

### 3. red_vial_lima.graphml y establecimientos_contraste_vial.csv

`red_vial_lima.graphml` contiene la red vial dirigida de Lima (calles, avenidas y vías expresas), con longitud, velocidad, clase de vía, nombre, carriles y geometría por arista. `red_vial_lima_compact.pkl.gz` guarda esos mismos datos en el formato compacto que carga el backend, generado con `backend/scripts/build_compact_graph.py`. `establecimientos_contraste_vial.csv` asocia cada establecimiento con el nodo vial cercano.

El costo de cada tramo se calcula con:

```text
factor = clase_vial × corredor × tramo × escenario × franja_horaria
tiempo_min = distancia_km / (velocidad_kph / factor) × 60
```

El factor de corredor aumenta la congestión en avenidas como Javier Prado, Latin America, Paseo de la República, Túpac Amaru o la Panamericana. El factor de tramo es determinista (hash de la arista) y considera la cantidad de carriles.

> **Importante:** las distancias y los tiempos de desplazamiento corresponden a valores modelados. La aplicación no consulta información de tráfico en tiempo real.

## Algoritmos implementados

### A*

A* busca la ruta de **menor tiempo considerando el tráfico por tramo**. El costo acumulado usa los minutos estimados de cada arista y la heurística es la distancia de Haversine al destino dividida entre la velocidad efectiva máxima de la red, lo que mantiene la heurística admisible.

### Dijkstra

Dijkstra busca la ruta de **menor distancia vial** (kilómetros), sin considerar la congestión. Esto permite comparar objetivos distintos: la ruta más corta no siempre es la más rápida cuando el tráfico de Lima se modela por avenida y tramo.

### Comparación

Cuando se elige un solo algoritmo, la interfaz muestra únicamente su recorrido. Al elegir **A* + Dijkstra**, la interfaz muestra:

- El card «Resumen de ruta» se oculta al comparar ambos algoritmos.
- Una comparación en vivo con distancia, tiempo total, retorno, tiempo en vías, entregas, nodos explorados y tiempo de ejecución de cada algoritmo.
- Ambos recorridos superpuestos en el mapa (A* en ámbar, Dijkstra en azul discontinuo) y el retorno en violeta.
- Un análisis detallado con tabla de métricas e interpretación de diferencias, disponible desde el botón «Comparar A* y Dijkstra (análisis completo)» de la configuración.

Las métricas de tiempo de ambos algoritmos se calculan siempre con el mismo modelo de tráfico, de modo que la comparación sea válida aunque los objetivos de búsqueda sean distintos.

## Requisitos previos

Antes de ejecutar el proyecto, es necesario contar con:

- Python instalado.

- Node.js y npm instalados.

- Git instalado, si se desea clonar el repositorio.

## Instalación y ejecución

Para ejecutar la aplicación se deben iniciar el backend y el frontend por separado.

### 1. Clonar el repositorio

```bash
git clone https://github.com/Nounz27/intelligent-traffic-application.git
```

Ingresar al directorio del proyecto:

```bash
cd intelligent-traffic-application
```

### 2. Configurar el backend

Ingresar a la carpeta del backend:

```bash
cd backend
```

Crear un entorno virtual:

```bash
python -m venv .venv
```

Activar el entorno virtual en Windows:

```bash
.venv\Scripts\Activate.ps1
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

Iniciar el servidor:

```bash
python run.py
```

El backend estará disponible en:

```bash
http://127.0.0.1:5000 | http://127.0.0.1:5000/api/health
```

La API carga los CSV de establecimientos y el artefacto compacto de la red vial durante el inicio del servidor.

### 3. Configurar el frontend

Abrir una segunda terminal y regresar al directorio raíz del proyecto:

```bash
cd frontend
```

Instalar las dependencias:

```bash
npm install
```

Crear el archivo .env a partir del archivo de ejemplo .env.example:

```bash
VITE_API_BASE_URL=http://127.0.0.1:5000/api
```

Iniciar el servidor de desarrollo:

```bash
npm run dev
```

El frontend estará disponible en:

```bash
http://localhost:5173
```

Una vez iniciados ambos servidores, se podrá utilizar la aplicación desde el navegador.

## Endpoints de la API

El backend proporciona los siguientes endpoints:

|Metodo|Endpoint|Descripción|
|:--|:--|:--|
|GET|/api/health|Comprueba el estado del backend y la cantidad de nodos y aristas cargados.|
|GET|/api/establishments|Obtiene los establecimientos disponibles.|
|POST|/api/routes/compute|Calcula una ruta utilizando el algoritmo seleccionado.|
|POST|/api/routes/compare|Calcula y compara los resultados de A* y Dijkstra.|

### Consulta de establecimientos

```text
GET /api/establishments
```

También admite parámetros opcionales:

- `type`: filtra por tipo de establecimiento.

- `q`: permite buscar por identificador, nombre o distrito.

### Cálculo de rutas

```text
POST /api/routes/compute
Content-Type: application/json
```

Ejemplo del cuerpo de la solicitud:

```json
{
  "origin_id": "L-001",
  "destination_id": "F-01149",
  "waypoint_ids": [],
  "algorithm": "astar",
  "include_return": true,
  "traffic_scenario": "moderado",
  "traffic_profile": "hora_punta"
}
```

Los campos representan:

- `origin_id`: laboratorio de origen.

- `destination_id`: farmacia de destino.

- `waypoint_ids`: lista de farmacias intermedias en el orden solicitado.

- `algorithm`: algoritmo de búsqueda (astar o dijkstra).

- `include_return`: indica si se debe intentar calcular el retorno al laboratorio. El tiempo de retorno se publica en `outbound.metrics.return_time_min`.

- `traffic_scenario`: escenario general (`fluido`, `moderado` o `alto`).

- `traffic_profile`: franja horaria (`hora_punta`, `valle` o `noche`).

### Comparación de algoritmos

```text
POST /api/routes/compare
Content-Type: application/json
```

Recibe la misma estructura de datos que el endpoint de cálculo, ejecuta A* y Dijkstra y devuelve `astar`, `dijkstra` y un objeto `summary` con las diferencias de tiempo, distancia, nodos explorados e indicador de rutas distintas. El frontend usa este endpoint únicamente cuando se elige la opción «A* + Dijkstra» o al abrir el análisis completo.

## Pruebas

El backend incluye pruebas unitarias para comprobar el funcionamiento de los algoritmos implementados.

Para ejecutarlas, ingresar a la carpeta backend con el entorno virtual activado y ejecutar:

```bash
python -m pytest
```

Las pruebas verifican que A* y Dijkstra encuentren el camino esperado, que sus objetivos pueden producir rutas distintas, que el modelo de tráfico varía por corredor y franja horaria, que el tiempo de retorno se expone como métrica y que la validación de la solicitud acepta el perfil de tráfico correcto.

## Despliegue

La versión publicada usa dos servicios gratuitos:

| Componente | Plataforma | URL |
| --- | --- | --- |
| Backend Flask | Vercel Hobby | `https://intelligent-traffic-application.vercel.app` |
| Frontend Vue | Firebase Hosting | `https://lcu20231c524.web.app` |

El backend se redespliega automáticamente al hacer push a `main`, porque el proyecto de Vercel está conectado al repositorio. El frontend se compila apuntando a la API de Vercel y se publica con Firebase CLI:

```bash
cd frontend
npm ci
VITE_API_BASE_URL=https://intelligent-traffic-application.vercel.app/api npm run build
firebase deploy --only hosting
```

En Vercel, la variable `FRONTEND_ORIGIN` debe contener el dominio de Firebase (`https://lcu20231c524.web.app`) para que CORS permita las peticiones. El primer request tras un periodo de inactividad puede tardar 15-30 s mientras se carga el artefacto compacto de la red vial.

El repositorio también incluye un `Dockerfile` para ejecutar el backend en un contenedor:

```bash
docker build -t ruta-medica-backend .
docker run -p 8080:8080 ruta-medica-backend
```

## Estado del proyecto

Proyecto académico en desarrollo para el curso de Complejidad Algorítmica.

El objetivo es aplicar y analizar algoritmos de búsqueda en grafos en un problema de planificación de rutas y control de tráfico inteligente para la distribución de productos médicos en Lima Metropolitana.