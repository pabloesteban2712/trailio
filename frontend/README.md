# Trailio · frontend

Interfaz Vue 3 + Vite para preparar una estrategia de carrera de trail a partir de un GPX y una carrera anterior.

## Arranque

```bash
npm install
npm run dev
```

Abre la URL que muestra Vite. `npm run build` genera la versión de producción.

## Funcionamiento

La interfaz carga y analiza por FastAPI una ruta GPX sintética de ejemplo al abrirse.
Al pulsar «Generar estrategia», envía el GPX y la carrera anterior a `POST /api/strategy`. FastAPI consulta el
servidor MCP y devuelve la estrategia. El panel «Pregunta a tu ruta» utiliza
`POST /api/ask` y requiere `AI_GATEWAY_API_KEY` en el backend. La consulta del
tiempo actual en la salida usa `POST /api/weather` y una herramienta MCP externa.

Las estimaciones no son recomendaciones de entrenamiento ni predicciones validadas.
