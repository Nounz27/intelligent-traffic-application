<script setup>
import { computed } from 'vue'
import {
  Route,
  Clock3,
  Activity,
  Navigation,
  Timer,
  Store,
  RotateCcw
} from 'lucide-vue-next'

const props = defineProps({
  result: { type: Object, default: null },
  returnResult: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  title: { type: String, default: 'Resumen de ruta' }
})

function metric(name) {
  return props.result?.metrics?.[name] ?? null
}

function format(value, suffix = '') {
  if (value === null || value === undefined || value === '') return '—'
  const number = Number(value)
  return Number.isFinite(number) ? `${number.toFixed(2)}${suffix ? ` ${suffix}` : ''}` : '—'
}

const returnTime = computed(() =>
  metric('return_time_min') ?? props.returnResult?.metrics?.time_min ?? null
)

const objectiveLabel = computed(() => {
  if (props.result?.objective === 'distancia') return 'Dijkstra · distancia'
  if (props.result?.objective === 'tiempo_con_trafico') return 'A* · tiempo con tráfico'
  return props.result?.algorithm_label ?? ''
})
</script>

<template>
  <section class="summary-card">
    <div class="section-heading">
      <div>
        <span class="eyebrow">RESULTADO</span>
        <h2>{{ title }}</h2>
      </div>
      <div class="summary-tags">
        <span v-if="objectiveLabel" class="objective-tag">{{ objectiveLabel }}</span>
        <span v-if="result" class="success-tag">Calculada</span>
      </div>
    </div>

    <div v-if="loading" class="loading-state">Calculando recorrido...</div>

    <div v-else-if="result" class="metric-grid">
      <div class="metric">
        <span class="metric-icon blue"><Route :size="17" /></span>
        <span class="metric-label">Distancia recorrida</span>
        <strong>{{ format(metric('distance_km'), 'km') }}</strong>
      </div>
      <div class="metric">
        <span class="metric-icon green"><Clock3 :size="17" /></span>
        <span class="metric-label">Tiempo total estimado</span>
        <strong>{{ format(metric('time_min'), 'min') }}</strong>
      </div>
      <div class="metric">
        <span class="metric-icon violet"><RotateCcw :size="17" /></span>
        <span class="metric-label">Tiempo estimado de retorno</span>
        <strong>{{ format(returnTime, 'min') }}</strong>
      </div>
      <div class="metric">
        <span class="metric-icon blue"><Timer :size="17" /></span>
        <span class="metric-label">Tiempo en vías</span>
        <strong>{{ format(metric('road_time_min'), 'min') }}</strong>
      </div>
      <div class="metric">
        <span class="metric-icon violet"><Store :size="17" /></span>
        <span class="metric-label">Tiempo de entregas</span>
        <strong>{{ format(metric('service_time_min'), 'min') }}</strong>
      </div>
      <div class="metric">
        <span class="metric-icon red"><Activity :size="17" /></span>
        <span class="metric-label">Nodos explorados</span>
        <strong>{{ metric('explored_nodes') ?? '—' }}</strong>
      </div>
      <div class="metric">
        <span class="metric-icon violet"><Navigation :size="17" /></span>
        <span class="metric-label">Tiempo de ejecución</span>
        <strong>{{ format(metric('execution_time_ms'), 'ms') }}</strong>
      </div>
    </div>

    <div v-else class="empty-result">
      <div class="empty-icon"><Route :size="22" /></div>
      <strong>Aún no hay una ruta</strong>
      <p>Configura el origen y destino para visualizar el resultado aquí.</p>
    </div>

    <p v-if="result" class="disclaimer">
      Escenario: {{ result.traffic_scenario_label || 'Moderado' }} ·
      Franja: {{ result.traffic_profile_label || 'Hora punta' }}.
      El tiempo total incluye {{ metric('service_time_min') ?? 0 }} minutos de servicio en farmacias intermedias.
      El retorno se calcula al activar «Incluir retorno al laboratorio».
      La congestión es estimada por tramo vial y no corresponde a datos de tráfico en vivo.
    </p>
  </section>
</template>

<style scoped>
.summary-tags {
  display: flex;
  align-items: center;
  gap: 6px;
}

.objective-tag {
  padding: 5px 8px;
  border-radius: 20px;
  background: #eef4fb;
  color: #3f6f93;
  font: 700 8px Manrope, sans-serif;
  white-space: nowrap;
}
</style>
