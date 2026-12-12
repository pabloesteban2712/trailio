<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { parseGpx, routeMetrics } from './lib/gpx'
import { validatePrevious } from './lib/reference'
import { requestStrategy, requestAnswer, requestWeather } from './lib/api'

const previous = reactive({ distance: '18', hours: '2', minutes: '24' })
const route = ref(null)
const strategy = ref(null)
const selectedFile = ref(null)
const fileName = ref('Sierra de Guadarrama · ruta de ejemplo')
const status = ref('ready')
const error = ref('')
const dragging = ref(false)
const input = ref(null)
const question = ref('¿En qué tramo debo reservar más energía?')
const aiAnswer = ref(null)
const aiError = ref('')
const aiLoading = ref(false)
const weather = ref(null)
const weatherError = ref('')
const weatherLoading = ref(false)
const explainerDialog = ref(null)
const explainerVideo = ref(null)
let routeRevision = 0
let agentRevision = 0
let weatherRevision = 0
let fileLoadRevision = 0

function invalidateResults() {
  routeRevision += 1
  agentRevision += 1
  weatherRevision += 1
  strategy.value = null
  aiAnswer.value = null
  aiError.value = ''
  aiLoading.value = false
  weather.value = null
  weatherError.value = ''
  weatherLoading.value = false
  error.value = ''
  status.value = 'ready'
}

watch([() => previous.distance, () => previous.hours, () => previous.minutes],
  invalidateResults, { flush: 'sync' })

const profileHasGaps = computed(() => route.value?.points.some(
  (point, index) => index > 0 && point.segment !== route.value.points[index - 1].segment) ?? false)

const profilePath = computed(() => {
  if (!route.value || route.value.missingElevation) return ''
  const allPoints = route.value.points
  const step = Math.max(1, Math.floor(allPoints.length / 80))
  const points = allPoints.filter((point, index) => index % step === 0 ||
    index === allPoints.length - 1 ||
    (index > 0 && point.segment !== allPoints[index - 1].segment) ||
    (index < allPoints.length - 1 && point.segment !== allPoints[index + 1].segment))
  if (points.length < 2) return ''
  const elevations = points.map((point) => point.ele)
  const low = Math.min(...elevations) - 30
  const range = Math.max(80, Math.max(...elevations) - low)
  return points.map((point, index) => `${index === 0 || point.segment !== points[index - 1].segment ? 'M' : 'L'} ${(point.distance / route.value.distance * 600).toFixed(1)} ${(132 - (point.ele - low) / range * 108).toFixed(1)}`).join(' ')
})

function openExplainer() {
  if (!explainerDialog.value?.open) explainerDialog.value?.showModal()
  explainerVideo.value?.play().catch(() => { /* Controls remain available. */ })
}

function closeExplainer() {
  explainerDialog.value?.close()
}

function resetExplainer() {
  if (!explainerVideo.value) return
  explainerVideo.value.pause()
  explainerVideo.value.currentTime = 0
}

function showError(message) {
  error.value = message
  status.value = 'error'
}

async function loadFile(file) {
  if (!file) return
  const requestId = ++fileLoadRevision
  if (!file.name.toLowerCase().endsWith('.gpx')) return showError('Selecciona un archivo con extensión .gpx.')
  if (file.size > 4 * 1024 * 1024) return showError('El GPX debe ocupar menos de 4 MiB.')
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

function onDrop(event) {
  dragging.value = false
  loadFile(event.dataTransfer?.files?.[0])
}

async function generate({ scrollToResults = true } = {}) {
  if (!route.value) return showError('Sube un GPX para empezar.')
  invalidateResults()
  const requestId = routeRevision
  const file = selectedFile.value
  const reference = { ...previous }
  error.value = ''
  status.value = 'loading'
  try {
    validatePrevious(reference)
    const result = await requestStrategy(file, reference)
    if (requestId !== routeRevision) return
    strategy.value = result
    aiAnswer.value = null
    weather.value = null
    weatherError.value = ''
    status.value = 'done'
    if (scrollToResults) document.getElementById('results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  } catch (issue) {
    if (requestId === routeRevision) showError(issue.message)
  }
}

async function askAgent() {
  if (!selectedFile.value || !question.value.trim() || aiLoading.value) return
  const requestId = ++agentRevision
  const file = selectedFile.value
  const reference = { ...previous }
  aiLoading.value = true
  aiError.value = ''
  aiAnswer.value = null
  try {
    const answer = await requestAnswer(file, reference, question.value.trim())
    if (requestId === agentRevision) aiAnswer.value = answer
  } catch (issue) {
    if (requestId === agentRevision) aiError.value = issue.message
  } finally {
    if (requestId === agentRevision) aiLoading.value = false
  }
}

async function loadWeather() {
  if (!selectedFile.value || weatherLoading.value) return
  const requestId = ++weatherRevision
  const file = selectedFile.value
  weatherLoading.value = true
  weatherError.value = ''
  weather.value = null
  try {
    const current = await requestWeather(file)
    if (requestId === weatherRevision) weather.value = current
  } catch (issue) {
    if (requestId === weatherRevision) weatherError.value = issue.message
  } finally {
    if (requestId === weatherRevision) weatherLoading.value = false
  }
}

onMounted(async () => {
  const requestId = fileLoadRevision
  try {
    const response = await fetch('/demo-route.gpx')
    if (!response.ok) return
    const xml = await response.text()
    if (requestId !== fileLoadRevision || selectedFile.value) return
    route.value = routeMetrics(parseGpx(xml))
    selectedFile.value = new File([xml], 'demo-route.gpx', { type: 'application/gpx+xml' })
    await generate({ scrollToResults: false })
  } catch { /* The user can upload their own route. */ }
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="#inicio" aria-label="Trailio, inicio">
        <span class="brand-mark"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M4 23 12 9l5 8 4-6 7 12H4Z" fill="none" stroke="currentColor" stroke-width="2.7" stroke-linejoin="round"/><circle cx="23" cy="7" r="2" fill="currentColor"/></svg></span>
        <span>trailio<span class="brand-dot">.</span></span>
      </a>
      <nav class="top-nav" aria-label="Navegación principal">
        <a href="#planificador">Planificador</a>
        <button type="button" class="nav-video-button" @click="openExplainer">Cómo funciona</button>
      </nav>
      <a class="repo-link" href="https://github.com/pabloesteban2712/trailio" target="_blank" rel="noopener noreferrer" aria-label="Ver el repositorio de Trailio en GitHub" title="Ver código en GitHub">
        <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 0C5.37 0 0 5.373 0 12c0 5.303 3.438 9.8 8.205 11.385.6.111.82-.261.82-.577v-2.234c-3.338.726-4.043-1.416-4.043-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.09-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.108-.775.418-1.304.762-1.604-2.665-.304-5.466-1.333-5.466-5.93 0-1.31.469-2.381 1.236-3.221-.124-.303-.536-1.524.117-3.176 0 0 1.008-.323 3.301 1.23a11.535 11.535 0 0 1 6.01 0c2.291-1.553 3.297-1.23 3.297-1.23.655 1.652.243 2.873.12 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.803 5.624-5.475 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.216.694.825.576C20.565 21.796 24 17.301 24 12c0-6.627-5.373-12-12-12z"/></svg>
      </a>
      <span class="top-pill"><span class="live-dot"></span> Made with FastAPI · Vue · AI · MCP for BASF × TRG</span>
    </header>

    <main id="inicio">
      <section class="hero page-width">
        <div class="hero-copy">
          <div class="eyebrow"><span class="eyebrow-line"></span> TU PRÓXIMA CARRERA EMPIEZA AQUÍ</div>
          <h1>Corre el terreno.<br /><em>Conoce tu ritmo.</em></h1>
          <p>Convierte el recorrido de tu próxima carrera y tu experiencia anterior en un plan de ritmo claro, tramo a tramo.</p>
          <a class="hero-cta" href="#planificador">Crear mi estrategia <span aria-hidden="true">↗</span></a>
          <button type="button" class="hero-video-link" @click="openExplainer"><span aria-hidden="true">▶</span> Ver cómo funciona</button>
          <div class="hero-foot"><span class="tiny-avatars">↗</span> Un plan para tus piernas, no para el corredor promedio.</div>
        </div>
        <div class="hero-art" aria-hidden="true">
          <div class="art-grid"></div>
          <svg class="mountains" viewBox="0 0 680 390" preserveAspectRatio="xMidYMax slice"><defs><linearGradient id="mountainGradient" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9bcab3"/><stop offset="1" stop-color="#2e664c"/></linearGradient></defs><path d="M0 390V280l105-116 76 72 108-157 73 90 83-126 103 151 52-56 80 94v158Z" fill="#396f55" opacity=".55"/><path d="M0 390V335l130-140 50 40 122-118 87 90 68-56 92 94 48-30 83 92v83Z" fill="url(#mountainGradient)"/><path d="M0 390V351l130-140 50 40 122-118 87 90 68-56 92 94 48-30 83 92" fill="none" stroke="#d7f0dc" stroke-width="2" opacity=".4"/></svg>
          <div class="art-card"><span class="art-card-label">PRÓXIMA AVENTURA</span><strong>La ruta está lista.</strong><span>¿Y tú?</span><div class="art-card-line"><span></span></div></div>
          <div class="art-coordinate">40°48' N &nbsp; 4°01' W<br/>SIERRA DE GUADARRAMA</div>
          <div class="art-number">01 / 04</div>
        </div>
      </section>

      <section id="planificador" class="workspace page-width">
        <div class="section-heading"><div><div class="section-kicker">EL PLANIFICADOR</div><h2>Traza tu estrategia</h2><p>Dos datos de entrada. Una carrera mejor preparada.</p></div><div class="step-counter"><strong>01</strong><span>/</span> 02</div></div>

        <div class="input-grid">
          <article class="panel route-panel">
            <div class="panel-heading"><div class="panel-icon">⌁</div><div><span class="panel-label">PASO 01</span><h3>Tu próxima ruta</h3></div></div>
            <p class="panel-copy">Sube el recorrido GPX de la carrera que quieres preparar.</p>
            <input ref="input" class="visually-hidden" type="file" accept=".gpx,application/gpx+xml" @change="loadFile($event.target.files?.[0]); $event.target.value = ''" />
            <div class="drop-zone" :class="{ dragging }" role="button" tabindex="0" aria-label="Seleccionar archivo GPX" @click="input?.click()" @keydown.enter="input?.click()" @keydown.space.prevent="input?.click()" @dragover.prevent="dragging = true" @dragleave.prevent="dragging = false" @drop.prevent="onDrop">
              <div class="upload-icon">↥</div><strong>Arrastra tu archivo GPX aquí</strong><span>o <u>explora tus archivos</u></span><small>Formato .gpx · máximo 4 MiB</small>
            </div>
            <div v-if="route" class="file-chip"><span class="file-symbol">✓</span><div><strong>{{ fileName }}</strong><small>{{ route.distance.toFixed(1) }} km · +{{ Math.round(route.ascent) }} m</small></div><span class="file-state">CARGADO</span></div>
          </article>

          <article class="panel history-panel">
            <div class="panel-heading"><div class="panel-icon">◷</div><div><span class="panel-label">PASO 02</span><h3>Tu última carrera</h3></div></div>
            <p class="panel-copy">Una referencia real para adaptar las estimaciones a tu ritmo.</p>
            <div class="form-fields"><label>Distancia recorrida <div class="field"><input v-model="previous.distance" type="number" min="0.1" step="0.1" inputmode="decimal" /><span>km</span></div></label><div class="time-label">Tiempo total</div><div class="time-fields"><label class="field"><input v-model="previous.hours" type="number" min="0" max="99" inputmode="numeric" aria-label="Horas" /><span>h</span></label><label class="field"><input v-model="previous.minutes" type="number" min="0" max="59" inputmode="numeric" aria-label="Minutos" /><span>min</span></label></div></div>
            <div class="history-hint"><span>✦</span> No necesitas un reloj GPS ni datos complicados para empezar.</div>
          </article>
        </div>

        <div class="action-bar"><button class="generate-button" type="button" :disabled="status === 'loading'" @click="generate()">{{ status === 'loading' ? 'Analizando ruta…' : 'Generar estrategia' }} <span aria-hidden="true">→</span></button></div>
        <div v-if="error" class="error-message" role="alert">{{ error }}</div>
      </section>

      <section v-if="strategy" id="results" class="results page-width">
        <div class="results-top"><div><div class="section-kicker">TU HOJA DE RUTA</div><h2>La montaña, a tu ritmo.</h2><p>Una lectura práctica de lo que viene.</p></div><div class="result-badge"><span class="live-dot"></span>ANÁLISIS MCP</div></div>
        <div class="metric-grid"><div class="metric"><span>DISTANCIA</span><strong>{{ Number(strategy.distanceKm).toFixed(1) }} <small>km</small></strong></div><div class="metric"><span>DESNIVEL POSITIVO</span><strong>+{{ Math.round(strategy.ascentM) }} <small>m</small></strong></div><div class="metric"><span>TIEMPO ESTIMADO</span><strong class="metric-time">{{ strategy.estimatedTime }}</strong></div></div>
        <div class="results-grid"><article class="profile-card"><div class="card-title"><div><span>PERFIL DE LA RUTA</span><h3>Cada metro cuenta</h3></div><span class="card-icon">⌁</span></div><div class="profile-plot"><svg v-if="profilePath" viewBox="0 0 600 145" preserveAspectRatio="none" role="img" aria-label="Perfil de elevación de la ruta"><defs><linearGradient id="profileFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b5e5bb" stop-opacity=".8"/><stop offset="1" stop-color="#b5e5bb" stop-opacity="0"/></linearGradient></defs><path v-if="!profileHasGaps" :d="`${profilePath} L 600 145 L 0 145 Z`" fill="url(#profileFill)"/><path :d="profilePath" fill="none" stroke="#d6ef8d" stroke-width="3" vector-effect="non-scaling-stroke"/></svg><div v-else class="no-profile">{{ route?.missingElevation ? 'GPX con altitudes incompletas' : 'GPX sin datos de elevación' }}</div></div><div class="plot-axis"><span>KM 0</span><span>{{ Number(strategy.distanceKm).toFixed(1) }} KM</span></div><div class="profile-tip"><span>↗</span><p>Usa el perfil para anticipar las subidas y repartir el esfuerzo antes de llegar a ellas.</p></div></article>
          <article class="focus-card"><span class="focus-eyebrow">EL CONSEJO CLAVE</span><div class="focus-symbol">✳</div><h3>La salida define<br />el final.</h3><p>Guarda energía al principio. Una carrera bien medida empieza con paciencia, especialmente si el desnivel llega más adelante.</p><div class="focus-footer">ESTRATEGIA &gt; IMPULSO <span>↗</span></div></article></div>
        <div class="segments-heading"><div><span class="section-kicker">TRAMO A TRAMO</span><h3>Tu carrera, por partes</h3></div><span>{{ strategy.segments?.length ?? 0 }} TRAMOS ANALIZADOS</span></div>
        <div class="segments"><article v-for="segment in strategy.segments" :key="segment.number" class="segment"><div class="segment-index">{{ String(segment.number).padStart(2, '0') }}</div><div class="segment-main"><div class="segment-km">KM {{ Number(segment.fromKm).toFixed(2) }} — {{ Number(segment.toKm).toFixed(2) }}</div><h4>{{ segment.title }}</h4><p>{{ segment.advice }}</p></div><div class="segment-stats"><div><span>RITMO ORIENTATIVO</span><strong>{{ segment.pace }} <small>min/km</small></strong></div><div class="grade" :class="segment.type">{{ segment.elevationChange >= 0 ? '+' : '' }}{{ Math.round(segment.elevationChange) }} m <span>↗</span></div></div></article></div>
        <p class="result-note">{{ strategy.note }}</p>
        <article class="weather-card">
          <div class="weather-heading"><div><span class="section-kicker">HERRAMIENTA MCP EXTERNA</span><h3>Tiempo actual en la salida</h3></div><button type="button" :disabled="weatherLoading" @click="loadWeather">{{ weatherLoading ? 'Consultando…' : 'Consultar Open-Meteo' }}</button></div>
          <p>Consulta las condiciones actuales estimadas en el primer punto del GPX.</p>
          <div v-if="weatherError" class="error-message" role="alert">{{ weatherError }}</div>
          <div v-if="weather" class="weather-result"><strong>{{ Number(weather.temperatureC).toFixed(1) }} °C</strong><span>Viento {{ Number(weather.windSpeedKmh).toFixed(1) }} km/h</span><span>Precipitación {{ Number(weather.precipitationMm).toFixed(1) }} mm en {{ weather.intervalMinutes }} min</span><small>{{ weather.timeLocal.replace('T', ' ') }} · {{ weather.timezone }} · Datos: <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Open-Meteo</a>. Dato de la salida, no de toda la ruta ni de la fecha de carrera.</small></div>
        </article>
        <article class="agent-card">
          <div class="agent-heading"><div><span class="section-kicker">ASISTENTE DE CARRERA</span><h3>Pregunta a tu ruta</h3></div><span class="agent-pill">IA + herramientas MCP</span></div>
          <p>Haz una pregunta concreta. El agente consultará los datos de tu recorrido antes de responder.</p>
          <form class="agent-form" @submit.prevent="askAgent"><label class="visually-hidden" for="route-question">Tu pregunta sobre la ruta</label><input id="route-question" v-model="question" maxlength="500" placeholder="¿Dónde debería reservar energía?" /><button type="submit" :disabled="aiLoading || !question.trim()">{{ aiLoading ? 'Consultando…' : 'Preguntar' }}</button></form>
          <div v-if="aiError" class="error-message" role="alert">{{ aiError }}</div>
          <div v-if="aiAnswer" class="agent-answer"><strong>Respuesta</strong><p>{{ aiAnswer.answer }}</p><small>Herramientas MCP consultadas: {{ aiAnswer.toolsUsed.join(', ') }}</small></div>
        </article>
      </section>

      <section id="como-funciona" class="how page-width"><div class="section-kicker">BAJO EL CAPÓ</div><h2>Datos reales. Decisiones claras.</h2><div class="how-grid"><div><span class="how-number">01</span><h3>Tu recorrido</h3><p>El GPX aporta distancia, perfil de elevación y tramos de la ruta.</p></div><div><span class="how-number">02</span><h3>Tu referencia</h3><p>Tu última carrera permite partir de un ritmo que ya conoces.</p></div><div><span class="how-number">03</span><h3>Tu estrategia</h3><p>FastAPI consulta el servidor MCP para calcular el plan. Si haces una pregunta, la IA elige herramientas MCP para responder.</p></div></div><div class="tech-note">Las cifras proceden de reglas heurísticas; la IA explica la ruta y no sustituye un plan de entrenamiento.</div></section>
    </main>
    <footer><div class="page-width footer-content"><span class="brand footer-brand">trailio<span class="brand-dot">.</span></span><span>Planifica con cabeza. Corre con ganas.</span><span>Hecho para explorar ↗</span></div></footer>
    <dialog ref="explainerDialog" class="explainer-dialog" aria-labelledby="explainer-title" @close="resetExplainer">
      <div class="explainer-header">
        <div><span>TRAILIO · EN UN MINUTO</span><h2 id="explainer-title">Cómo funciona Trailio</h2></div>
        <button type="button" class="explainer-close" aria-label="Cerrar vídeo" @click="closeExplainer">×</button>
      </div>
      <video ref="explainerVideo" controls playsinline preload="metadata" poster="/como-funciona-poster.jpg" width="1280" height="720">
        <source src="/como-funciona.mp4" type="video/mp4" />
        <track kind="captions" src="/como-funciona.vtt" srclang="es" label="Español" default />
        Tu navegador no permite reproducir este vídeo.
      </video>
      <p>Del GPX y tu carrera anterior a un plan orientativo por tramos, con consultas al asistente y al tiempo actual en la salida.</p>
    </dialog>
  </div>
</template>

<style scoped>
.weather-card{margin-top:24px;padding:24px 30px;background:#fff;border:1px solid #dfe8db;border-radius:8px}.weather-heading{display:flex;align-items:center;justify-content:space-between;gap:15px}.weather-heading h3{font:700 23px Outfit,sans-serif;letter-spacing:-.03em;margin:7px 0}.weather-heading button{border:0;background:#193c2b;color:#fff;border-radius:5px;padding:12px 16px;font-weight:700;font-size:12px}.weather-heading button:disabled{opacity:.55}.weather-card>p{font-size:12px;color:#798b7c;line-height:1.6;margin:8px 0 15px}.weather-result{display:flex;align-items:baseline;gap:17px;flex-wrap:wrap;color:#193c2b}.weather-result strong{font:700 27px Outfit,sans-serif}.weather-result span{font-size:12px}.weather-result small{flex-basis:100%;font-size:10px;color:#667d6c;line-height:1.5}.weather-result a{color:#39734e}@media(max-width:640px){.weather-card{padding:21px}.weather-heading{align-items:flex-start;flex-direction:column}.weather-result{gap:9px}}
.agent-card{margin-top:28px;padding:27px 30px;background:#fff;border:1px solid #dfe8db;border-radius:8px}.agent-heading{display:flex;align-items:start;justify-content:space-between;gap:15px}.agent-heading h3{font:700 27px Outfit,sans-serif;letter-spacing:-.04em;margin:7px 0}.agent-pill{font-size:10px;font-weight:800;color:#39734e;background:#e8f3e5;padding:9px 12px;border-radius:99px;white-space:nowrap}.agent-card>p{font-size:12px;color:#798b7c;line-height:1.6;margin:8px 0 17px}.agent-form{display:flex;gap:9px}.agent-form input{flex:1;min-width:0;border:1px solid #dce5d8;border-radius:5px;padding:12px 14px;outline:none}.agent-form input:focus{border-color:#80aa74}.agent-form button{border:0;background:#193c2b;color:#fff;border-radius:5px;padding:0 20px;font-weight:700;font-size:12px}.agent-form button:disabled{opacity:.55}.agent-answer{margin-top:18px;border-left:3px solid #88b76f;padding:5px 0 5px 15px}.agent-answer strong{font-size:11px;color:#3d6c48}.agent-answer p{font-size:14px;line-height:1.65;margin:8px 0}.agent-answer small{font-size:10px;color:#839585}@media(max-width:640px){.agent-card{padding:21px}.agent-heading{flex-direction:column}.agent-form{flex-direction:column}.agent-form button{padding:13px}}
.explainer-dialog{width:min(940px,calc(100vw - 28px));max-height:calc(100vh - 28px);border:0;border-radius:12px;padding:20px;background:#f6f7f1;color:#193c2b;box-shadow:0 24px 80px #071a12aa}
.explainer-dialog::backdrop{background:#071a12c9}
.explainer-header{display:flex;align-items:flex-start;justify-content:space-between;gap:20px;margin-bottom:14px}
.explainer-header span{font-size:10px;font-weight:800;letter-spacing:.16em;color:#628c57}
.explainer-header h2{font:700 26px Outfit,sans-serif;letter-spacing:-.04em;margin:4px 0 0}
.explainer-close{width:34px;height:34px;flex:none;border:1px solid #dce5d8;border-radius:50%;background:#fff;color:#193c2b;font-size:25px;line-height:1}
.explainer-close:hover,.explainer-close:focus-visible{background:#e8f1df}
.explainer-dialog video{display:block;width:100%;height:auto;max-height:calc(100vh - 190px);aspect-ratio:16/9;background:#102d20;border-radius:7px;object-fit:contain}
.explainer-dialog p{font-size:12px;line-height:1.5;color:#687b69;margin:13px 0 0}
@media(max-width:640px){.explainer-dialog{padding:12px}.explainer-header h2{font-size:21px}.explainer-dialog p{font-size:11px}}
</style>
