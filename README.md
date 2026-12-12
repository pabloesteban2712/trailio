# Trailio · MVP de trail con Vue, FastAPI, MCP e IA

## Qué hace

Carga un GPX y la distancia y tiempo de una carrera anterior. FastAPI usa
herramientas MCP en memoria y `prepare_route` para calcular una estrategia
heurística. La ruta sintética de ejemplo se analiza con MCP al abrir la app. Puedes hacer una pregunta sobre la ruta: un modelo de
Vercel AI Gateway elige herramientas MCP y devuelve una respuesta con `toolsUsed`.
Un botón consulta mediante MCP las condiciones actuales
estimadas por Open-Meteo en el primer punto del GPX. El agente puede usar la
misma herramienta cuando le preguntan por el tiempo.

La estrategia calculada no es una predicción de IA. La IA interviene solo en las
preguntas y no modifica las cifras de distancia, desnivel o ritmo.
El clima mostrado corresponde a la salida y a la hora indicada, no a toda la
ruta ni a la fecha de la próxima carrera.
El enlace «Cómo funciona» abre un vídeo narrado en español, con capturas de la
app y subtítulos. El MP4 se sirve como archivo estático y no genera contenido
nuevo ni consume la clave de IA durante la reproducción.

## Arrancar en Windows PowerShell

Desde la raíz `APP TRAIL`:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

En otra terminal:

```powershell
cd frontend
npm install
npm run dev
```

Para responder preguntas con el modelo, antes de arrancar FastAPI configura
`AI_GATEWAY_API_KEY` en esa terminal. Opcionalmente configura `AI_GATEWAY_MODEL`;
por defecto se usa `openai/gpt-4o-mini`. La clave no debe guardarse en el código.

## Desplegar en Vercel

Crea **un proyecto Vercel** desde la raíz del repositorio. Selecciona el
framework **Services** y deja Root Directory en la raíz. `vercel.toml` define
dos servicios dentro del mismo despliegue: Vue en `/` y FastAPI en `/api/*`.
Añade `AI_GATEWAY_API_KEY` en las variables del proyecto y, si quieres cambiar
el modelo, `AI_GATEWAY_MODEL`. Despliega una sola vez y comprueba
`https://<proyecto>.vercel.app/health` y la página principal.

El navegador usa rutas relativas `/api/...` en el mismo dominio, así que no
necesita URL adicional ni CORS. La clave permanece en el backend. Cada petición
usa MCP en memoria con su propia estrategia; no hay servidor MCP público ni
proceso persistente. Los previews también usan su propio dominio único.

La herramienta `weather_at_start` consulta la API de
[Open-Meteo](https://open-meteo.com/en/docs) sin clave. Su API gratuita exige
atribución y está limitada a uso no comercial según sus
[condiciones](https://open-meteo.com/en/terms). Un fallo de Open-Meteo no impide
generar la estrategia.

Si una pregunta devuelve un aviso de créditos gratuitos, entra en **AI Gateway**
en Vercel y configura el método de pago que solicita tu cuenta. La estrategia
GPX sigue funcionando sin IA.

## Verificar

```powershell
.\backend\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

```powershell
cd frontend
npm test
npm run build
```

La prueba del agente usa un modelo simulado y herramientas MCP reales. Para
probar la respuesta de IA en vivo se necesita una clave API válida.

El formato del frontend se comprueba con `npm run format:check`. Para revisar
el formato y los imports Python, instala `requirements-dev.txt` y ejecuta
`ruff check backend scripts` y `ruff format --check backend scripts`.

El alcance y los contratos están en [SDD](SDD/README.md).
