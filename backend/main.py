"""API HTTP de Trailio. Ejecutar: python -m uvicorn backend.main:app."""
import logging
import os

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from openai import OpenAIError

from .agent import answer_question
from .gpx import MAX_GPX_BYTES, analyze_route
from .mcp_client import MCPToolError, prepare_strategy, trail_mcp_client
from .models import AnswerResponse, StrategyResponse
from .strategy import validate_reference

logger = logging.getLogger(__name__)
app = FastAPI(title="Trailio API", version="0.2.0")

async def read_inputs(gpx: UploadFile, distance: float, minutes: float) -> bytes:
    if not gpx.filename or not gpx.filename.lower().endswith(".gpx"):
        raise HTTPException(status_code=400, detail="El archivo debe ser .gpx")
    try:
        validate_reference(distance, minutes)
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
        raise HTTPException(status_code=500, detail="No se ha podido leer el archivo GPX") from error

@app.get("/health")
def read_health():
    return {"status": "ok"}

@app.post("/api/strategy", response_model=StrategyResponse)
async def create_strategy(
    gpx: UploadFile = File(),
    previous_distance_km: float = Form(),
    previous_time_minutes: float = Form(),
):
    contents = await read_inputs(gpx, previous_distance_km, previous_time_minutes)
    try:
        async with trail_mcp_client() as client:
            return await prepare_strategy(client, contents, previous_distance_km,
                                          previous_time_minutes)
    except Exception as error:
        logger.exception("Falló el servidor MCP al preparar la estrategia")
        raise HTTPException(status_code=503, detail="El servidor MCP de Trailio no está disponible") from error


@app.post("/api/ask", response_model=AnswerResponse)
async def ask_about_route(
    gpx: UploadFile = File(),
    previous_distance_km: float = Form(),
    previous_time_minutes: float = Form(),
    question: str = Form(),
):
    if not question.strip() or len(question) > 500:
        raise HTTPException(status_code=400, detail="La pregunta debe tener entre 1 y 500 caracteres")
    if not os.getenv("AI_GATEWAY_API_KEY"):
        raise HTTPException(status_code=503, detail="Configura AI_GATEWAY_API_KEY para activar el asistente de IA")
    contents = await read_inputs(gpx, previous_distance_km, previous_time_minutes)
    try:
        async with trail_mcp_client() as client:
            strategy = await prepare_strategy(client, contents, previous_distance_km,
                                              previous_time_minutes)
            return await answer_question(client, question, strategy)
    except OpenAIError as error:
        logger.exception("Falló la API del modelo")
        raise HTTPException(status_code=502, detail="El servicio de IA no pudo responder") from error
    except MCPToolError as error:
        logger.exception("Falló una herramienta MCP")
        raise HTTPException(status_code=503, detail="Una herramienta MCP no pudo responder") from error
    except Exception as error:
        logger.exception("Falló el asistente de ruta")
        raise HTTPException(status_code=503, detail="El asistente de ruta no está disponible") from error
