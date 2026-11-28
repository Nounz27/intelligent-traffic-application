<script setup>
import { onMounted, onBeforeUnmount, ref, watch, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const props = defineProps({
  result: { type: Object, default: null },
  returnResult: { type: Object, default: null },
  comparisonResult: { type: Object, default: null },
  comparisonMode: { type: Boolean, default: false },
  activeAlgorithm: { type: String, default: 'astar' }
})

const mapElement = ref(null)
let map = null
let routeLayer = null
const LIMA_CENTER = [-12.0464, -77.0428]

function addTrafficSegments(result, bounds) {
  for (const segment of result?.traffic_segments ?? []) {
    const coordinates = segment.coordinates ?? []
    if (coordinates.length < 2) continue

    const line = L.polyline(coordinates, {
      color: segment.color || '#94A3B8',
      weight: 6,
      opacity: 0.72
    }).addTo(routeLayer)

    const popup = document.createElement('div')
    const name = document.createElement('strong')
    name.textContent = segment.road_name || 'Vía sin nombre'
    const details = document.createElement('div')
    details.textContent = `Congestión ${segment.congestion_level} · ${segment.effective_speed_kph} km/h estimados · ${segment.distance_km} km`
    popup.append(name, details)
    line.bindPopup(popup)
    bounds.push(...coordinates)
  }
}

function addRouteLine(result, color, dashArray, bounds, label, weight = 4) {
  const geometry = result?.geometry ?? []
  if (geometry.length < 2) return

  const line = L.polyline(geometry, {
    color,
    weight,
    opacity: 0.95,
    dashArray,
    lineCap: 'round',
    lineJoin: 'round'
  }).addTo(routeLayer)

  const popup = document.createElement('div')
  const title = document.createElement('strong')
  title.textContent = label
  const details = document.createElement('div')
  const time = result?.metrics?.time_min
  details.textContent = time === null || time === undefined
    ? 'Recorrido estimado'
    : `${Number(time).toFixed(2)} min estimados`
  popup.append(title, details)
  line.bindPopup(popup)
  bounds.push(...geometry)
}

function addStop(stop, bounds) {
  const point = [stop.latitud, stop.longitud]
  const colors = { origin: '#DC2626', waypoint: '#2563EB', destination: '#16A34A' }
  if (stop.road_access) {
    L.polyline([point, stop.road_access], {
      color: '#64748B', weight: 2, opacity: 0.8, dashArray: '4 6'
    }).addTo(routeLayer)
    bounds.push(stop.road_access)
  }
  const marker = L.circleMarker(point, {
    radius: 8, color: '#FFFFFF', weight: 2,
    fillColor: colors[stop.role] || '#64748B', fillOpacity: 1
  }).addTo(routeLayer)
  const popup = document.createElement('div')
  const title = document.createElement('strong')
  title.textContent = stop.name
  const details = document.createElement('div')
  details.textContent = `${stop.id} · ${stop.tipo}`
  popup.append(title, details)
  marker.bindPopup(popup)
  bounds.push(point)
}

function renderRoutes() {
  if (!map || !routeLayer) return
  routeLayer.clearLayers()
  const bounds = []

  // La capa coloreada representa la congestión estimada de cada tramo.
  addTrafficSegments(props.result, bounds)

  if (props.comparisonMode && props.comparisonResult) {
    addTrafficSegments(props.comparisonResult, bounds)
    const comparingBoth = props.activeAlgorithm === 'both'
    addRouteLine(
      props.result, '#F59E0B', null, bounds, 'A* · ruta más rápida',
      comparingBoth ? 4 : (props.activeAlgorithm === 'astar' ? 5 : 3)
    )
    addRouteLine(
      props.comparisonResult, '#2563EB', '9 7', bounds, 'Dijkstra · ruta más corta',
      comparingBoth ? 4 : (props.activeAlgorithm === 'dijkstra' ? 5 : 3)
    )
  } else {
    addRouteLine(props.result, '#F59E0B', null, bounds, 'Ruta de ida', 5)
  }

  // El retorno se dibuja siempre que esté disponible, incluso al comparar.
  if (props.returnResult) {
    addRouteLine(
      props.returnResult, '#7C3AED', '2 7', bounds, 'Retorno al laboratorio', 3
    )
  }

  for (const stop of props.result?.stops ?? []) addStop(stop, bounds)

  if (bounds.length) {
    map.fitBounds(L.latLngBounds(bounds), { padding: [30, 30], maxZoom: 15 })
  } else {
    map.setView(LIMA_CENTER, 11)
  }
}

onMounted(async () => {
  await nextTick()
  map = L.map(mapElement.value).setView(LIMA_CENTER, 11)
  L.tileLayer(
    import.meta.env.VITE_MAP_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }
  ).addTo(map)
  routeLayer = L.layerGroup().addTo(map)
  renderRoutes()
  setTimeout(() => map?.invalidateSize(), 100)
})

watch(
  () => [
    props.result,
    props.returnResult,
    props.comparisonResult,
    props.comparisonMode,
    props.activeAlgorithm
  ],
  () => nextTick(renderRoutes),
  { deep: true }
)

onBeforeUnmount(() => {
  if (map) {
    map.remove()
    map = null
    routeLayer = null
  }
})
</script>

<template>
  <section class="visual-card">
    <div class="section-heading">
      <div>
        <span class="eyebrow">VISUALIZACIÓN GEOGRÁFICA</span>
        <h2>{{ comparisonMode ? 'Comparación de recorridos' : 'Mapa de recorridos' }}</h2>
      </div>
      <span class="graph-label">Red vial de Lima</span>
    </div>

    <div ref="mapElement" class="route-map" role="region" aria-label="Mapa de recorridos y congestión estimada"></div>

    <div class="map-legend">
      <template v-if="comparisonMode && comparisonResult">
        <span><i class="legend-line astar-route"></i>A* (rápida)</span>
        <span><i class="legend-line dijkstra-route"></i>Dijkstra (corta)</span>
      </template>
      <template v-else>
        <span><i class="legend-line outbound"></i>Ruta de ida</span>
      </template>
      <span v-if="returnResult"><i class="legend-line return-route"></i>Retorno</span>
      <span><i class="legend-line congestion-low"></i>Fluido</span>
      <span><i class="legend-line congestion-moderate"></i>Moderado</span>
      <span><i class="legend-line congestion-high"></i>Alto</span>
      <span><i class="legend-dot origin"></i>Laboratorio</span>
      <span><i class="legend-dot destination"></i>Farmacia</span>
    </div>
    <p class="map-note">Los colores de las vías representan el modelo estimado de congestión por tramo y franja horaria; no son datos de tráfico en tiempo real.</p>
  </section>
</template>

<style scoped>
.route-map { width: 100%; height: 480px; border-radius: 14px; z-index: 0; }
.map-legend { display: flex; flex-wrap: wrap; gap: 14px; margin-top: 16px; font-size: 12px; color: #64748b; }
.map-legend span { display: flex; align-items: center; gap: 7px; }
.legend-line { width: 22px; height: 4px; border-radius: 4px; display: inline-block; }
.outbound, .astar-route { background: #F59E0B; }
.dijkstra-route { background: repeating-linear-gradient(90deg, #2563EB 0 7px, transparent 7px 11px); }
.return-route { background: repeating-linear-gradient(90deg, #7C3AED 0 3px, transparent 3px 8px); }
.congestion-low { background: #16A34A; }
.congestion-moderate { background: #EAB308; }
.congestion-high { background: #F97316; }
.legend-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
.origin { background: #DC2626; }
.destination { background: #16A34A; }
.map-note { margin-top: 10px; color: #64748b; font-size: 11px; }
@media (max-width: 768px) { .route-map { height: 360px; } }
</style>
