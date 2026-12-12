import base64
import binascii

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .gpx import analyze_route
from .models import (
    CriticalSegments,
    RouteOverview,
    SegmentDetails,
    StrategyResponse,
    WeatherAtStart,
)
from .strategy import estimate_route, explain_route
from .weather import WeatherUnavailable, fetch_current_weather

mcp = MCPServer(
    "Trailio", instructions="Analiza rutas GPX y consulta tramos de una estrategia de trail."
)


@mcp.tool(
    description="Analiza un GPX y prepara una estrategia heurística con una carrera anterior."
)
def prepare_route(
    gpx_base64: str, previous_distance_km: float, previous_time_minutes: float
) -> StrategyResponse:
    try:
        contents = base64.b64decode(gpx_base64, validate=True)
        route = analyze_route(contents)
        estimates = estimate_route(route, previous_distance_km, previous_time_minutes)
        strategy = explain_route(route, estimates)
    except (ValueError, binascii.Error) as error:
        raise ToolError(str(error)) from error
    return strategy


@mcp.tool(
    description="Consulta distancia, desnivel, tiempo y número de tramos de la ruta preparada."
)
def route_overview(strategy: StrategyResponse) -> RouteOverview:
    return RouteOverview(
        **{
            "distanceKm": strategy.distanceKm,
            "ascentM": strategy.ascentM,
            "descentM": strategy.descentM,
            "estimatedTime": strategy.estimatedTime,
            "segmentCount": len(strategy.segments),
            "missingElevation": strategy.missingElevation,
            "note": strategy.note,
        }
    )


@mcp.tool(
    description="Consulta el ritmo, desnivel y consejo de un tramo concreto (número desde 1)."
)
def segment_details(strategy: StrategyResponse, number: int) -> SegmentDetails:
    if number < 1 or number > len(strategy.segments):
        raise ToolError(f"El tramo debe estar entre 1 y {len(strategy.segments)}")
    return SegmentDetails.model_validate(strategy.segments[number - 1].model_dump())


@mcp.tool(description="Identifica los tramos con más subida y mayor tiempo estimado.")
def critical_segments(strategy: StrategyResponse) -> CriticalSegments:
    steepest = max(strategy.segments, key=lambda segment: segment.elevationChange)
    longest = max(strategy.segments, key=lambda segment: segment.minutes)
    return CriticalSegments(mostAscent=steepest, longestTime=longest)


@mcp.tool(description="Consulta Open-Meteo: tiempo actual estimado solo en la salida del GPX.")
async def weather_at_start(latitude: float, longitude: float) -> WeatherAtStart:
    try:
        return await fetch_current_weather(latitude, longitude)
    except (ValueError, WeatherUnavailable) as error:
        raise ToolError(str(error)) from error


if __name__ == "__main__":
    mcp.run("stdio")
