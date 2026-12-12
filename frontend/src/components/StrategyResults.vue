<script setup>
import { computed } from 'vue'
import AgentCard from './AgentCard.vue'
import WeatherCard from './WeatherCard.vue'

const props = defineProps({
  route: { type: Object, required: true },
  strategy: { type: Object, required: true },
  file: { type: File, required: true },
  previous: { type: Object, required: true },
})

const profileHasGaps = computed(
  () =>
    props.route?.points.some(
      (point, index) => index > 0 && point.segment !== props.route.points[index - 1].segment,
    ) ?? false,
)

const profilePath = computed(() => {
  if (!props.route || props.route.missingElevation) return ''
  const allPoints = props.route.points
  const step = Math.max(1, Math.floor(allPoints.length / 80))
  const points = allPoints.filter(
    (point, index) =>
      index % step === 0 ||
      index === allPoints.length - 1 ||
      (index > 0 && point.segment !== allPoints[index - 1].segment) ||
      (index < allPoints.length - 1 && point.segment !== allPoints[index + 1].segment),
  )
  if (points.length < 2) return ''
  const elevations = points.map((point) => point.ele)
  const low = Math.min(...elevations) - 30
  const range = Math.max(80, Math.max(...elevations) - low)
  return points
    .map(
      (point, index) =>
        `${index === 0 || point.segment !== points[index - 1].segment ? 'M' : 'L'} ${((point.distance / props.route.distance) * 600).toFixed(1)} ${(132 - ((point.ele - low) / range) * 108).toFixed(1)}`,
    )
    .join(' ')
})
</script>

<template>
  <section id="results" class="results page-width">
    <div class="results-top">
      <div>
        <div class="section-kicker">TU HOJA DE RUTA</div>
        <h2>La montaña, a tu ritmo.</h2>
        <p>Una lectura práctica de lo que viene.</p>
      </div>
      <div class="result-badge"><span class="live-dot"></span>ANÁLISIS MCP</div>
    </div>
    <div class="metric-grid">
      <div class="metric">
        <span>DISTANCIA</span
        ><strong>{{ Number(strategy.distanceKm).toFixed(1) }} <small>km</small></strong>
      </div>
      <div class="metric">
        <span>DESNIVEL POSITIVO</span
        ><strong>+{{ Math.round(strategy.ascentM) }} <small>m</small></strong>
      </div>
      <div class="metric">
        <span>TIEMPO ESTIMADO</span
        ><strong class="metric-time">{{ strategy.estimatedTime }}</strong>
      </div>
    </div>
    <div class="results-grid">
      <article class="profile-card">
        <div class="card-title">
          <div>
            <span>PERFIL DE LA RUTA</span>
            <h3>Cada metro cuenta</h3>
          </div>
          <span class="card-icon">⌁</span>
        </div>
        <div class="profile-plot">
          <svg
            v-if="profilePath"
            viewBox="0 0 600 145"
            preserveAspectRatio="none"
            role="img"
            aria-label="Perfil de elevación de la ruta"
          >
            <defs>
              <linearGradient id="profileFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#b5e5bb" stop-opacity=".8" />
                <stop offset="1" stop-color="#b5e5bb" stop-opacity="0" />
              </linearGradient>
            </defs>
            <path
              v-if="!profileHasGaps"
              :d="`${profilePath} L 600 145 L 0 145 Z`"
              fill="url(#profileFill)"
            />
            <path
              :d="profilePath"
              fill="none"
              stroke="#d6ef8d"
              stroke-width="3"
              vector-effect="non-scaling-stroke"
            />
          </svg>
          <div v-else class="no-profile">
            {{
              route?.missingElevation
                ? 'GPX con altitudes incompletas'
                : 'GPX sin datos de elevación'
            }}
          </div>
        </div>
        <div class="plot-axis">
          <span>KM 0</span><span>{{ Number(strategy.distanceKm).toFixed(1) }} KM</span>
        </div>
        <div class="profile-tip">
          <span>↗</span>
          <p>
            Usa el perfil para anticipar las subidas y repartir el esfuerzo antes de llegar a ellas.
          </p>
        </div>
      </article>
      <article class="focus-card">
        <span class="focus-eyebrow">EL CONSEJO CLAVE</span>
        <div class="focus-symbol">✳</div>
        <h3>La salida define<br />el final.</h3>
        <p>
          Guarda energía al principio. Una carrera bien medida empieza con paciencia, especialmente
          si el desnivel llega más adelante.
        </p>
        <div class="focus-footer">ESTRATEGIA &gt; IMPULSO <span>↗</span></div>
      </article>
    </div>
    <div class="segments-heading">
      <div>
        <span class="section-kicker">TRAMO A TRAMO</span>
        <h3>Tu carrera, por partes</h3>
      </div>
      <span>{{ strategy.segments?.length ?? 0 }} TRAMOS ANALIZADOS</span>
    </div>
    <div class="segments">
      <article v-for="segment in strategy.segments" :key="segment.number" class="segment">
        <div class="segment-index">{{ String(segment.number).padStart(2, '0') }}</div>
        <div class="segment-main">
          <div class="segment-km">
            KM {{ Number(segment.fromKm).toFixed(2) }} — {{ Number(segment.toKm).toFixed(2) }}
          </div>
          <h4>{{ segment.title }}</h4>
          <p>{{ segment.advice }}</p>
        </div>
        <div class="segment-stats">
          <div>
            <span>RITMO ORIENTATIVO</span><strong>{{ segment.pace }} <small>min/km</small></strong>
          </div>
          <div class="grade" :class="segment.type">
            {{ segment.elevationChange >= 0 ? '+' : '' }}{{ Math.round(segment.elevationChange) }} m
            <span>↗</span>
          </div>
        </div>
      </article>
    </div>
    <p class="result-note">{{ strategy.note }}</p>
    <WeatherCard :file="file" />
    <AgentCard :file="file" :previous="previous" />
  </section>
</template>
