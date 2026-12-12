import math
from dataclasses import dataclass
from xml.etree.ElementTree import ParseError

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

from .models import RouteAnalysis, RouteSection

MAX_GPX_BYTES = 4 * 1024 * 1024
MAX_POINTS = 50_000


@dataclass(frozen=True)
class Point:
    latitude: float
    longitude: float
    elevation: float | None


def _number(value: str | None, label: str) -> float:
    try:
        number = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{label} debe ser un número") from None
    if not math.isfinite(number):
        raise ValueError(f"{label} debe ser un número finito")
    return number


def read_gpx(contents: bytes) -> list[list[Point]]:
    if not contents:
        raise ValueError("El archivo GPX está vacío")
    if len(contents) > MAX_GPX_BYTES:
        raise ValueError("El archivo GPX supera los 4 MiB")
    try:
        root = fromstring(contents, forbid_dtd=True)
    except (ParseError, DefusedXmlException, ValueError):
        raise ValueError(
            "El archivo no contiene XML válido o usa DTD/entidades no permitidas"
        ) from None
    if root.tag not in (
        "gpx",
        "{http://www.topografix.com/GPX/1/1}gpx",
        "{http://www.topografix.com/GPX/1/0}gpx",
    ):
        raise ValueError("El documento debe tener un elemento raíz gpx compatible")
    prefix = root.tag[:-3]
    tracks = []
    count = 0
    for segment in root.findall(f"{prefix}trk/{prefix}trkseg"):
        points = []
        for element in segment.findall(f"{prefix}trkpt"):
            count += 1
            if count > MAX_POINTS:
                raise ValueError(f"El GPX supera el límite de {MAX_POINTS} puntos")
            latitude = _number(element.get("lat"), f"La latitud del punto {count}")
            longitude = _number(element.get("lon"), f"La longitud del punto {count}")
            if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                raise ValueError(f"Las coordenadas del punto {count} están fuera de rango")
            elevation_element = element.find(f"{prefix}ele")
            elevation = (
                None
                if elevation_element is None
                else _number(elevation_element.text, f"La altitud del punto {count}")
            )
            points.append(Point(latitude, longitude, elevation))
        if points:
            tracks.append(points)
    if count < 2:
        raise ValueError("El GPX debe contener al menos dos puntos dentro de trk/trkseg")
    if not any(len(points) >= 2 for points in tracks):
        raise ValueError("Debe haber al menos dos puntos en un mismo segmento GPX")
    return tracks


def validate_gpx(gpx_contents: bytes) -> None:
    read_gpx(gpx_contents)


def route_start(gpx_contents: bytes) -> Point:
    return read_gpx(gpx_contents)[0][0]


def distance_between_points(first: Point, second: Point) -> float:
    lat1, lat2 = math.radians(first.latitude), math.radians(second.latitude)
    dlat = lat2 - lat1
    dlon = math.radians(second.longitude - first.longitude)
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    a = max(0.0, min(1.0, a))
    return 2 * 6371.0 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def analyze_route(contents: bytes) -> RouteAnalysis:
    tracks = read_gpx(contents)
    edge_tracks = []
    missing = any(p.elevation is None for track in tracks for p in track)
    for track in tracks:
        edges = []
        for first, second in zip(track, track[1:]):
            distance = distance_between_points(first, second)
            if distance <= 1e-12:
                continue
            known = first.elevation is not None and second.elevation is not None
            delta = second.elevation - first.elevation if known else 0.0
            edges.append((distance, max(delta, 0), max(-delta, 0), known))
        if edges:
            edge_tracks.append(edges)
    total = sum(edge[0] for edges in edge_tracks for edge in edges)
    if total < 0.001:
        raise ValueError("El GPX debe contener al menos un metro de recorrido")
    target = max(total / 5, 0.1)
    sections = []
    position = 0.0
    for edges in edge_tracks:
        start = position
        ascent = descent = 0.0
        known = True
        for distance, up, down, edge_known in edges:
            remaining = distance
            while remaining > 1e-12:
                piece = min(remaining, max(target - (position - start), 1e-12))
                fraction = piece / distance
                position += piece
                ascent += up * fraction
                descent += down * fraction
                known = known and edge_known
                remaining -= piece
                if position - start >= target - 1e-10:
                    sections.append(
                        RouteSection(
                            fromKm=start,
                            toKm=position,
                            ascentM=ascent,
                            descentM=descent,
                            elevationKnown=known,
                        )
                    )
                    start = position
                    ascent = descent = 0.0
                    known = True
        if position > start:
            sections.append(
                RouteSection(
                    fromKm=start,
                    toKm=position,
                    ascentM=ascent,
                    descentM=descent,
                    elevationKnown=known,
                )
            )
    return RouteAnalysis(
        distanceKm=position,
        ascentM=sum(s.ascentM for s in sections),
        descentM=sum(s.descentM for s in sections),
        missingElevation=missing,
        sections=sections,
    )


def calculate_distance_km(gpx_contents: bytes) -> float:
    tracks = read_gpx(gpx_contents)
    return sum(distance_between_points(a, b) for track in tracks for a, b in zip(track, track[1:]))


def calculate_elevation(gpx_contents: bytes) -> tuple[float, float]:
    tracks = read_gpx(gpx_contents)
    ascent = descent = 0.0
    for track in tracks:
        for first, second in zip(track, track[1:]):
            if first.elevation is None or second.elevation is None:
                continue
            if distance_between_points(first, second) <= 1e-12:
                continue
            delta = second.elevation - first.elevation
            ascent += max(delta, 0)
            descent += max(-delta, 0)
    return ascent, descent
