"""Conexión MCP en memoria; cada petición conserva su propia estrategia."""
from contextlib import asynccontextmanager

from mcp import Client

from .mcp_server import mcp
from .models import StrategyResponse


class MCPToolError(Exception):
    pass


@asynccontextmanager
async def trail_mcp_client():
    async with Client(mcp) as client:
        yield client


async def call_tool(client: Client, name: str, arguments: dict) -> dict:
    result = await client.call_tool(name, arguments)
    if result.is_error or result.structured_content is None:
        message = next((block.text for block in result.content if hasattr(block, "text")),
                       f"La herramienta {name} no devolvió datos")
        raise MCPToolError(message)
    return result.structured_content


async def prepare_strategy(client: Client, contents: bytes, distance: float,
                           minutes: float) -> StrategyResponse:
    import base64
    data = await call_tool(client, "prepare_route", {
        "gpx_base64": base64.b64encode(contents).decode("ascii"),
        "previous_distance_km": distance,
        "previous_time_minutes": minutes,
    })
    return StrategyResponse.model_validate(data)
