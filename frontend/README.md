# Trailio · frontend

Interfaz Vue 3 + Vite para preparar una estrategia de carrera de trail a partir de un GPX y una carrera anterior.

## Arranque

```bash
npm install
npm run dev
```

Abre la URL que muestra Vite. `npm run build` genera la versión de producción.

## Modos

- **Demo local:** calcula una estimación orientativa en el navegador. Arranca con una ruta de ejemplo y funciona sin backend. No usa IA ni MCP.
- **FastAPI + MCP:** envía el GPX y los datos anteriores a `POST /api/strategy`. FastAPI consulta un servidor MCP. El panel «Pregunta a tu ruta» utiliza `POST /api/ask` y requiere `OPENAI_API_KEY` en el backend; muestra las herramientas llamadas por el modelo.

La ruta de ejemplo es sintética y sirve solo para enseñar la interfaz. Las estimaciones no son recomendaciones de entrenamiento ni predicciones validadas.
