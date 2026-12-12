<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import ExplainerDialog from './components/ExplainerDialog.vue'
import StrategyResults from './components/StrategyResults.vue'
import { requestStrategy } from './lib/api'
import { parseGpx, routeMetrics } from './lib/gpx'
import { validatePrevious } from './lib/reference'

const previous = reactive({ distance: '18', hours: '2', minutes: '24' })
const route = ref(null)
const strategy = ref(null)
const selectedFile = ref(null)
const fileName = ref('Sierra de Guadarrama · ruta de ejemplo')
const status = ref('ready')
const error = ref('')
const dragging = ref(false)
const input = ref(null)
const explainer = ref(null)

let routeRevision = 0
let fileLoadRevision = 0

function invalidateResults() {
  routeRevision += 1
  strategy.value = null
  error.value = ''
  status.value = 'ready'
}

watch([() => previous.distance, () => previous.hours, () => previous.minutes], invalidateResults, {
  flush: 'sync',
})

function openExplainer() {
  explainer.value?.open()
}

function showError(message) {
  error.value = message
  status.value = 'error'
}

async function loadFile(file) {
  if (!file) return

  const requestId = ++fileLoadRevision
  if (!file.name.toLowerCase().endsWith('.gpx')) {
    showError('Selecciona un archivo con extensión .gpx.')
    return
  }
  if (file.size > 4 * 1024 * 1024) {
    showError('El GPX debe ocupar menos de 4 MiB.')
    return
  }

  try {
    const points = parseGpx(await file.text())
    const parsedRoute = routeMetrics(points)
    if (requestId !== fileLoadRevision) return

    invalidateResults()
    route.value = parsedRoute
    selectedFile.value = file
    fileName.value = file.name
  } catch (issue) {
    if (requestId === fileLoadRevision) showError(issue.message)
  }
}

function onFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  loadFile(file)
}

function onDrop(event) {
  dragging.value = false
  loadFile(event.dataTransfer?.files?.[0])
}

async function generate({ scrollToResults = true } = {}) {
  if (!route.value) {
    showError('Sube un GPX para empezar.')
    return
  }

  invalidateResults()
  const requestId = routeRevision
  const file = selectedFile.value
  const reference = { ...previous }
  status.value = 'loading'

  try {
    validatePrevious(reference)
    const result = await requestStrategy(file, reference)
    if (requestId !== routeRevision) return

    strategy.value = result
    status.value = 'done'
    if (scrollToResults) {
      document.getElementById('results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  } catch (issue) {
    if (requestId === routeRevision) showError(issue.message)
  }
}

onMounted(async () => {
  const requestId = fileLoadRevision

  try {
    const response = await fetch('/demo-route.gpx')
    if (!response.ok) throw new Error('No se pudo cargar la ruta de ejemplo')

    const xml = await response.text()
    if (requestId !== fileLoadRevision || selectedFile.value) return

    route.value = routeMetrics(parseGpx(xml))
    selectedFile.value = new File([xml], 'demo-route.gpx', { type: 'application/gpx+xml' })
    await generate({ scrollToResults: false })
  } catch {
    if (requestId === fileLoadRevision && !selectedFile.value) {
      showError('No se pudo cargar la ruta de ejemplo. Sube tu GPX para continuar.')
    }
  }
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="#inicio" aria-label="Trailio, inicio">
        <span class="brand-mark"
          ><svg viewBox="0 0 32 32" aria-hidden="true">
            <path
              d="M4 23 12 9l5 8 4-6 7 12H4Z"
              fill="none"
              stroke="currentColor"
              stroke-width="2.7"
              stroke-linejoin="round"
            />
            <circle cx="23" cy="7" r="2" fill="currentColor" /></svg
        ></span>
        <span>trailio<span class="brand-dot">.</span></span>
      </a>
      <nav class="top-nav" aria-label="Navegación principal">
        <a href="#planificador">Planificador</a>
        <button type="button" class="nav-video-button" @click="openExplainer">Cómo funciona</button>
      </nav>
      <a
        class="repo-link"
        href="https://github.com/pabloesteban2712/trailio"
        target="_blank"
        rel="noopener noreferrer"
        aria-label="Ver el repositorio de Trailio en GitHub"
        title="Ver código en GitHub"
      >
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path
            d="M12 0C5.37 0 0 5.373 0 12c0 5.303 3.438 9.8 8.205 11.385.6.111.82-.261.82-.577v-2.234c-3.338.726-4.043-1.416-4.043-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.09-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.108-.775.418-1.304.762-1.604-2.665-.304-5.466-1.333-5.466-5.93 0-1.31.469-2.381 1.236-3.221-.124-.303-.536-1.524.117-3.176 0 0 1.008-.323 3.301 1.23a11.535 11.535 0 0 1 6.01 0c2.291-1.553 3.297-1.23 3.297-1.23.655 1.652.243 2.873.12 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.803 5.624-5.475 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.216.694.825.576C20.565 21.796 24 17.301 24 12c0-6.627-5.373-12-12-12z"
          />
        </svg>
      </a>
      <span class="top-pill"
        ><span class="live-dot"></span> Made with FastAPI · Vue · AI · MCP for BASF × TRG</span
      >
    </header>

    <main id="inicio">
      <section class="hero page-width">
        <div class="hero-copy">
          <div class="eyebrow">
            <span class="eyebrow-line"></span> TU PRÓXIMA CARRERA EMPIEZA AQUÍ
          </div>
          <h1>Corre el terreno.<br /><em>Conoce tu ritmo.</em></h1>
          <p>
            Convierte el recorrido de tu próxima carrera y tu experiencia anterior en un plan de
            ritmo claro, tramo a tramo.
          </p>
          <a class="hero-cta" href="#planificador"
            >Crear mi estrategia <span aria-hidden="true">↗</span></a
          >
          <button type="button" class="hero-video-link" @click="openExplainer">
            <span aria-hidden="true">▶</span> Ver cómo funciona
          </button>
          <div class="hero-foot">
            <span class="tiny-avatars">↗</span> Un plan para tus piernas, no para el corredor
            promedio.
          </div>
        </div>
        <div class="hero-art" aria-hidden="true">
          <div class="art-grid"></div>
          <svg class="mountains" viewBox="0 0 680 390" preserveAspectRatio="xMidYMax slice">
            <defs>
              <linearGradient id="mountainGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#9bcab3" />
                <stop offset="1" stop-color="#2e664c" />
              </linearGradient>
            </defs>
            <path
              d="M0 390V280l105-116 76 72 108-157 73 90 83-126 103 151 52-56 80 94v158Z"
              fill="#396f55"
              opacity=".55"
            />
            <path
              d="M0 390V335l130-140 50 40 122-118 87 90 68-56 92 94 48-30 83 92v83Z"
              fill="url(#mountainGradient)"
            />
            <path
              d="M0 390V351l130-140 50 40 122-118 87 90 68-56 92 94 48-30 83 92"
              fill="none"
              stroke="#d7f0dc"
              stroke-width="2"
              opacity=".4"
            />
          </svg>
          <div class="art-card">
            <span class="art-card-label">PRÓXIMA AVENTURA</span><strong>La ruta está lista.</strong
            ><span>¿Y tú?</span>
            <div class="art-card-line"><span></span></div>
          </div>
          <div class="art-coordinate">40°48' N &nbsp; 4°01' W<br />SIERRA DE GUADARRAMA</div>
          <div class="art-number">01 / 04</div>
        </div>
      </section>

      <section id="planificador" class="workspace page-width">
        <div class="section-heading">
          <div>
            <div class="section-kicker">EL PLANIFICADOR</div>
            <h2>Traza tu estrategia</h2>
            <p>Dos datos de entrada. Una carrera mejor preparada.</p>
          </div>
          <div class="step-counter"><strong>01</strong><span>/</span> 02</div>
        </div>

        <div class="input-grid">
          <article class="panel route-panel">
            <div class="panel-heading">
              <div class="panel-icon">⌁</div>
              <div>
                <span class="panel-label">PASO 01</span>
                <h3>Tu próxima ruta</h3>
              </div>
            </div>
            <p class="panel-copy">Sube el recorrido GPX de la carrera que quieres preparar.</p>
            <input
              ref="input"
              class="visually-hidden"
              type="file"
              accept=".gpx,application/gpx+xml"
              @change="onFileChange"
            />
            <div
              class="drop-zone"
              :class="{ dragging }"
              role="button"
              tabindex="0"
              aria-label="Seleccionar archivo GPX"
              @click="input?.click()"
              @keydown.enter="input?.click()"
              @keydown.space.prevent="input?.click()"
              @dragover.prevent="dragging = true"
              @dragleave.prevent="dragging = false"
              @drop.prevent="onDrop"
            >
              <div class="upload-icon">↥</div>
              <strong>Arrastra tu archivo GPX aquí</strong><span>o <u>explora tus archivos</u></span
              ><small>Formato .gpx · máximo 4 MiB</small>
            </div>
            <div v-if="route" class="file-chip">
              <span class="file-symbol">✓</span>
              <div>
                <strong>{{ fileName }}</strong><small
                  >{{ route.distance.toFixed(1) }} km · +{{ Math.round(route.ascent) }} m</small
                >
              </div>
              <span class="file-state">CARGADO</span>
            </div>
          </article>

          <article class="panel history-panel">
            <div class="panel-heading">
              <div class="panel-icon">◷</div>
              <div>
                <span class="panel-label">PASO 02</span>
                <h3>Tu última carrera</h3>
              </div>
            </div>
            <p class="panel-copy">Una referencia real para adaptar las estimaciones a tu ritmo.</p>
            <div class="form-fields">
              <label
                >Distancia recorrida
                <div class="field">
                  <input
                    v-model="previous.distance"
                    type="number"
                    min="0.1"
                    step="0.1"
                    inputmode="decimal"
                  /><span>km</span>
                </div></label
              >
              <div class="time-label">Tiempo total</div>
              <div class="time-fields">
                <label class="field"
                  ><input
                    v-model="previous.hours"
                    type="number"
                    min="0"
                    max="99"
                    inputmode="numeric"
                    aria-label="Horas"
                  /><span>h</span></label
                ><label class="field"
                  ><input
                    v-model="previous.minutes"
                    type="number"
                    min="0"
                    max="59"
                    inputmode="numeric"
                    aria-label="Minutos"
                  /><span>min</span></label
                >
              </div>
            </div>
            <div class="history-hint">
              <span>✦</span> No necesitas un reloj GPS ni datos complicados para empezar.
            </div>
          </article>
        </div>

        <div class="action-bar">
          <button
            class="generate-button"
            type="button"
            :disabled="status === 'loading'"
            @click="generate()"
          >
            {{ status === 'loading' ? 'Analizando ruta…' : 'Generar estrategia' }}
            <span aria-hidden="true">→</span>
          </button>
        </div>
        <div v-if="error" class="error-message" role="alert">{{ error }}</div>
      </section>

      <StrategyResults
        v-if="strategy"
        :route="route"
        :strategy="strategy"
        :file="selectedFile"
        :previous="previous"
      />

      <section id="como-funciona" class="how page-width">
        <div class="section-kicker">BAJO EL CAPÓ</div>
        <h2>Datos reales. Decisiones claras.</h2>
        <div class="how-grid">
          <div>
            <span class="how-number">01</span>
            <h3>Tu recorrido</h3>
            <p>El GPX aporta distancia, perfil de elevación y tramos de la ruta.</p>
          </div>
          <div>
            <span class="how-number">02</span>
            <h3>Tu referencia</h3>
            <p>Tu última carrera permite partir de un ritmo que ya conoces.</p>
          </div>
          <div>
            <span class="how-number">03</span>
            <h3>Tu estrategia</h3>
            <p>
              FastAPI consulta el servidor MCP para calcular el plan. Si haces una pregunta, la IA
              elige herramientas MCP para responder.
            </p>
          </div>
        </div>
        <div class="tech-note">
          Las cifras proceden de reglas heurísticas; la IA explica la ruta y no sustituye un plan de
          entrenamiento.
        </div>
      </section>
    </main>
    <footer>
      <div class="page-width footer-content">
        <span class="brand footer-brand">trailio<span class="brand-dot">.</span></span
        ><span>Planifica con cabeza. Corre con ganas.</span><span>Hecho para explorar ↗</span>
      </div>
    </footer>
    <ExplainerDialog ref="explainer" />
  </div>
</template>
