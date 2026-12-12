import math

import httpx

from .models import WeatherAtStart

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
CURRENT_FIELDS = "temperature_2m,wind_speed_10m,precipitation"


class WeatherUnavailable(Exception):
    pass


async def fetch_current_weather(
    latitude: float, longitude: float, *, client: httpx.AsyncClient | None = None
) -> WeatherAtStart:
    if not (
        math.isfinite(latitude)
        and -90 <= latitude <= 90
        and math.isfinite(longitude)
        and -180 <= longitude <= 180
    ):
        raise ValueError("Las coordenadas de la salida no son válidas")
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": CURRENT_FIELDS,
        "timezone": "auto",
    }

    async def request(http: httpx.AsyncClient) -> WeatherAtStart:
        try:
            response = await http.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            payload = response.json()
            current = payload["current"]
            return WeatherAtStart.model_validate(
                {
                    "latitude": latitude,
                    "longitude": longitude,
                    "timeLocal": current["time"],
                    "timezone": payload["timezone"],
                    "temperatureC": current["temperature_2m"],
                    "windSpeedKmh": current["wind_speed_10m"],
                    "precipitationMm": current["precipitation"],
                    "intervalMinutes": current["interval"] // 60,
                    "source": "Open-Meteo",
                }
            )
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise WeatherUnavailable(
                "Open-Meteo no pudo proporcionar el clima de la salida"
            ) from error

    if client is not None:
        return await request(client)
    async with httpx.AsyncClient(timeout=6.0) as http:
        return await request(http)
