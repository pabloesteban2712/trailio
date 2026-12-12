# 03 · Implementación

## Responsabilidades actuales

| Módulo | Responsabilidad |
| --- | --- |
| frontend/src/App.vue | Coordina el formulario GPX, la referencia y la petición de estrategia. |
| frontend/src/components/StrategyResults.vue | Presenta métricas, perfil y tramos de la estrategia. |
| frontend/src/components/WeatherCard.vue | Consulta y muestra el tiempo actual en la salida. |
| frontend/src/components/AgentCard.vue | Envía preguntas al agente y muestra su respuesta. |
| frontend/src/components/ExplainerDialog.vue | Reproduce el vídeo explicativo y gestiona su diálogo. |
| frontend/src/style.css | Estilos compartidos de la página. |
| frontend/src/lib/gpx.js | Valida el GPX para la vista previa local y respeta los cortes entre segmentos. |
| frontend/src/lib/reference.js | Validación de la carrera anterior. |
| frontend/src/lib/api.js | Petición HTTP y mensajes de error 400/422. |
| backend/main.py | Validar el formulario y exponer los endpoints HTTP. |
| backend/mcp_server.py | Publicar herramientas MCP de estrategia y consulta. |
| backend/mcp_client.py | Abrir el cliente MCP en memoria y validar resultados. |
| backend/agent.py | Orquestar el modelo y las llamadas a herramientas MCP. |
| backend/gpx.py | Leer GPX, validar coordenadas, calcular distancia y desnivel, formar tramos. |
| backend/weather.py | Consultar y validar la respuesta de Open-Meteo. |
| backend/strategy.py | Estimar tiempos y explicar los tramos con reglas explícitas. |
| backend/models.py | Contratos de datos y respuesta HTTP. |
| backend/tests/test_backend.py | Verificación de métricas, errores y flujo HTTP. |
| frontend/tests/route.test.js | Verificación de métricas GPX locales y validación de la referencia. |
| frontend/public/como-funciona.* | Vídeo narrado, póster y subtítulos estáticos. |
| scripts/build_explainer.py | Generación del vídeo a partir de capturas, guion y voz. |

## Estado

El backend devuelve 200 con una estrategia heurística calculada por el servidor
MCP. La pregunta libre usa un modelo externo que elige herramientas MCP.
La consulta opcional de clima llama mediante MCP a `weather_at_start`, que
obtiene condiciones actuales estimadas de Open-Meteo para la salida del GPX.
Sin `AI_GATEWAY_API_KEY`, la estrategia sigue operativa y el endpoint de preguntas
devuelve 503. La heurística no se presenta como predicción de IA.

El despliegue usa un proyecto Vercel con dos Services: Vue en `/` y FastAPI
en `/api/*` (más `/health`). `vercel.toml` define las rutas. El navegador usa
URLs relativas y el modelo accede a Vercel AI Gateway solo desde FastAPI.
El vídeo se entrega como MP4 con subtítulos VTT desde el mismo frontend; la
reproducción no llama a la API de IA.

## Verificación

Desde la raíz, usar backend/.venv y las instrucciones de backend/README.md.
Ejecutar python -m unittest discover -s backend/tests -v con ese intérprete.
En frontend, ejecutar npm test, npm run format:check y npm run build.
Para Python, ejecutar ruff check backend scripts y ruff format --check backend scripts.

La interfaz descarta respuestas asíncronas anteriores cuando cambia el GPX o
la referencia. El perfil no dibuja datos ausentes ni conecta tramos discontinuos.

La suite cubre Haversine, desnivel, cortes entre segmentos, namespaces,
altitudes ausentes, archivos y referencias inválidos, contrato HTTP y GPX de
ejemplo. La integración MCP se verifica mediante la API y pruebas del cliente.
