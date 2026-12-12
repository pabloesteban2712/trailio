import math

from .models import EstimatedSegment, RouteAnalysis, Segment, StrategyResponse


def validate_reference(distance: float, minutes: float) -> None:
    if not math.isfinite(distance) or not math.isfinite(minutes):
        raise ValueError("El tiempo y la distancia deben ser números finitos")
    if distance <= 0 or minutes <= 0:
        raise ValueError("El tiempo y la distancia deben ser mayores que cero")
    baseline = minutes / distance
    if not math.isfinite(baseline) or baseline <= 0:
        raise ValueError("La relación entre tiempo y distancia no es representable")


def estimate_route(
    route: RouteAnalysis, previous_distance_km: float, previous_time_minutes: float
) -> list[EstimatedSegment]:
    validate_reference(previous_distance_km, previous_time_minutes)
    baseline = previous_time_minutes / previous_distance_km
    result = []
    for index, section in enumerate(route.sections):
        length = section.toKm - section.fromKm
        if length <= 0:
            raise ValueError("Los tramos deben tener distancia positiva")
        grade = (section.ascentM - section.descentM) / (length * 1000)
        factor = max(
            0.85,
            1 + section.ascentM / (100 * length) - min(0.15, section.descentM / (500 * length)),
        )
        if index == 0:
            factor *= 1.08
        pace = baseline * factor
        minutes = length * pace
        if not math.isfinite(minutes) or not math.isfinite(pace * 60) or minutes <= 0:
            raise ValueError("La referencia produce una estimación fuera de rango")
        seconds = max(1, round(pace * 60))
        kind = "climb" if grade > 0.025 else "descent" if grade < -0.025 else "flat"
        result.append(
            EstimatedSegment(
                number=index + 1,
                fromKm=section.fromKm,
                toKm=section.toKm,
                elevationChange=section.ascentM - section.descentM,
                pace=f"{seconds // 60}:{seconds % 60:02d}",
                minutes=minutes,
                type=kind,
            )
        )
    if not math.isfinite(sum(s.minutes for s in result)):
        raise ValueError("El tiempo total estimado está fuera de rango")
    return result


def explain_route(route: RouteAnalysis, estimates: list[EstimatedSegment]) -> StrategyResponse:
    if len(estimates) != len(route.sections):
        raise ValueError("Los tramos estimados no coinciden con la ruta")
    segments = []
    for index, (estimate, section) in enumerate(zip(estimates, route.sections)):
        if (
            estimate.number != index + 1
            or not math.isclose(estimate.fromKm, section.fromKm, abs_tol=1e-9)
            or not math.isclose(estimate.toKm, section.toKm, abs_tol=1e-9)
        ):
            raise ValueError("La estimación no cubre los tramos originales")
        if estimate.type == "climb":
            title = "Subida sostenida"
            advice = "Mantén un esfuerzo cómodo; en pendientes fuertes puedes caminar."
        elif estimate.type == "descent":
            title = "Bajada con control"
            advice = "Controla la técnica y evita forzar el ritmo en terreno desconocido."
        else:
            title = "Salida contenida" if index == 0 else "Terreno para avanzar"
            advice = (
                "Empieza con margen."
                if index == 0
                else "Mantén un esfuerzo estable y revisa cómo te encuentras."
            )
        if not section.elevationKnown:
            advice += " Faltan altitudes en este tramo; ajusta el esfuerzo al terreno real."
        segments.append(
            Segment(
                **estimate.model_dump(),
                title=title,
                advice=advice,
                elevationKnown=section.elevationKnown,
            )
        )
    total_minutes = sum(s.minutes for s in segments)
    if not math.isfinite(total_minutes):
        raise ValueError("El tiempo total estimado está fuera de rango")
    rounded = round(total_minutes)
    note = (
        "Estimación heurística basada en tu ritmo anterior y el desnivel bruto del GPX. "
        "No considera dificultad técnica, clima, fatiga ni condiciones personales. "
        "No es una predicción entrenada ni un consejo generado por un modelo de IA."
    )
    if route.missingElevation:
        note += " Faltan altitudes: el desnivel mostrado es parcial y el tiempo puede estar infravalorado."
    return StrategyResponse(
        distanceKm=route.distanceKm,
        ascentM=route.ascentM,
        descentM=route.descentM,
        estimatedTime=f"{rounded // 60} h {rounded % 60:02d} min",
        note=note,
        missingElevation=route.missingElevation,
        segments=segments,
    )
