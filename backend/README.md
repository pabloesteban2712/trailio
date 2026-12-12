# Backend Trailio

FastAPI valida el GPX y consulta en memoria un servidor MCP local. La herramienta
`prepare_route` calcula la estrategia heurística. Un asistente de IA permite
preguntar por la ruta y elige qué herramientas MCP consultar para responder.

## Arranque desde la raíz del proyecto (PowerShell)

```powershell
py -3.12 -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

El entorno utilizado y verificado está en backend/.venv. Las dependencias se
mantienen en backend/requirements.txt; requirements.txt de la raíz lo referencia.

Swagger: http://127.0.0.1:8000/docs
Salud: http://127.0.0.1:8000/health

En otra terminal, ejecutar npm run dev desde frontend. Vite envía /api al puerto
8000. En la aplicación, seleccionar **FastAPI + MCP** para usar este backend.
La estrategia funciona sin clave de IA. Para activar las preguntas con IA,
configurar en esa misma terminal `AI_GATEWAY_API_KEY` y, opcionalmente,
`AI_GATEWAY_MODEL` (por defecto `openai/gpt-4o-mini`). No guardar la clave en el proyecto.

`POST /api/strategy` calcula cifras y consejos heurísticos mediante MCP.
`POST /api/ask` usa un modelo que consulta herramientas MCP; devuelve
`answer`, `toolsUsed` y `model`. Requiere una clave de Vercel AI Gateway.
`POST /api/weather` recibe el GPX y usa la herramienta MCP `weather_at_start`
para consultar Open-Meteo. Devuelve condiciones actuales estimadas solo para
la salida; no requiere clave de AI Gateway ni modifica la estrategia.

## Pruebas

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

## Organización

- main.py: formulario HTTP, lectura limitada del archivo y errores.
- mcp_server.py: herramientas MCP sin estado compartido.
- mcp_client.py: transporte MCP y resultados estructurados.
- agent.py: orquestación del modelo y límite de llamadas a herramientas.
- gpx.py: XML, coordenadas, Haversine, desnivel y división en tramos.
- weather.py: cliente HTTP y validación de datos meteorológicos de Open-Meteo.
- strategy.py: estimación y consejos deterministas.
- models.py: contratos de datos y validación de la respuesta.

Se aceptan GPX 1.0, 1.1 y sin namespace con tracks trk/trkseg/trkpt.
No se unen segmentos discontinuos. Los GPX de solo rutas rte o waypoints wpt
se rechazan. El límite es 4 MiB (4 * 1024 * 1024 bytes), 50 000 puntos y al menos
un metro de recorrido. Las altitudes ausentes interrumpen la suma de desnivel;
se advierte que el resultado es parcial. Una altitud presente pero inválida se
rechaza. Los puntos estacionarios no añaden desnivel. XML con DTD/entidades
no está permitido.

El desnivel es bruto, sin filtrado del ruido GPS. Se forman aproximadamente
cinco tramos por distancia, respetando los cortes del GPX. En aristas largas
se interpola el desnivel proporcionalmente. Se usa el ritmo previo, se suma
un equivalente de 1 km por cada 100 m de subida, se limita la ventaja de
bajada al 15% y se aplica un 8% de margen al primer tramo. Los tiempos se
conservan como minutos decimales; el tiempo total se redondea una sola vez.
Estas reglas son orientativas y no son una predicción validada.
