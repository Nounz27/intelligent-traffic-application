<script setup>
import { computed } from 'vue'
import {
  GitCompareArrows,
  Route as RouteIcon,
  Clock3,
  RotateCcw,
  Activity,
  Timer,
  Store,
  Navigation
} from 'lucide-vue-next'

const props = defineProps({
  astar: { type: Object, default: null },
  dijkstra: { type: Object, default: null },
  summary: { type: Object, default: null }
})

const rows = [
  { key: 'distance_km', label: 'Distancia recorrida', unit: 'km', digits: 2, icon: RouteIcon },
  { key: 'time_min', label: 'Tiempo total estimado', unit: 'min', digits: 2, icon: Clock3 },
  { key: 'return_time_min', label: 'Tiempo estimado de retorno', unit: 'min', digits: 2, icon: RotateCcw },
  { key: 'road_time_min', label: 'Tiempo en vías', unit: 'min', digits: 2, icon: Timer },
  { key: 'service_time_min', label: 'Tiempo de entregas', unit: 'min', digits: 2, icon: Store },
  { key: 'explored_nodes', label: 'Nodos explorados', unit: '', digits: 0, icon: Activity },
  { key: 'execution_time_ms', label: 'Tiempo de ejecución', unit: 'ms', digits: 2, icon: Navigation }
]

function value(result, key) {
  const raw = result?.metrics?.[key]
  if (raw === null || raw === undefined) return null
  const number = Number(raw)
  return Number.isFinite(number) ? number : null
}

function format(row, result) {
  const raw = value(result, row.key)
  if (raw === null) return row.key === 'return_time_min' ? 'No calculado' : '—'
  return `${raw.toFixed(row.digits)}${row.unit ? ` ${row.unit}` : ''}`
}

function bestFor(row) {
  const a = value(props.astar, row.key)
  const d = value(props.dijkstra, row.key)
  if (a === null || d === null || a === d) return null
  return a < d ? 'astar' : 'dijkstra'
}

const pathMessage = computed(() => {
  if (!props.summary) return ''
  return props.summary.same_road_path
    ? 'Ambos algoritmos coinciden en la secuencia vial, pero exploraron cantidades distintas de nodos.'
    : 'Los algoritmos tomaron secuencias viales distintas: A* privilegia el tiempo con tráfico y Dijkstra la distancia.'
})

</script>

<template>
  <section v-if="astar && dijkstra" class="comparison-card">
    <div class="section-heading comparison-heading">
      <div>
        <span class="eyebrow">COMPARACIÓN EN VIVO</span>
        <h2>A* vs Dijkstra</h2>
      </div>
    </div>

    <div class="objective-note">
      <GitCompareArrows :size="15" />
      <span>
        <strong>{{ summary?.astar_objective || 'A* · menor tiempo con tráfico' }}</strong>
        <span class="separator">·</span>
        <strong>{{ summary?.dijkstra_objective || 'Dijkstra · menor distancia vial' }}</strong>
        <span class="separator">·</span>
        Ambos comparten el mismo escenario y franja horaria.
      </span>
    </div>

    <div class="algorithm-columns">
      <article
        v-for="algorithm in ['astar', 'dijkstra']"
        :key="algorithm"
        class="algorithm-column"
      >
        <header>
          <span class="algorithm-name">
            {{ algorithm === 'astar' ? 'A*' : 'Dijkstra' }}
          </span>
        </header>

        <div
          v-for="row in rows"
          :key="row.key"
          class="comparison-metric"
          :class="{ winner: bestFor(row) === algorithm }"
        >
          <span class="metric-caption">
            <component :is="row.icon" :size="13" />
            {{ row.label }}
          </span>
          <strong>{{ format(row, algorithm === 'astar' ? astar : dijkstra) }}</strong>
        </div>
      </article>
    </div>

    <p v-if="pathMessage" class="comparison-message">{{ pathMessage }}</p>
  </section>
</template>

<style scoped>
.comparison-card {
  padding: 20px;
  border: 1px solid #e4ebf0;
  border-radius: 16px;
  background: #fff;
}

.comparison-heading {
  margin-bottom: 14px;
}

.comparison-heading h2 {
  margin: 6px 0 0;
  font-size: 18px;
}

.objective-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  margin-bottom: 14px;
  border-radius: 10px;
  background: #f5f9fc;
  color: #55707f;
  font-size: 10px;
  line-height: 1.5;
}

.objective-note svg {
  flex-shrink: 0;
  margin-top: 1px;
  color: #2c9db9;
}

.objective-note strong {
  color: #31566b;
  font-weight: 700;
}

.separator {
  margin: 0 5px;
  color: #a6b8c2;
}

.algorithm-columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.algorithm-column {
  padding: 13px 14px;
  border: 1px solid #e9eff3;
  border-radius: 12px;
  background: #fcfdfe;
}

.algorithm-column header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.algorithm-name {
  font: 800 14px Manrope, sans-serif;
  color: #244458;
}

.comparison-metric {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 0;
  border-top: 1px solid #eef3f6;
}

.comparison-metric:first-of-type {
  border-top: none;
}

.metric-caption {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #8a9da8;
  font-size: 10px;
}

.comparison-metric strong {
  font: 700 12px Manrope, sans-serif;
  color: #244458;
}

.comparison-metric.winner strong {
  color: #159b6d;
}

.comparison-message {
  margin: 13px 0 0;
  color: #64748b;
  font-size: 10px;
  line-height: 1.5;
}

@media (max-width: 900px) {
  .algorithm-columns {
    grid-template-columns: 1fr;
  }
}
</style>
