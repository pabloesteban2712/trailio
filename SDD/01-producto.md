# 01 · Producto

## Objetivo

Un corredor carga el GPX de su próxima carrera y aporta distancia y tiempo de una carrera anterior. La app muestra el perfil de la ruta y una estrategia orientativa por tramos.

## Alcance del MVP

- Una pantalla Vue con formulario GPX y referencia de carrera anterior.
- Vídeo explicativo breve, con voz en español y subtítulos, accesible desde «Cómo funciona» y desde la portada móvil.
- Vista de distancia, desnivel, tiempo estimado y consejos por tramos.
- FastAPI consulta un servidor MCP para calcular la estrategia heurística. La interfaz incluye un GPX sintético de ejemplo.
- Asistente de preguntas con IA: el modelo elige herramientas MCP para consultar la ruta y muestra qué herramientas usó. Requiere una clave de API externa.
- Consulta opcional de condiciones meteorológicas actuales estimadas en la salida del GPX. FastAPI llama a una herramienta MCP que consulta Open-Meteo; el agente puede usar la misma herramienta cuando la pregunta trate del tiempo.
- Los consejos muestran cautela: una estimación no sustituye el conocimiento del corredor ni considera clima o estado físico.

## Fuera del MVP

Cuentas de usuario, mapas interactivos, seguimiento GPS en directo, integraciones con relojes, planes de entrenamiento longitudinales, previsión para la fecha de carrera y predicción de rendimiento validada científicamente.

## Criterios de aceptación

1. El usuario puede cargar un GPX válido y ve distancia y desnivel; un archivo inválido muestra un error claro.
2. Distancia y tiempo anteriores deben ser positivos.
3. La ruta sintética de ejemplo se analiza automáticamente por FastAPI/MCP sin subir un archivo propio.
4. La estrategia siempre envía el GPX a FastAPI y presenta la respuesta del contrato.
5. Si FastAPI falla, la interfaz muestra el error sin inventar resultados.
6. La interfaz es usable en móvil y escritorio.
7. La estrategia llama al servidor MCP y devuelve sus datos estructurados.
8. Sin clave de IA, la estrategia sigue disponible y las preguntas muestran un error claro.
9. Con un modelo configurado, la respuesta a una pregunta incluye las herramientas MCP consultadas.
10. El usuario puede consultar temperatura, viento y precipitación actuales estimados en la salida del GPX; la interfaz muestra hora, fuente y que el dato no representa toda la ruta.
11. Si Open-Meteo falla, la estrategia sigue disponible y la consulta de clima muestra un error claro.
12. El vídeo se abre en un diálogo con controles, subtítulos y cierre por botón o Escape.
