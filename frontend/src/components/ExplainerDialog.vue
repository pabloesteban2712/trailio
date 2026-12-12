<script setup>
import { ref } from 'vue'

const dialog = ref(null)
const video = ref(null)

function open() {
  if (!dialog.value.open) dialog.value.showModal()
  video.value?.play().catch(() => video.value?.focus())
}

function close() {
  dialog.value?.close()
}

function reset() {
  if (!video.value) return
  video.value.pause()
  video.value.currentTime = 0
}

defineExpose({ open })
</script>

<template>
  <dialog ref="dialog" class="explainer-dialog" aria-labelledby="explainer-title" @close="reset">
    <div class="explainer-header">
      <div>
        <span>TRAILIO · EN UN MINUTO</span>
        <h2 id="explainer-title">Cómo funciona Trailio</h2>
      </div>
      <button type="button" class="explainer-close" aria-label="Cerrar vídeo" @click="close">
        ×
      </button>
    </div>
    <video
      ref="video"
      controls
      playsinline
      preload="metadata"
      poster="/como-funciona-poster.jpg"
      width="1280"
      height="720"
    >
      <source src="/como-funciona.mp4" type="video/mp4" />
      <track kind="captions" src="/como-funciona.vtt" srclang="es" label="Español" default />
      Tu navegador no permite reproducir este vídeo.
    </video>
    <p>
      Del GPX y tu carrera anterior a un plan orientativo por tramos, con consultas al asistente y
      al tiempo actual en la salida.
    </p>
  </dialog>
</template>

<style scoped>
.explainer-dialog {
  width: min(940px, calc(100vw - 28px));
  max-height: calc(100vh - 28px);
  border: 0;
  border-radius: 12px;
  padding: 20px;
  background: #f6f7f1;
  color: #193c2b;
  box-shadow: 0 24px 80px #071a12aa;
}
.explainer-dialog::backdrop {
  background: #071a12c9;
}
.explainer-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 14px;
}
.explainer-header span {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.16em;
  color: #628c57;
}
.explainer-header h2 {
  font:
    700 26px Outfit,
    sans-serif;
  letter-spacing: -0.04em;
  margin: 4px 0 0;
}
.explainer-close {
  width: 34px;
  height: 34px;
  flex: none;
  border: 1px solid #dce5d8;
  border-radius: 50%;
  background: #fff;
  color: #193c2b;
  font-size: 25px;
  line-height: 1;
}
.explainer-close:hover,
.explainer-close:focus-visible {
  background: #e8f1df;
}
.explainer-dialog video {
  display: block;
  width: 100%;
  height: auto;
  max-height: calc(100vh - 190px);
  aspect-ratio: 16/9;
  background: #102d20;
  border-radius: 7px;
  object-fit: contain;
}
.explainer-dialog p {
  font-size: 12px;
  line-height: 1.5;
  color: #687b69;
  margin: 13px 0 0;
}
@media (max-width: 640px) {
  .explainer-dialog {
    padding: 12px;
  }
  .explainer-header h2 {
    font-size: 21px;
  }
  .explainer-dialog p {
    font-size: 11px;
  }
}
</style>
