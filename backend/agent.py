import json
import os

from openai import AsyncOpenAI

from .gpx import Point
from .mcp_client import call_tool

AGENT_TOOLS = {"route_overview", "segment_details", "critical_segments", "weather_at_start"}
MAX_CALLS = 4
SYSTEM_PROMPT = (
    "Eres un asistente de preparación de trail. Responde en español, de forma breve y útil. "
    "Consulta las herramientas disponibles para fundamentar la respuesta. "
    "Usa solo los datos devueltos; no inventes tiempos, pendientes, meteorología ni datos médicos. "
    "Los ritmos son estimaciones heurísticas, no predicciones validadas. "
    "Si faltan altitudes, adviértelo. Si preguntan por el tiempo, usa weather_at_start. "
    "Ese dato es una estimación actual de Open-Meteo solo para la salida, no un pronóstico de carrera."
)


MODEL_TOOL_PARAMETERS = {
    "route_overview": {"type": "object", "properties": {}, "additionalProperties": False},
    "critical_segments": {"type": "object", "properties": {}, "additionalProperties": False},
    "weather_at_start": {"type": "object", "properties": {}, "additionalProperties": False},
    "segment_details": {
        "type": "object",
        "properties": {"number": {"type": "integer", "minimum": 1}},
        "required": ["number"],
        "additionalProperties": False,
    },
}


async def answer_question(
    mcp_client, question: str, strategy, start: Point, *, ai_client=None
) -> dict:
    if not question.strip() or len(question) > 500:
        raise ValueError("La pregunta debe tener entre 1 y 500 caracteres")
    if ai_client is None:
        key = os.getenv("AI_GATEWAY_API_KEY")
        if not key:
            raise RuntimeError("Configura AI_GATEWAY_API_KEY para activar el asistente de IA")
        ai_client = AsyncOpenAI(
            api_key=key, base_url="https://ai-gateway.vercel.sh/v1", timeout=30.0, max_retries=1
        )

    listed = await mcp_client.list_tools()
    tools = [
        {
            "type": "function",
            "name": tool.name,
            "description": tool.description or tool.name,
            "parameters": MODEL_TOOL_PARAMETERS[tool.name],
            "strict": False,
        }
        for tool in listed.tools
        if tool.name in AGENT_TOOLS
    ]
    if len(tools) != len(AGENT_TOOLS):
        raise RuntimeError("El servidor MCP no expone todas las herramientas del agente")

    messages = [{"role": "user", "content": question.strip()}]
    calls = []
    model = os.getenv("AI_GATEWAY_MODEL", "openai/gpt-4o-mini")
    for turn in range(MAX_CALLS + 2):
        response = await ai_client.responses.create(
            model=model,
            instructions=SYSTEM_PROMPT,
            input=messages,
            tools=tools,
            tool_choice="required" if turn == 0 else "auto",
        )
        if response.status != "completed":
            raise RuntimeError("El modelo no completó la respuesta")
        function_calls = [item for item in response.output if item.type == "function_call"]
        if not function_calls:
            answer = (response.output_text or "").strip()
            if not answer or not calls:
                raise RuntimeError("El modelo no generó una respuesta fundamentada en herramientas")
            return {"answer": answer, "toolsUsed": calls, "model": model}
        if len(calls) + len(function_calls) > MAX_CALLS:
            raise RuntimeError("El agente alcanzó el límite de llamadas a herramientas")
        messages.extend(response.output)
        for item in function_calls:
            if item.name not in AGENT_TOOLS:
                raise RuntimeError("El modelo solicitó una herramienta no autorizada")
            try:
                arguments = json.loads(item.arguments)
            except json.JSONDecodeError as error:
                raise RuntimeError("El modelo envió argumentos inválidos") from error
            if not isinstance(arguments, dict):
                raise RuntimeError("El modelo envió argumentos inválidos")
            if item.name == "segment_details":
                if set(arguments) != {"number"} or type(arguments["number"]) is not int:
                    raise RuntimeError("El modelo envió un número de tramo inválido")
            elif arguments:
                raise RuntimeError("El modelo envió argumentos no permitidos")
            if item.name == "weather_at_start":
                arguments.update({"latitude": start.latitude, "longitude": start.longitude})
            else:
                arguments["strategy"] = strategy.model_dump()
            data = await call_tool(mcp_client, item.name, arguments)
            calls.append(item.name)
            messages.append(
                {
                    "type": "function_call_output",
                    "call_id": item.call_id,
                    "output": json.dumps(data, ensure_ascii=False),
                }
            )
    raise RuntimeError("El agente no terminó dentro del límite de turnos")
