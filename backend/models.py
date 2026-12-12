"""Contratos compartidos por HTTP y las herramientas MCP."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

class RouteSection(StrictModel):
    fromKm: float = Field(ge=0)
    toKm: float = Field(gt=0)
    ascentM: float = Field(ge=0)
    descentM: float = Field(ge=0)
    elevationKnown: bool

class RouteAnalysis(StrictModel):
    distanceKm: float = Field(gt=0)
    ascentM: float = Field(ge=0)
    descentM: float = Field(ge=0)
    missingElevation: bool
    sections: list[RouteSection] = Field(min_length=1)

class EstimatedSegment(StrictModel):
    number: int = Field(ge=1)
    fromKm: float = Field(ge=0)
    toKm: float = Field(gt=0)
    elevationChange: float
    pace: str
    minutes: float = Field(gt=0)
    type: Literal["climb", "descent", "flat"]

class Segment(EstimatedSegment):
    title: str
    advice: str
    elevationKnown: bool

class StrategyResponse(StrictModel):
    distanceKm: float = Field(gt=0)
    ascentM: float = Field(ge=0)
    descentM: float = Field(ge=0)
    estimatedTime: str
    note: str
    missingElevation: bool
    segments: list[Segment] = Field(min_length=1)

class AnswerResponse(StrictModel):
    answer: str = Field(min_length=1)
    toolsUsed: list[Literal["route_overview", "segment_details", "critical_segments", "weather_at_start"]] = Field(min_length=1)
    model: str

class WeatherAtStart(StrictModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timeLocal: str = Field(min_length=10)
    timezone: str = Field(min_length=1)
    temperatureC: float
    windSpeedKmh: float = Field(ge=0)
    precipitationMm: float = Field(ge=0)
    intervalMinutes: int = Field(gt=0)
    source: Literal["Open-Meteo"]

class RouteOverview(StrictModel):
    distanceKm: float
    ascentM: float
    descentM: float
    estimatedTime: str
    segmentCount: int
    missingElevation: bool
    note: str

class SegmentDetails(Segment):
    pass

class CriticalSegments(StrictModel):
    mostAscent: Segment
    longestTime: Segment

