<script setup>
import { computed, onMounted, ref } from 'vue'

import {
  ArrowRight,
  RotateCcw,
  GitCompareArrows,
  Play,
  Truck,
  SlidersHorizontal
} from 'lucide-vue-next'

import AppHeader from '../components/AppHeader.vue'
import EstablishmentSelect from '../components/EstablishmentSelect.vue'
import WaypointList from '../components/WaypointList.vue'
import RouteSummary from '../components/RouteSummary.vue'
import RouteVisualization from '../components/RouteVisualization.vue'
import AlgorithmComparison from '../components/AlgorithmComparison.vue'
import ComparisonModal from '../components/ComparisonModal.vue'

import { api } from '../services/api'

// DATA
const establishments = ref([])

const origin = ref('')
const destination = ref('')

const waypoints = ref([])

const algorithm = ref('astar')
const includeReturn = ref(false)
const trafficScenario = ref('moderado')
const trafficProfile = ref('hora_punta')

// APPLICATION STATE
const connected = ref(false)
const loading = ref(false)

const errorMessage = ref('')

const routeResult = ref(null)
const returnResult = ref(null)
const comparison = ref(null)
const modalComparison = ref(null)
const showComparisonModal = ref(false)

// FILTERED ESTABLISHMENTS
const laboratories = computed(() =>
  establishments.value.filter(
    item => item.tipo === 'laboratorio_farmaceutico'
  )
)

const pharmacies = computed(() =>
  establishments.value.filter(
    item => item.tipo === 'farmacia_botica'
  )
)

// LOAD DATA
onMounted(async () => {
  try {
    const [health, data] = await Promise.all([
      api.health(),
      api.getEstablishments()
    ])

    const loadedEstablishments = data?.establishments ?? data?.items ?? []
    establishments.value = Array.isArray(loadedEstablishments)
      ? loadedEstablishments
      : []

    connected.value = Boolean(health) && establishments.value.length > 0

  } catch (error) {
    console.error('ERROR:', error)

    connected.value = false

    errorMessage.value =
      'No se pudo conectar con Flask.'
  }
})

// WAYPOINT MANAGEMENT
function addWaypoint(id = '') {
  if (!id) return

  if (
    id === origin.value ||
    id === destination.value ||
    waypoints.value.includes(id)
  ) {
    return
  }

  waypoints.value.push(id)
}

function removeWaypoint(index) {
  waypoints.value.splice(index, 1)
}

function moveWaypoint(index, direction) {
  const target = index + direction

  if (
    target < 0 ||
    target >= waypoints.value.length
  ) {
    return
  }

  const [item] = waypoints.value.splice(index, 1)

  waypoints.value.splice(target, 0, item)
}

// VALIDATE FORM
function validateForm() {
  if (!origin.value || !destination.value) {
    return 'Selecciona un laboratorio de origen y una farmacia de destino.'
  }

  if (origin.value === destination.value) {
    return 'El origen y el destino deben ser diferentes.'
  }

  if (
    waypoints.value.includes(origin.value) ||
    waypoints.value.includes(destination.value)
  ) {
    return 'No puedes repetir el origen o destino como punto intermedio.'
  }

  return ''
}

// REQUEST DATA
function buildPayload() {
  return {
    origin_id: origin.value,
    destination_id: destination.value,

    waypoint_ids: [...waypoints.value],

    // El endpoint de comparación ignora este campo; se envía un algoritmo
    // válido cuando el usuario elige la opción "Ambos".
    algorithm: algorithm.value === 'both' ? 'astar' : algorithm.value,

    include_return: includeReturn.value,
    traffic_scenario: trafficScenario.value,
    traffic_profile: trafficProfile.value
  }
}

// CALCULATE ROUTE

async function calculateRoute() {
  errorMessage.value = ''

  routeResult.value = null
  returnResult.value = null
  comparison.value = null
  modalComparison.value = null
  showComparisonModal.value = false

  const validationError = validateForm()

  if (validationError) {
    errorMessage.value = validationError
    return
  }

  loading.value = true

  try {
    const payload = buildPayload()

    if (algorithm.value === 'both') {
      const result = await api.compareRoutes(payload)

      comparison.value = result
      routeResult.value = result.astar?.outbound ?? null
      returnResult.value = result.astar?.return_route ?? null
    } else {
      const result = await api.computeRoute(payload)

      comparison.value = null
      routeResult.value = result.outbound
      returnResult.value = result.return_route
    }

  } catch (error) {
    errorMessage.value =
      error.message || 'No se pudo calcular la ruta.'

  } finally {
    loading.value = false
  }
}

async function compareAndOpenModal() {
  errorMessage.value = ''

  const validationError = validateForm()

  if (validationError) {
    errorMessage.value = validationError
    return
  }

  loading.value = true

  try {
    // La comparación del modal es independiente de la ruta visible en el mapa.
    modalComparison.value = await api.compareRoutes(buildPayload())
    showComparisonModal.value = true

  } catch (error) {
    errorMessage.value =
      error.message || 'No se pudo comparar los algoritmos.'

  } finally {
    loading.value = false
  }
}

const astarResult = computed(() =>
  comparison.value?.astar ?? null
)

const dijkstraResult = computed(() =>
  comparison.value?.dijkstra ?? null
)

const comparisonSummary = computed(() =>
  comparison.value?.summary ?? null
)

const modalAstarResult = computed(() =>
  modalComparison.value?.astar ?? null
)

const modalDijkstraResult = computed(() =>
  modalComparison.value?.dijkstra ?? null
)

const modalSummary = computed(() =>
  modalComparison.value?.summary ?? null
)


// RESET FORM
function resetForm() {
  origin.value = ''
  destination.value = ''

  waypoints.value = []

  algorithm.value = 'astar'
  includeReturn.value = false
  trafficScenario.value = 'moderado'
  trafficProfile.value = 'hora_punta'

  routeResult.value = null
  returnResult.value = null
  comparison.value = null
  modalComparison.value = null
  showComparisonModal.value = false

  errorMessage.value = ''
}
</script>

<template>
  <div class="app-shell">

    <AppHeader :connected="connected" />

    <main class="page-content">

      <!-- INTRODUCTION -->

      <section class="welcome">

        <div>
          <span class="eyebrow">
            PLANIFICACIÓN DE RECORRIDOS
          </span>

          <h1>
            Diseña una ruta
            <span>inteligente.</span>
          </h1>

          <p>
            Calcula el recorrido de un camión entre
            laboratorios y farmacias de Lima.
          </p>
        </div>

        <div class="welcome-icon">
          <Truck :size="29" />
        </div>

      </section>

      <!-- MAIN WORKSPACE -->

      <div class="workspace">

        <!-- CONFIGURATION -->

        <section class="config-card">

          <div class="section-heading">

            <div>
              <span class="eyebrow">
                CONFIGURACIÓN
              </span>

              <h2>Define tu recorrido</h2>
            </div>

            <SlidersHorizontal
              :size="19"
              class="muted-icon"
            />

          </div>

          <!-- ORIGIN -->

          <div class="route-step">

            <span class="step-icon origin-step">
              A
            </span>

            <EstablishmentSelect
              v-model="origin"
              label="Laboratorio de origen"
              :items="laboratories"
              kind="laboratorio_farmaceutico"
              placeholder="Seleccionar laboratorio"
            />

          </div>

          <div class="connector-line"></div>

          <!-- WAYPOINTS -->

          <WaypointList
            :items="waypoints"
            :establishments="establishments"
            @add="addWaypoint"
            @remove="removeWaypoint"
            @move="moveWaypoint"
          />

          <div class="connector-line"></div>

          <!-- DESTINATION -->

          <div class="route-step">

            <span class="step-icon destination-step">
              B
            </span>

            <EstablishmentSelect
              v-model="destination"
              label="Farmacia de destino"
              :items="pharmacies"
              kind="farmacia_botica"
              placeholder="Seleccionar farmacia o botica"
            />

          </div>

          <div class="divider"></div>

          <!-- ALGORITHM -->

          <label class="field">

            <span class="field-label">
              Algoritmo de búsqueda
            </span>

            <div class="algorithm-options">

              <button
                type="button"
                :class="{ active: algorithm === 'astar' }"
                @click="algorithm = 'astar'"
              >
                <strong>A*</strong>
                <small>Ruta más rápida</small>
              </button>

              <button
                type="button"
                :class="{ active: algorithm === 'dijkstra' }"
                @click="algorithm = 'dijkstra'"
              >
                <strong>Dijkstra</strong>
                <small>Ruta más corta</small>
              </button>

              <button
                type="button"
                class="compare-algorithm-option"
                :class="{ active: algorithm === 'both' }"
                @click="algorithm = 'both'"
              >
                <strong>A* + Dijkstra</strong>
                <small>Comparación en vivo</small>
              </button>

            </div>

          </label>

          <!-- TRAFFIC SCENARIO -->

          <label class="field traffic-scenario-field">
            <span class="field-label">Escenario de congestión estimada</span>
            <select v-model="trafficScenario" class="traffic-select">
              <option value="fluido">Fluido</option>
              <option value="moderado">Moderado (predeterminado)</option>
              <option value="alto">Alto</option>
            </select>
            <small class="field-help">
              Modelo estimado por clase vial, corredor y tramo; no representa tráfico en tiempo real.
            </small>
          </label>

          <!-- TRAFFIC PROFILE -->

          <label class="field traffic-scenario-field">
            <span class="field-label">Franja horaria</span>
            <select v-model="trafficProfile" class="traffic-select">
              <option value="hora_punta">Hora punta (7-9 / 17-20)</option>
              <option value="valle">Hora valle</option>
              <option value="noche">Noche</option>
            </select>
            <small class="field-help">
              La misma ruta puede cambiar según la congestión de cada avenida o calle en la franja elegida.
            </small>
          </label>

          <!-- RETURN OPTION -->

          <label class="toggle-row">

            <span>
              <strong>
                Incluir retorno al laboratorio
              </strong>

              <small>
                Calcular una ruta adicional desde
                el destino hasta el origen.
              </small>
            </span>

            <input
              v-model="includeReturn"
              type="checkbox"
            />

          </label>

          <!-- ACTION BUTTONS -->

          <div class="form-actions">

            <button
              class="primary-button"
              :disabled="loading"
              @click="calculateRoute"
            >
              <Play :size="16" />

              {{ loading ? 'Calculando...' : 'Calcular ruta' }}

              <ArrowRight :size="16" />
            </button>

            <button
              class="secondary-button"
              @click="resetForm"
            >
              <RotateCcw :size="15" />
              Limpiar
            </button>

          </div>

          <button
            class="compare-button"
            :disabled="loading"
            @click="compareAndOpenModal"
          >
            <GitCompareArrows :size="16" />
            Comparar A* y Dijkstra (análisis completo)
          </button>

          <p
            v-if="errorMessage"
            class="error-message"
            role="alert"
          >
            {{ errorMessage }}
          </p>

        </section>

        <!-- RESULTS -->

        <div class="results-column">

          <RouteSummary
            v-if="algorithm !== 'both'"
            :result="routeResult"
            :return-result="returnResult"
            :loading="loading"
          />

          <AlgorithmComparison
            :astar="astarResult?.outbound"
            :dijkstra="dijkstraResult?.outbound"
            :summary="comparisonSummary"
          />

          <RouteVisualization
            :result="routeResult"
            :return-result="returnResult"
            :comparison-result="dijkstraResult?.outbound"
            :comparison-mode="Boolean(astarResult && dijkstraResult)"
            :active-algorithm="algorithm"
          />

          <!-- COMPARISON -->

          <ComparisonModal
            v-if="showComparisonModal && modalAstarResult && modalDijkstraResult"
            :astar="modalAstarResult.outbound"
            :dijkstra="modalDijkstraResult.outbound"
            :astar-return="modalAstarResult.return_route"
            :dijkstra-return="modalDijkstraResult.return_route"
            :summary="modalSummary"
            @close="showComparisonModal = false"
          />
          
        </div>
      </div>

      <footer>
        Ruta Médica
        <span>·</span>
        Prototipo académico
      </footer>

    </main>

  </div>
</template>