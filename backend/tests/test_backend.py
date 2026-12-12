import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from openai import PermissionDeniedError

from backend.agent import answer_question
from backend.gpx import (
    MAX_GPX_BYTES,
    Point,
    analyze_route,
    calculate_distance_km,
    calculate_elevation,
    distance_between_points,
    validate_gpx,
)
from backend.main import app, gateway_http_error
from backend.mcp_client import call_tool, prepare_strategy, trail_mcp_client
from backend.models import WeatherAtStart
from backend.weather import WeatherUnavailable, fetch_current_weather


def gpx(tracks, namespace=""):
    attr = f' xmlns="{namespace}"' if namespace else ""
    segments = []
    for track in tracks:
        points = []
        for lat, lon, ele in track:
            height = "" if ele is None else f"<ele>{ele}</ele>"
            points.append(f'<trkpt lat="{lat}" lon="{lon}">{height}</trkpt>')
        segments.append("<trkseg>" + "".join(points) + "</trkseg>")
    return (f"<gpx{attr}><trk>" + "".join(segments) + "</trk></gpx>").encode()


VALID = gpx([[(0, 0, 100), (0, 0.01, 130), (0, 0.02, 120), (0, 0.03, 150)]])
WEATHER = WeatherAtStart(
    latitude=0,
    longitude=0,
    timeLocal="2026-12-12T10:15",
    timezone="Europe/Madrid",
    temperatureC=8.2,
    windSpeedKmh=12.4,
    precipitationMm=0.1,
    intervalMinutes=15,
    source="Open-Meteo",
)


class MetricsTests(unittest.TestCase):
    def test_haversine(self):
        origin = Point(0, 0, None)
        self.assertEqual(distance_between_points(origin, origin), 0)
        self.assertAlmostEqual(
            distance_between_points(origin, Point(0, 1, None)), 111.195, places=3
        )

    def test_elevation(self):
        self.assertEqual(calculate_elevation(VALID), (60, 10))
        route = analyze_route(VALID)
        self.assertAlmostEqual(route.ascentM, 60)
        self.assertAlmostEqual(route.descentM, 10)

    def test_segments_do_not_bridge(self):
        content = gpx([[(0, 0, 0), (0, 0.01, 10)], [(40, 40, 1000), (40, 40.01, 1010)]])
        self.assertLess(calculate_distance_km(content), 3)
        self.assertEqual(calculate_elevation(content), (20, 0))
        route = analyze_route(content)
        self.assertAlmostEqual(sum(s.toKm - s.fromKm for s in route.sections), route.distanceKm)

    def test_missing_elevation(self):
        content = gpx([[(0, 0, 100), (0, 0.01, None), (0, 0.02, 200)]])
        route = analyze_route(content)
        self.assertTrue(route.missingElevation)
        self.assertEqual(calculate_elevation(content), (0, 0))
        self.assertEqual(route.ascentM, 0)

    def test_supported_namespaces(self):
        for ns in ("", "http://www.topografix.com/GPX/1/1", "http://www.topografix.com/GPX/1/0"):
            with self.subTest(ns=ns):
                validate_gpx(gpx([[(0, 0, None), (0, 1, None)]], ns))

    def test_xml_and_invalid_coordinates(self):
        bad = [
            b"text",
            b"<html/>",
            b"<gpx/>",
            gpx([[(0, 0, 1)]]),
            gpx([[(91, 0, 1), (0, 0, 1)]]),
            gpx([[("nan", 0, 1), (0, 0, 1)]]),
            gpx([[(0, 0, "inf"), (0, 1, 1)]]),
            b'<!DOCTYPE gpx [<!ENTITY x "x">]><gpx>&x;</gpx>',
        ]
        for content in bad:
            with self.subTest(content=content):
                with self.assertRaises(ValueError):
                    validate_gpx(content)

    def test_zero_distance(self):
        with self.assertRaises(ValueError):
            analyze_route(gpx([[(0, 0, 10), (0, 0, 20)]]))


class ApiTests(unittest.TestCase):
    def test_gateway_credit_error_survives_mcp_exception_group(self):
        response = httpx.Response(
            403, request=httpx.Request("POST", "https://ai-gateway.vercel.sh/v1/responses")
        )
        denied = PermissionDeniedError(
            "To use free AI Gateway credit, add a credit card in the Vercel dashboard.",
            response=response,
            body=None,
        )
        wrapped = ExceptionGroup("MCP", [ExceptionGroup("session", [denied])])
        result = gateway_http_error(wrapped)
        self.assertEqual(result.status_code, 503)
        self.assertIn("método de pago", result.detail)
        with (
            patch.dict("os.environ", {"AI_GATEWAY_API_KEY": "test-key"}),
            patch("backend.main.answer_question", side_effect=wrapped),
        ):
            api_response = TestClient(app).post(
                "/api/ask",
                files={"gpx": ("route.gpx", VALID, "application/gpx+xml")},
                data={
                    "previous_distance_km": "10",
                    "previous_time_minutes": "60",
                    "question": "¿Qué tramo es más duro?",
                },
            )
        self.assertEqual(api_response.status_code, 503)
        self.assertIn("método de pago", api_response.json()["detail"])

    def setUp(self):
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def post(self, content=VALID, name="route.gpx", data=None):
        return self.client.post(
            "/api/strategy",
            files={"gpx": (name, content, "application/gpx+xml")},
            data=data
            if data is not None
            else {"previous_distance_km": "10", "previous_time_minutes": "60"},
        )

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})

    def test_weather_uses_real_mcp_tool_and_start_coordinates(self):
        with patch("backend.mcp_server.fetch_current_weather", return_value=WEATHER) as provider:
            response = self.client.post(
                "/api/weather", files={"gpx": ("route.gpx", VALID, "application/gpx+xml")}
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["source"], "Open-Meteo")
        provider.assert_awaited_once_with(0.0, 0.0)

    def test_weather_failure_does_not_break_strategy(self):
        with (
            patch(
                "backend.mcp_server.fetch_current_weather",
                side_effect=WeatherUnavailable("Proveedor no disponible"),
            ),
            patch("backend.main.logger"),
        ):
            weather = self.client.post(
                "/api/weather", files={"gpx": ("route.gpx", VALID, "application/gpx+xml")}
            )
        self.assertEqual(weather.status_code, 503)
        self.assertIn("clima actual", weather.json()["detail"])
        self.assertEqual(self.post().status_code, 200)

    def test_strategy_contract(self):
        response = self.post()
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertAlmostEqual(result["distanceKm"], 3.33585, places=4)
        self.assertAlmostEqual(result["ascentM"], 60)
        self.assertAlmostEqual(result["descentM"], 10)
        previous = 0
        total_minutes = 0
        for index, segment in enumerate(result["segments"], 1):
            self.assertEqual(segment["number"], index)
            self.assertAlmostEqual(segment["fromKm"], previous)
            self.assertGreater(segment["toKm"], segment["fromKm"])
            self.assertGreater(segment["minutes"], 0)
            self.assertTrue(math.isfinite(segment["minutes"]))
            self.assertIn(segment["type"], ("climb", "descent", "flat"))
            self.assertTrue(segment["title"] and segment["advice"])
            previous = segment["toKm"]
            total_minutes += segment["minutes"]
        self.assertAlmostEqual(previous, result["distanceKm"])
        minutes = round(total_minutes)
        self.assertEqual(result["estimatedTime"], f"{minutes // 60} h {minutes % 60:02d} min")

    def test_bad_files(self):
        for content, name in [
            (b"", "empty.gpx"),
            (b"text", "bad.gpx"),
            (VALID, "route.txt"),
            (b"x" * (MAX_GPX_BYTES + 1), "large.gpx"),
        ]:
            with self.subTest(name=name):
                response = self.post(content, name)
                self.assertEqual(response.status_code, 400, response.text)
                self.assertIsInstance(response.json()["detail"], str)

    def test_bad_reference(self):
        for value in ("0", "-1", "nan", "inf", "1e309"):
            for field in ("previous_distance_km", "previous_time_minutes"):
                with self.subTest(value=value, field=field):
                    data = {"previous_distance_km": "10", "previous_time_minutes": "60"}
                    data[field] = value
                    self.assertEqual(self.post(data=data).status_code, 400)

    def test_missing_or_unparseable_fields(self):
        self.assertEqual(self.client.post("/api/strategy").status_code, 422)
        self.assertEqual(
            self.post(
                data={"previous_distance_km": "ten", "previous_time_minutes": "60"}
            ).status_code,
            422,
        )
        self.assertEqual(self.post(data={"previous_distance_km": "10"}).status_code, 422)

    def test_demo_route(self):
        content = (
            Path(__file__).resolve().parents[2] / "frontend/public/demo-route.gpx"
        ).read_bytes()
        response = self.post(content)
        self.assertEqual(response.status_code, 200, response.text)

    def test_missing_height_note(self):
        response = self.post(gpx([[(0, 0, None), (0, 0.01, None)]]))
        self.assertEqual(response.status_code, 200)
        self.assertIn("Faltan altitudes", response.json()["note"])

    def test_ask_requires_api_key(self):
        with patch.dict("os.environ", {"AI_GATEWAY_API_KEY": ""}):
            response = self.client.post(
                "/api/ask",
                files={"gpx": ("route.gpx", VALID, "application/gpx+xml")},
                data={
                    "previous_distance_km": "10",
                    "previous_time_minutes": "60",
                    "question": "¿Qué tramo es más duro?",
                },
            )
        self.assertEqual(response.status_code, 503)


class AgentTests(unittest.IsolatedAsyncioTestCase):
    async def test_mcp_tools_keep_requests_separate(self):
        other = gpx([[(0, 0, 10), (0, 0.02, 20)]])
        async with trail_mcp_client() as client:
            first = await prepare_strategy(client, VALID, 10, 60)
            second = await prepare_strategy(client, other, 10, 60)
            first_overview = await call_tool(
                client, "route_overview", {"strategy": first.model_dump()}
            )
            second_overview = await call_tool(
                client, "route_overview", {"strategy": second.model_dump()}
            )
        self.assertAlmostEqual(first_overview["distanceKm"], first.distanceKm)
        self.assertAlmostEqual(second_overview["distanceKm"], second.distanceKm)
        self.assertNotEqual(first_overview["distanceKm"], second_overview["distanceKm"])

    async def test_model_calls_real_mcp_tool(self):
        call = SimpleNamespace(
            type="function_call", name="segment_details", arguments='{"number":1}', call_id="call_1"
        )
        first = SimpleNamespace(status="completed", output=[call], output_text="")
        second = SimpleNamespace(
            status="completed", output=[], output_text="Reserva energía en el primer tramo."
        )

        class FakeResponses:
            def __init__(self):
                self.results = [first, second]
                self.inputs = []

            async def create(self, **kwargs):
                self.inputs.append(kwargs)
                return self.results.pop(0)

        fake = SimpleNamespace(responses=FakeResponses())
        async with trail_mcp_client() as client:
            strategy = await prepare_strategy(client, VALID, 10, 60)
            self.assertGreater(
                (await call_tool(client, "route_overview", {"strategy": strategy.model_dump()}))[
                    "distanceKm"
                ],
                0,
            )
            result = await answer_question(
                client, "¿Dónde reservo energía?", strategy, Point(0, 0, 100), ai_client=fake
            )
        self.assertEqual(result["toolsUsed"], ["segment_details"])
        self.assertIn("primer tramo", result["answer"])
        self.assertEqual(fake.responses.inputs[0]["tool_choice"], "required")
        self.assertTrue(all(tool["description"] for tool in fake.responses.inputs[0]["tools"]))
        self.assertNotIn(
            "strategy", fake.responses.inputs[0]["tools"][0]["parameters"]["properties"]
        )
        self.assertEqual(fake.responses.inputs[1]["input"][-1]["call_id"], "call_1")

    async def test_agent_can_consult_external_weather_via_mcp(self):
        call = SimpleNamespace(
            type="function_call", name="weather_at_start", arguments="{}", call_id="weather_1"
        )
        results = [
            SimpleNamespace(status="completed", output=[call], output_text=""),
            SimpleNamespace(
                status="completed",
                output=[],
                output_text="En la salida hay 8,2 °C; dato actual estimado.",
            ),
        ]

        class FakeResponses:
            def __init__(self):
                self.inputs = []

            async def create(self, **kwargs):
                self.inputs.append(kwargs)
                return results.pop(0)

        fake = SimpleNamespace(responses=FakeResponses())
        with patch("backend.mcp_server.fetch_current_weather", return_value=WEATHER) as provider:
            async with trail_mcp_client() as client:
                strategy = await prepare_strategy(client, VALID, 10, 60)
                result = await answer_question(
                    client,
                    "¿Qué tiempo hace en la salida?",
                    strategy,
                    Point(0, 0, 100),
                    ai_client=fake,
                )
        self.assertEqual(result["toolsUsed"], ["weather_at_start"])
        provider.assert_awaited_once_with(0, 0)
        weather_tool = next(
            tool for tool in fake.responses.inputs[0]["tools"] if tool["name"] == "weather_at_start"
        )
        self.assertEqual(weather_tool["parameters"]["properties"], {})


class WeatherProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_open_meteo_response_is_validated(self):
        def handler(request):
            self.assertEqual(
                request.url.params["current"], "temperature_2m,wind_speed_10m,precipitation"
            )
            return httpx.Response(
                200,
                json={
                    "timezone": "Europe/Madrid",
                    "current": {
                        "time": "2026-12-12T10:15",
                        "interval": 900,
                        "temperature_2m": 8.2,
                        "wind_speed_10m": 12.4,
                        "precipitation": 0.1,
                    },
                },
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await fetch_current_weather(40.0, -4.0, client=client)
        self.assertEqual(result.source, "Open-Meteo")
        self.assertEqual(result.intervalMinutes, 15)
        self.assertEqual(result.longitude, -4.0)

    async def test_missing_weather_data_is_rejected(self):
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200, json={"timezone": "Europe/Madrid", "current": {"time": "2026-12-12T10:15"}}
                )
            )
        ) as client:
            with self.assertRaises(WeatherUnavailable):
                await fetch_current_weather(40.0, -4.0, client=client)


if __name__ == "__main__":
    unittest.main()
