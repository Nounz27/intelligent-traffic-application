# Frontend - Visualización de Ruta Médica

Esta carpeta contiene la interfaz web de la aplicación. Es una SPA (Single Page Application) construida con Vue 3 que permite configurar un recorrido entre laboratorios y farmacias de Lima, calcular rutas con A* y/o Dijkstra, visualizarlas sobre un mapa y comparar sus resultados.

El frontend no calcula los algoritmos: delega ese trabajo al backend Flask mediante una API JSON. Su responsabilidad es presentar los datos, validar la entrada, mostrar estados de carga y error, y dibujar la red vial y las rutas devueltas.

## Tecnologías

- **Vue 3** con Composition API (`<script setup>`).
- **Vite 6** como servidor de desarrollo y empaquetador.
- **Leaflet** para el mapa interactivo y las capas de rutas.
- **Lucide Vue Next** para los iconos.
- **CSS propio** en `src/assets/style.css`.
- **Fetch API** para consumir el backend.

## Requisitos

- Node.js y npm.
- Backend Flask en ejecución (ver [`backend/README.md`](../backend/README.md)).
- Conexión a internet para cargar los tiles de OpenStreetMap en el mapa.

## Instalación y ejecución

Desde esta carpeta:

```bash
npm install
npm run dev
```

Vite sirve la aplicación en `http://localhost:5173` (o `http://127.0.0.1:5173`). El backend acepta ambos orígenes mediante CORS.

Para generar la versión de producción:

```bash
npm run build
```

Los archivos resultantes quedan en `dist/`. Para probarlos localmente:

```bash
npm run preview
```

## Configuración

La URL de la API se define en `src/services/api.js` y puede sobrescribirse con una variable de entorno:

```env
VITE_API_BASE_URL=http://127.0.0.1:5000/api
```

Se puede copiar `.env.example` como `.env` y editarlo. Si no se define la variable, se usa la dirección anterior por defecto.

En producción el frontend se compila apuntando al backend desplegado en Vercel:

```bash
VITE_API_BASE_URL=https://intelligent-traffic-application.vercel.app/api npm run build
```

## Despliegue en Firebase Hosting

El proyecto de Firebase es `lcu20231c524` (ver `.firebaserc`). Para publicar una versión nueva:

```bash
npm ci
VITE_API_BASE_URL=https://intelligent-traffic-application.vercel.app/api npm run build
firebase deploy --only hosting
```

La aplicación queda en `https://lcu20231c524.web.app`. El backend debe tener ese dominio en la variable de entorno `FRONTEND_ORIGIN` para que CORS permita las peticiones.

El mapa también admite una variable opcional `VITE_MAP_TILE_URL` para cambiar el proveedor de tiles; por defecto usa `https://tile.openstreetmap.org/{z}/{x}/{y}.png`.

## Estructura del código

```text
src/
├── App.vue
├── main.js
├── assets/
│   └── style.css
├── components/
│   ├── AppHeader.vue              # Cabecera e indicador de conexión
│   ├── EstablishmentSelect.vue    # Selectores de laboratorio y farmacia
│   ├── WaypointList.vue           # Farmacias intermedias y reordenamiento
│   ├── RouteSummary.vue           # Métricas de la ruta seleccionada
│   ├── AlgorithmComparison.vue    # Comparación en vivo A* vs Dijkstra
│   ├── RouteVisualization.vue     # Mapa Leaflet, rutas y congestión
│   └── ComparisonModal.vue        # Análisis detallado en modal
├── services/
│   └── api.js                     # Cliente HTTP centralizado
└── views/
    └── HomeView.vue               # Pantalla principal y estado de la aplicación
```

## Flujo de uso

1. Al cargar la página, `HomeView.vue` consulta `GET /api/health` y `GET /api/establishments`. Con ello comprueba que el backend esté disponible y llena los selectores.
2. El usuario elige:
   - laboratorio de origen;
   - farmacia de destino;
   - farmacias intermedias opcionales, que se pueden reordenar;
   - algoritmo: **A\***, **Dijkstra** o **A\* + Dijkstra**;
   - escenario de congestión y franja horaria;
   - retorno opcional al laboratorio.
3. Al presionar **Calcular ruta**:
   - con un solo algoritmo se llama a `POST /api/routes/compute` y se muestran el card *Resumen de ruta* y la ruta en el mapa;
   - con **A\* + Dijkstra** se llama a `POST /api/routes/compare`, se oculta el resumen individual y se muestran la comparación en vivo y ambas rutas superpuestas.
4. El botón **Comparar A\* y Dijkstra (análisis completo)** realiza una comparación independiente y abre `ComparisonModal.vue`, sin reemplazar la ruta visible en el mapa.

### Validación en la interfaz

Antes de enviar la solicitud se comprueba que origen y destino estén seleccionados, que no se repitan establecimientos y que ningún punto intermedio sea el origen o el destino. El backend realiza validaciones adicionales sobre los tipos de establecimiento y los IDs.

## Cliente API

`src/services/api.js` centraliza `fetch`, el manejo de errores HTTP y la lectura de respuestas JSON. Expone:

| Método | Endpoint | Uso |
| --- | --- | --- |
| `api.health()` | `GET /health` | Verificar backend y datos cargados |
| `api.getEstablishments()` | `GET /establishments` | Obtener laboratorios y farmacias |
| `api.computeRoute(data)` | `POST /routes/compute` | Calcular una ruta con un algoritmo |
| `api.compareRoutes(data)` | `POST /routes/compare` | Calcular y comparar ambos algoritmos |

Cuerpo enviado en ambas rutas de cálculo:

```json
{
  "origin_id": "L-001",
  "destination_id": "F-00100",
  "waypoint_ids": [],
  "algorithm": "astar",
  "include_return": true,
  "traffic_scenario": "alto",
  "traffic_profile": "hora_punta"
}
```

> La opción `A* + Dijkstra` existe solo en la interfaz. Como el endpoint de cálculo acepta `astar` o `dijkstra`, el frontend envía `algorithm: "astar"` y utiliza `/routes/compare` para obtener ambos resultados.

## Visualización y métricas

`RouteVisualization.vue` dibuja:

- los tramos viales coloreados según la congestión estimada (**fluido**, **moderado** y **alto**);
- la ruta de A* en ámbar y la de Dijkstra en azul discontinuo cuando se comparan;
- la ruta de retorno en violeta punteado;
- marcadores de origen, destino y farmacias intermedias, con una línea discontinua hacia el nodo vial cercano.

Las métricas mostradas son distancia recorrida, tiempo total estimado, tiempo estimado de retorno, tiempo en vías, tiempo de entregas, nodos explorados y tiempo de ejecución. En modo comparación, `AlgorithmComparison.vue` muestra esas mismas métricas para A* y Dijkstra, resaltando el menor valor en cada fila.

A* optimiza el tiempo considerando el tráfico por tramo; Dijkstra optimiza la distancia vial. Ambos resultados se miden con el mismo modelo de tráfico para que la comparación sea válida.

## Estado y errores

`HomeView.vue` mantiene los estados `loading`, `connected`, `errorMessage` y los resultados de ida, retorno, comparación y modal. Los errores del backend se muestran en la interfaz; si no hay conexión, `api.js` lanza un mensaje explícito.

## Consideraciones

- La congestión es un modelo académico determinista por clase de vía, corredor, carriles, escenario y franja horaria; no son datos de tráfico en tiempo real.
- El mapa usa tiles públicos de OpenStreetMap, por lo que requiere conexión a internet.
- Esta carpeta no contiene pruebas automatizadas; las pruebas del proyecto están en `../backend/tests/`.
