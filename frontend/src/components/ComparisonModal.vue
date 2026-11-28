<script setup>
import { computed } from 'vue'
import { X, GitCompareArrows } from 'lucide-vue-next'
import RouteSummary from './RouteSummary.vue'
import RouteVisualization from './RouteVisualization.vue'

const props = defineProps({
  astar: { type: Object, required: true },
  dijkstra: { type: Object, required: true },
  astarReturn: { type: Object, default: null },
  dijkstraReturn: { type: Object, default: null },
  summary: { type: Object, default: null }
})
const emit = defineEmits(['close'])

const metricRows = [
  { key: 'distance_km', label: 'Distancia recorrida', unit: 'km', digits: 3 },
  { key: 'road_time_min', label: 'Tiempo de circulación', unit: 'min', digits: 3 },
  { key: 'service_time_min', label: 'Tiempo de servicio', unit: 'min', digits: 2 },
  { key: 'time_min', label: 'Tiempo total estimado', unit: 'min', digits: 3 },
  { key: 'return_time_min', label: 'Tiempo estimado de retorno', unit: 'min', digits: 3 },
  { key: 'explored_nodes', label: 'Nodos explorados', unit: '', digits: 0 },
  { key: 'evaluated_edges', label: 'Aristas evaluadas', unit: '', digits: 0 },
  { key: 'execution_time_ms', label: 'Tiempo de ejecución', unit: 'ms', digits: 4 },
  { key: 'road_edges', label: 'Aristas de la ruta', unit: '', digits: 0 }
]

function value(result, key) {
  const raw = result?.metrics?.[key]
  return raw === null || raw === undefined ? null : Number(raw)
}

function format(result, row) {
  const raw = value(result, row.key)
  if (raw === null || !Number.isFinite(raw)) return '—'
  return `${raw.toFixed(row.digits)}${row.unit ? ` ${row.unit}` : ''}`
}

const comparisonRows = computed(() => metricRows.map(row => ({
  ...row,
  astar: format(props.astar, row),
  dijkstra: format(props.dijkstra, row)
})))

const fewerExplored = computed(() => {
  const a = value(props.astar, 'explored_nodes')
  const d = value(props.dijkstra, 'explored_nodes')
  if (a === null || d === null || a === d) return 'Ambos exploraron la misma cantidad de nodos.'
  return a < d ? 'A* exploró menos nodos.' : 'Dijkstra exploró menos nodos.'
})

const routeMessage = computed(() => {
  if (props.summary?.same_road_path === false) {
    return 'Los algoritmos encontraron secuencias de nodos viales distintas. A* eligió la ruta más rápida considerando tráfico por tramo; Dijkstra eligió la más corta en kilómetros.'
  }
  return 'Ambos encontraron la misma secuencia vial para esta solicitud. Aun así, la exploración de nodos difiere por el uso de la heurística.'
})

const winnerMessage = computed(() => {
  const summary = props.summary
  if (!summary) return ''
  const parts = []
  if (summary.faster_algorithm) {
    parts.push(`Ruta más rápida: ${summary.faster_algorithm === 'astar' ? 'A*' : 'Dijkstra'} (${summary.time_difference_min} min de diferencia).`)
  }
  if (summary.shorter_algorithm) {
    parts.push(`Ruta más corta: ${summary.shorter_algorithm === 'astar' ? 'A*' : 'Dijkstra'} (${summary.distance_difference_km} km de diferencia).`)
  }
  return parts.join(' ')
})
</script>

<template>
  <div class="modal-overlay" @click.self="emit('close')">
    <section class="comparison-modal" role="dialog" aria-modal="true" aria-labelledby="comparison-title">
      <header class="modal-header">
        <div>
          <span class="eyebrow">ANÁLISIS DE RENDIMIENTO</span>
          <h2 id="comparison-title">Comparación de algoritmos</h2>
          <p>
            A* minimiza el tiempo con tráfico por tramo; Dijkstra minimiza la distancia vial.
            Ambos usan la misma red de Lima, escenario y franja horaria.
          </p>
        </div>
        <button class="close-button" type="button" aria-label="Cerrar comparación" @click="emit('close')"><X :size="21" /></button>
      </header>

      <div class="modal-content">
        <section class="comparison-summaries">
          <div class="algorithm-result">
            <div class="algorithm-heading"><GitCompareArrows :size="18" /><h3>A*</h3></div>
            <RouteSummary
              :result="astar"
              :return-result="astarReturn"
              title="Resumen de ruta"
            />
          </div>
          <div class="algorithm-result">
            <div class="algorithm-heading"><GitCompareArrows :size="18" /><h3>Dijkstra</h3></div>
            <RouteSummary
              :result="dijkstra"
              :return-result="dijkstraReturn"
              title="Resumen de ruta"
            />
          </div>
        </section>

        <section class="comparison-map-section">
          <div class="section-heading">
            <div><span class="eyebrow">VISUALIZACIÓN GEOGRÁFICA</span><h3>Recorridos sobre la red vial</h3></div>
          </div>
          <RouteVisualization
            :result="astar"
            :return-result="astarReturn"
            :comparison-result="dijkstra"
            comparison-mode
          />
        </section>

        <section class="metrics-comparison">
          <span class="eyebrow">COMPARACIÓN CUANTITATIVA</span>
          <h3>Métricas de los algoritmos</h3>
          <div class="comparison-table-wrap">
            <table class="comparison-table">
              <thead><tr><th>Métrica</th><th>A*</th><th>Dijkstra</th></tr></thead>
              <tbody>
                <tr v-for="row in comparisonRows" :key="row.key">
                  <td>{{ row.label }}</td><td>{{ row.astar }}</td><td>{{ row.dijkstra }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section class="difference-section">
          <span class="eyebrow">INTERPRETACIÓN</span>
          <p><strong>Exploración:</strong> {{ fewerExplored }}</p>
          <p><strong>Recorrido:</strong> {{ routeMessage }}</p>
          <p v-if="winnerMessage"><strong>Resultado:</strong> {{ winnerMessage }}</p>
          <p><strong>Heurística:</strong> A* prioriza los nodos mediante el costo acumulado más una estimación admisible del tiempo restante. Dijkstra prioriza únicamente la distancia acumulada.</p>
          <p><strong>Congestión:</strong> ambos algoritmos utilizaron el mismo escenario ({{ astar.traffic_scenario_label || 'Moderado' }}) y la misma franja ({{ astar.traffic_profile_label || 'Hora punta' }}). Los niveles son estimaciones del modelo por avenida, calle y tramo, no datos en vivo.</p>
        </section>
      </div>

      <footer class="modal-footer"><button type="button" class="primary-button" @click="emit('close')">Cerrar comparación</button></footer>
    </section>
  </div>
</template>

<style scoped>
.modal-overlay { position: fixed; inset: 0; z-index: 1000; display: flex; justify-content: center; align-items: center; padding: 24px; background: rgba(15, 23, 42, .65); backdrop-filter: blur(4px); }
.comparison-modal { width: 100%; max-width: 1100px; max-height: 92vh; display: flex; flex-direction: column; background: #fff; border-radius: 20px; overflow: hidden; }
.modal-header { display: flex; justify-content: space-between; align-items: flex-start; padding: 24px; border-bottom: 1px solid #e2e8f0; }
.modal-header h2 { margin: 7px 0; font-size: 23px; }
.modal-header p { color: #64748b; font-size: 13px; }
.close-button { border: none; background: #f1f5f9; border-radius: 9px; padding: 9px; cursor: pointer; }
.modal-content { overflow-y: auto; padding: 24px; }
.comparison-summaries { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.algorithm-result { min-width: 0; }
.algorithm-heading { display: flex; align-items: center; gap: 9px; margin-bottom: 12px; }
.algorithm-heading h3 { margin: 0; font-size: 17px; }
.comparison-map-section, .metrics-comparison { margin-top: 28px; }
.comparison-map-section h3, .metrics-comparison h3 { margin-top: 6px; }
.comparison-table-wrap { overflow-x: auto; }
.comparison-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.comparison-table th, .comparison-table td { padding: 11px 12px; text-align: left; border-bottom: 1px solid #e2e8f0; white-space: nowrap; }
.comparison-table th { background: #f8fafc; color: #475569; font-weight: 700; }
.difference-section { margin-top: 25px; padding: 18px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; }
.difference-section p { font-size: 13px; line-height: 1.55; color: #475569; margin: 10px 0 0; }
.modal-footer { display: flex; justify-content: flex-end; padding: 18px 24px; border-top: 1px solid #e2e8f0; }
@media (max-width: 700px) { .modal-overlay { padding: 10px; } .comparison-modal { max-height: 96vh; } .comparison-summaries { grid-template-columns: 1fr; } .modal-header, .modal-content { padding: 16px; } }
</style>
