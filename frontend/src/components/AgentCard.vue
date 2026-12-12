<script setup>
import { ref } from 'vue'
import { requestAnswer } from '../lib/api'

const props = defineProps({
  file: { type: File, required: true },
  previous: { type: Object, required: true },
})

const question = ref('¿En qué tramo debo reservar más energía?')
const answer = ref(null)
const error = ref('')
const loading = ref(false)

async function askAgent() {
  if (!question.value.trim() || loading.value) return
  loading.value = true
  error.value = ''
  answer.value = null

  try {
    answer.value = await requestAnswer(props.file, { ...props.previous }, question.value.trim())
  } catch (issue) {
    error.value = issue.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <article class="agent-card">
    <div class="agent-heading">
      <div>
        <span class="section-kicker">ASISTENTE DE CARRERA</span>
        <h3>Pregunta a tu ruta</h3>
      </div>
      <span class="agent-pill">IA + herramientas MCP</span>
    </div>
    <p>
      Haz una pregunta concreta. El agente consultará los datos de tu recorrido antes de responder.
    </p>
    <form class="agent-form" @submit.prevent="askAgent">
      <label class="visually-hidden" for="route-question">Tu pregunta sobre la ruta</label
      ><input
        id="route-question"
        v-model="question"
        maxlength="500"
        placeholder="¿Dónde debería reservar energía?"
      /><button type="submit" :disabled="loading || !question.trim()">
        {{ loading ? 'Consultando…' : 'Preguntar' }}
      </button>
    </form>
    <div v-if="error" class="error-message" role="alert">{{ error }}</div>
    <div v-if="answer" class="agent-answer">
      <strong>Respuesta</strong>
      <p>{{ answer.answer }}</p>
      <small>Herramientas MCP consultadas: {{ answer.toolsUsed.join(', ') }}</small>
    </div>
  </article>
</template>

<style scoped>
.agent-card {
  margin-top: 28px;
  padding: 27px 30px;
  background: #fff;
  border: 1px solid #dfe8db;
  border-radius: 8px;
}
.agent-heading {
  display: flex;
  align-items: start;
  justify-content: space-between;
  gap: 15px;
}
.agent-heading h3 {
  font:
    700 27px Outfit,
    sans-serif;
  letter-spacing: -0.04em;
  margin: 7px 0;
}
.agent-pill {
  font-size: 10px;
  font-weight: 800;
  color: #39734e;
  background: #e8f3e5;
  padding: 9px 12px;
  border-radius: 99px;
  white-space: nowrap;
}
.agent-card > p {
  font-size: 12px;
  color: #798b7c;
  line-height: 1.6;
  margin: 8px 0 17px;
}
.agent-form {
  display: flex;
  gap: 9px;
}
.agent-form input {
  flex: 1;
  min-width: 0;
  border: 1px solid #dce5d8;
  border-radius: 5px;
  padding: 12px 14px;
  outline: none;
}
.agent-form input:focus {
  border-color: #80aa74;
}
.agent-form button {
  border: 0;
  background: #193c2b;
  color: #fff;
  border-radius: 5px;
  padding: 0 20px;
  font-weight: 700;
  font-size: 12px;
}
.agent-form button:disabled {
  opacity: 0.55;
}
.agent-answer {
  margin-top: 18px;
  border-left: 3px solid #88b76f;
  padding: 5px 0 5px 15px;
}
.agent-answer strong {
  font-size: 11px;
  color: #3d6c48;
}
.agent-answer p {
  font-size: 14px;
  line-height: 1.65;
  margin: 8px 0;
}
.agent-answer small {
  font-size: 10px;
  color: #839585;
}
@media (max-width: 640px) {
  .agent-card {
    padding: 21px;
  }
  .agent-heading {
    flex-direction: column;
  }
  .agent-form {
    flex-direction: column;
  }
  .agent-form button {
    padding: 13px;
  }
}
</style>
