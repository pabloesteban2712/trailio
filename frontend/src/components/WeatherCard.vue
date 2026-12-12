<script setup>
import { ref } from 'vue'
import { requestWeather } from '../lib/api'

const props = defineProps({
  file: { type: File, required: true },
})

const weather = ref(null)
const error = ref('')
const loading = ref(false)

async function loadWeather() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  weather.value = null

  try {
    weather.value = await requestWeather(props.file)
  } catch (issue) {
    error.value = issue.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <article class="weather-card">
    <div class="weather-heading">
      <div>
        <span class="section-kicker">HERRAMIENTA MCP EXTERNA</span>
        <h3>Tiempo actual en la salida</h3>
      </div>
      <button type="button" :disabled="loading" @click="loadWeather">
        {{ loading ? 'Consultando…' : 'Consultar Open-Meteo' }}
      </button>
    </div>
    <p>Consulta las condiciones actuales estimadas en el primer punto del GPX.</p>
    <div v-if="error" class="error-message" role="alert">{{ error }}</div>
    <div v-if="weather" class="weather-result">
      <strong>{{ Number(weather.temperatureC).toFixed(1) }} °C</strong
      ><span>Viento {{ Number(weather.windSpeedKmh).toFixed(1) }} km/h</span
      ><span
        >Precipitación {{ Number(weather.precipitationMm).toFixed(1) }} mm en
        {{ weather.intervalMinutes }} min</span
      ><small
        >{{ weather.timeLocal.replace('T', ' ') }} · {{ weather.timezone }} · Datos:
        <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Open-Meteo</a>.
        Dato de la salida, no de toda la ruta ni de la fecha de carrera.</small
      >
    </div>
  </article>
</template>

<style scoped>
.weather-card {
  margin-top: 24px;
  padding: 24px 30px;
  background: #fff;
  border: 1px solid #dfe8db;
  border-radius: 8px;
}
.weather-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
}
.weather-heading h3 {
  font:
    700 23px Outfit,
    sans-serif;
  letter-spacing: -0.03em;
  margin: 7px 0;
}
.weather-heading button {
  border: 0;
  background: #193c2b;
  color: #fff;
  border-radius: 5px;
  padding: 12px 16px;
  font-weight: 700;
  font-size: 12px;
}
.weather-heading button:disabled {
  opacity: 0.55;
}
.weather-card > p {
  font-size: 12px;
  color: #798b7c;
  line-height: 1.6;
  margin: 8px 0 15px;
}
.weather-result {
  display: flex;
  align-items: baseline;
  gap: 17px;
  flex-wrap: wrap;
  color: #193c2b;
}
.weather-result strong {
  font:
    700 27px Outfit,
    sans-serif;
}
.weather-result span {
  font-size: 12px;
}
.weather-result small {
  flex-basis: 100%;
  font-size: 10px;
  color: #667d6c;
  line-height: 1.5;
}
.weather-result a {
  color: #39734e;
}
@media (max-width: 640px) {
  .weather-card {
    padding: 21px;
  }
  .weather-heading {
    align-items: flex-start;
    flex-direction: column;
  }
  .weather-result {
    gap: 9px;
  }
}
</style>
