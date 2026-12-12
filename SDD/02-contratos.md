# 02 · Contratos

## Flujo

Estrategia: `Vue → FastAPI → cliente MCP en memoria → prepare_route → FastAPI → Vue`.

Preguntas: `Vue → FastAPI → modelo IA → herramientas MCP elegidas por el modelo → FastAPI → Vue`.

Clima: `Vue → FastAPI → cliente MCP → weather_at_start → Open-Meteo → Vue`.

Vue no se conecta directamente al servidor MCP; FastAPI es su cliente.

## API HTTP

`POST /api/strategy` con `multipart/form-data`:

| Campo | Tipo | Regla |
| --- | --- | --- |
| `gpx` | archivo `.gpx` | máximo 4 MiB; contiene al menos dos puntos |
| `previous_distance_km` | número | mayor que cero |
| `previous_time_minutes` | número | mayor que cero |

Respuesta `200` (valores numéricos en km, metros y minutos):

```json
{
  "distanceKm": 12.4,
  "ascentM": 560,
  "descentM": 430,
  "estimatedTime": "2 h 15 min",
  "note": "Estimación orientativa...",
  "segments": [
    {
      "number": 1,
      "fromKm": 0,
      "toKm": 3.1,
      "elevationChange": 150,
      "pace": "8:10",
      "minutes": 25,
      "title": "Salida contenida",
      "advice": "Empieza con margen.",
      "type": "climb"
    }
  ]
}
```

Errores:

- `400`: validaciones de la aplicación (GPX inválido, vacío o demasiado grande; distancia o tiempo no finitos o menores o iguales a cero). Formato `{"detail":"Mensaje legible"}`.
- `422`: validación automática de FastAPI cuando falta un campo obligatorio o su valor no puede convertirse al tipo esperado. Se conserva la respuesta estándar de FastAPI, con `detail` como lista de errores; no se añade un manejador de `RequestValidationError`.
- `503`: servidor MCP no disponible; en `/api/ask`, también si falta la clave de IA. Formato `{"detail":"Mensaje legible"}`.
- `502`: el proveedor de IA falló. Formato `{"detail":"Mensaje legible"}`.

`POST /api/ask` recibe los mismos tres campos más `question` (1 a 500 caracteres).
Devuelve `{"answer":"...","toolsUsed":["route_overview"],"model":"..."}`.

`POST /api/weather` recibe solo `gpx` como archivo `.gpx` (máximo 4 MiB).
Devuelve la hora local del dato, latitud y longitud de la salida, temperatura en
°C, viento en km/h, precipitación en mm, intervalo del dato en minutos y
`source: "Open-Meteo"`. El resultado
representa condiciones actuales estimadas por el modelo meteorológico para la
celda próxima a la salida, no la meteorología futura de la carrera ni de toda
la ruta. Si el proveedor no responde o devuelve datos inválidos, devuelve 503.

## Reglas del análisis actual

- Límite: 4 MiB (4 * 1024 * 1024 bytes) y 50 000 puntos. Recorrido mínimo: un metro.
- GPX 1.0, 1.1 o sin namespace; puntos dentro de `trk/trkseg/trkpt`. Los archivos con solo `rte` o `wpt` se rechazan.
- Latitud y longitud finitas y dentro de rango. Las altitudes presentes deben ser finitas.
- No se conectan segmentos discontinuos. Las altitudes ausentes interrumpen la suma de desnivel y generan un aviso de datos parciales.
- Desnivel bruto, sin filtrar ruido GPS; se ignoran diferencias verticales entre puntos estacionarios.
- Los tramos cubren la distancia medida en orden, sin huecos ni solapamientos, respetando los cortes GPX. Se forman aproximadamente cinco tramos por distancia.
- `type`: `climb`, `descent` o `flat`, según pendiente neta superior al 2,5%, inferior al -2,5% o intermedia.
- `minutes` conserva decimales. `estimatedTime` redondea una vez la suma de minutos y se expresa como horas y minutos.
- Heurística y limitaciones detalladas en `backend/README.md`. El modelo de IA no calcula cifras; consulta herramientas MCP para responder preguntas.

## Herramientas MCP implementadas

| Herramienta | Responsabilidad |
| --- | --- |
| `prepare_route` | Analizar GPX, estimar ritmo y preparar la estrategia. |
| `route_overview` | Consultar distancia, desnivel, tiempo y advertencias. |
| `segment_details` | Consultar un tramo concreto. |
| `critical_segments` | Identificar el tramo con más subida y el de mayor tiempo. |
| `weather_at_start` | Consultar Open-Meteo para las condiciones actuales estimadas en las coordenadas de la salida. |

Las herramientas reciben y devuelven datos estructurados. Las herramientas de consulta reciben la estrategia de la petición; no guardan estado global. FastAPI inyecta esa estrategia en las llamadas MCP, mientras el modelo solo elige la herramienta y, para `segment_details`, el número de tramo. El cálculo sigue siendo heurístico.

Para `weather_at_start`, FastAPI inyecta las coordenadas tomadas del GPX validado;
el modelo no decide la URL ni las coordenadas del proveedor. La consulta tiene
timeout y el dato externo no modifica la estrategia heurística.
