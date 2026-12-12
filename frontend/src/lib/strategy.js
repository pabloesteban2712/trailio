function formatPace(minutesPerKm) {
  const totalSeconds = Math.max(1, Math.round(minutesPerKm * 60))
  return `${Math.floor(totalSeconds / 60)}:${String(totalSeconds % 60).padStart(2, '0')}`
}

export function validatePrevious(previous) {
  const distance = Number(previous.distance)
  const hours = Number(previous.hours)
  const minutes = Number(previous.minutes)
  const totalMinutes = hours * 60 + minutes
  if (String(previous.distance).trim() === '' || String(previous.hours).trim() === '' ||
      String(previous.minutes).trim() === '' || !Number.isFinite(distance) || distance <= 0 ||
      !Number.isInteger(hours) || hours < 0 || hours > 99 ||
      !Number.isInteger(minutes) || minutes < 0 || minutes > 59 ||
      !Number.isFinite(totalMinutes) || totalMinutes <= 0 ||
      !Number.isFinite(totalMinutes / distance)) {
    throw new Error('Introduce una distancia y un tiempo válidos de tu carrera anterior.')
  }
  return { distance, minutes: totalMinutes }
}

export function buildLocalStrategy(route, previous) {
  const reference = validatePrevious(previous)
  const baseline = reference.minutes / reference.distance
  const count = Math.min(5, Math.max(2, Math.ceil(route.distance / 4)))
  const segments = []
  let totalMinutes = 0
  for (let index = 0; index < count; index += 1) {
    const from = (route.distance * index) / count
    const to = (route.distance * (index + 1)) / count
    const length = to - from
    let elevationChange = 0
    for (const point of route.points) {
      if (point.edgeDistance <= 0) continue
      const edgeStart = point.distance - point.edgeDistance
      const overlap = Math.max(0, Math.min(to, point.distance) - Math.max(from, edgeStart))
      elevationChange += point.edgeElevationChange * overlap / point.edgeDistance
    }
    const grade = elevationChange / (length * 1000)
    const factor = Math.min(1.7, Math.max(0.82, 1 + grade * 5 + (index === 0 ? 0.08 : 0)))
    const pace = baseline * factor
    const segmentMinutes = length * pace
    if (!Number.isFinite(segmentMinutes) || !Number.isFinite(pace * 60)) {
      throw new Error('La referencia produce una estimación fuera de rango.')
    }
    totalMinutes += segmentMinutes
    segments.push({
      number: index + 1,
      fromKm: Number(from.toFixed(3)),
      toKm: Number(to.toFixed(3)),
      elevationChange: Math.round(elevationChange),
      pace: formatPace(pace),
      minutes: segmentMinutes,
      title: grade > 0.025 ? 'Subida sostenida' : grade < -0.025 ? 'Bajada con control' : index === 0 ? 'Salida contenida' : 'Terreno para avanzar',
      advice: grade > 0.025 ? 'Prioriza el esfuerzo constante. Caminar rápido puede ser más eficiente que forzar el ritmo.' : grade < -0.025 ? 'Aprovecha la bajada sin castigar las piernas; controla la técnica.' : index === 0 ? 'Empieza por debajo de tu esfuerzo habitual y deja margen para el final.' : 'Mantén una respiración cómoda y revisa cómo llegas al siguiente tramo.',
      type: grade > 0.025 ? 'climb' : grade < -0.025 ? 'descent' : 'flat',
    })
  }
  const roundedMinutes = Math.round(totalMinutes)
  return {
    distanceKm: route.distance,
    ascentM: route.ascent,
    descentM: route.descent,
    estimatedTime: `${Math.floor(roundedMinutes / 60)} h ${String(roundedMinutes % 60).padStart(2, '0')} min`,
    segments,
    note: 'Estimación orientativa calculada en el navegador. No considera terreno, clima, fatiga ni condiciones personales.' +
      (route.missingElevation ? ' Faltan altitudes: el desnivel mostrado es parcial y el tiempo puede estar infravalorado.' : ''),
  }
}
