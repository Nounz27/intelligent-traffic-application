# Ruta Médica - Frontend

Aplicación web académica para la planificación
de rutas entre laboratorios y establecimientos
farmacéuticos de Lima Metropolitana.

## Tecnologías

- Vue 3
- JavaScript
- Vite
- Lucide Vue Next
- CSS

## Requisitos

- Node.js
- npm

## Instalación

npm install

## Ejecución

npm run dev

## Compilación

npm run build

## Backend

La aplicación está preparada para comunicarse
con un backend desarrollado en Python y Flask.

Dirección predeterminada:

http://127.0.0.1:5000/api

## Funcionalidades

- Selección de laboratorio de origen.
- Selección de farmacia de destino.
- Selección de farmacias intermedias.
- Reordenamiento de puntos intermedios.
- Selección de algoritmo: A*, Dijkstra o ambos.
- Una búsqueda con un solo algoritmo muestra únicamente esa ruta.
- Comparación en vivo y visualización simultánea solo al elegir A* + Dijkstra (el resumen de ruta se oculta).
- Escenario de congestión y franja horaria por tramo vial.
- Retorno opcional al laboratorio, con su tiempo estimado en el resumen.
- Visualización de resultados sobre la red vial de Lima.