import logging
import os

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from openai import AuthenticationError, OpenAIError, PermissionDeniedError, RateLimitError

from .agent import answer_question
from .gpx import MAX_GPX_BYTES, analyze_route, route_start
from .mcp_client import MCPToolError, call_tool, prepare_strategy, trail_mcp_client
from .models import AnswerResponse, StrategyResponse, WeatherAtStart
from .strategy import validate_reference

logger = logging.getLogger(__name__)
app = FastAPI(title="Trailio API", version="0.3.0")


def gateway_http_error(error: BaseException) -> HTTPException | None:
    pending = [error]
    seen = set()
    while pending:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, OpenAIError):
            if isinstance(current, AuthenticationError):
                return HTTPException(
                    status_code=503,
                    detail="La clave de AI Gateway no es válida. Revisa AI_GATEWAY_API_KEY en Vercel.",
                )
            if isinstance(current, PermissionDeniedError):
                if "add a credit card" in str(current).lower():
                    return HTTPException(
                        status_code=503,
                        detail="AI Gateway requiere un método de pago en Vercel para activar los créditos gratuitos de esta cuenta.",
                    )
                return HTTPException(
                    status_code=503,
                    detail="AI Gateway ha rechazado el acceso. Revisa los créditos y permisos del proyecto.",
                )
            if isinstance(current, RateLimitError):
                return HTTPException(
                    status_code=429,
                    detail="AI Gateway ha alcanzado el límite de solicitudes. Inténtalo más tarde.",
                )
            return HTTPException(status_code=502, detail="El servicio de IA no pudo responder")
        if isinstance(current, BaseExceptionGroup):
            pending.extend(current.exceptions)
        if current.__cause__ is not None:
            pending.append(current.__cause__)
        if current.__context__ is not None:
            pending.append(current.__context__)
    return None


async def read_gpx_upload(gpx: UploadFile) -> bytes:
    if not gpx.filename or not gpx.filename.lower().endswith(".gpx"):
        raise HTTPException(status_code=400, detail="El archivo debe ser .gpx")
    try:
        contents = await gpx.read(MAX_GPX_BYTES + 1)
        if not contents:
            raise ValueError("El archivo GPX está vacío")
        if len(contents) > MAX_GPX_BYTES:
            raise ValueError("El archivo GPX supera los 4 MiB")
        analyze_route(contents)
        return contents
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except OSError as error:
        logger.exception("No se pudo leer el GPX")
        raise HTTPException(
            status_code=500, detail="No se ha podido leer el archivo GPX"
        ) from error


async def read_inputs(gpx: UploadFile, distance: float, minutes: float) -> bytes:
    try:
        validate_reference(distance, minutes)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return await read_gpx_upload(gpx)


@app.get("/health")
def read_health():
    return {"status": "ok"}


@app.post("/api/weather", response_model=WeatherAtStart)
async def read_weather(gpx: UploadFile = File()):
    contents = await read_gpx_upload(gpx)
    start = route_start(contents)
    try:
        async with trail_mcp_client() as client:
            data = await call_tool(
                client,
                "weather_at_start",
                {"latitude": start.latitude, "longitude": start.longitude},
            )
            return WeatherAtStart.model_validate(data)
    except Exception as error:
        logger.exception("Falló la consulta meteorológica MCP")
        raise HTTPException(
            status_code=503, detail="No se pudo consultar el clima actual en la salida"
        ) from error


@app.post("/api/strategy", response_model=StrategyResponse)
async def create_strategy(
    gpx: UploadFile = File(),
    previous_distance_km: float = Form(),
    previous_time_minutes: float = Form(),
):
    contents = await read_inputs(gpx, previous_distance_km, previous_time_minutes)
    try:
        async with trail_mcp_client() as client:
            return await prepare_strategy(
                client, contents, previous_distance_km, previous_time_minutes
            )
    except Exception as error:
        logger.exception("Falló el servidor MCP al preparar la estrategia")
        raise HTTPException(
            status_code=503, detail="El servidor MCP de Trailio no está disponible"
        ) from error


@app.post("/api/ask", response_model=AnswerResponse)
async def ask_about_route(
    gpx: UploadFile = File(),
    previous_distance_km: float = Form(),
    previous_time_minutes: float = Form(),
    question: str = Form(),
):
    if not question.strip() or len(question) > 500:
        raise HTTPException(
            status_code=400, detail="La pregunta debe tener entre 1 y 500 caracteres"
        )
    if not os.getenv("AI_GATEWAY_API_KEY"):
        raise HTTPException(
            status_code=503, detail="Configura AI_GATEWAY_API_KEY para activar el asistente de IA"
        )
    contents = await read_inputs(gpx, previous_distance_km, previous_time_minutes)
    try:
        async with trail_mcp_client() as client:
            strategy = await prepare_strategy(
                client, contents, previous_distance_km, previous_time_minutes
            )
            return await answer_question(client, question, strategy, route_start(contents))
    except OpenAIError as error:
        logger.exception("Falló la API del modelo")
        raise gateway_http_error(error) from error
    except MCPToolError as error:
        logger.exception("Falló una herramienta MCP")
        raise HTTPException(
            status_code=503, detail="Una herramienta MCP no pudo responder"
        ) from error
    except Exception as error:
        logger.exception("Falló el asistente de ruta")
        gateway_error = gateway_http_error(error)
        if gateway_error is not None:
            raise gateway_error from error
        raise HTTPException(
            status_code=503, detail="El asistente de ruta no está disponible"
        ) from error
