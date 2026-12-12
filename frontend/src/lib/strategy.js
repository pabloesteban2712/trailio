function formatPace(minutesPerKm) {
  const totalSeconds = Math.round(minutesPerKm * 60)
  return `${Math.floor(totalSeconds / 60)}:${String(totalSeconds % 60).padStart(2, '0')}`
}

export function buildLocalStrategy(route, previous) {
  const previousDistance = Number(previous.distance)
  const hours = Number(previous.hours)
  const minutes = Number(previous.minutes)
  const previousMinutes = hours * 60 + minutes

  if (!Number.isFinite(previousDistance) || previousDistance <= 0 || !Number.isFinite(hours) || hours < 0 || !Number.isInteger(hours) || !Number.isInteger(minutes) || minutes < 0 || minutes > 59 || previousMinutes <= 0) {
    throw new Error('Introduce una distancia y un tiempo válidos de tu carrera anterior.')
  }
  
  const baseline = previousMinutes / previousDistance
  const count = Math.min(5, Math.max(2, Math.ceil(route.distance / 4)))
  const segments = []
  let totalMinutes = 0
  for (let index = 0; index < count; index += 1) {
    const from = (route.distance * index) / count
    const to = (route.distance * (index + 1)) / count
    const subset = route.points.filter((point) => point.distance >= from && point.distance <= to)
    const first = subset[0] ?? route.points[0]
    const last = subset.at(-1) ?? route.points.at(-1)
    const elevationChange = first.ele !== null && last.ele !== null ? last.ele - first.ele : 0
    const grade = elevationChange / Math.max(1, (to - from) * 1000)
    const factor = Math.min(1.7, Math.max(0.82, 1 + grade * 5 + (index === 0 ? 0.08 : 0)))
    const pace = baseline * factor
    const segmentMinutes = (to - from) * pace
    totalMinutes += segmentMinutes
    segments.push({
      number: index + 1,
      fromKm: Number(from.toFixed(1)),
      toKm: Number(to.toFixed(1)),
      elevationChange: Math.round(elevationChange),
      pace: formatPace(pace),
      minutes: Math.round(segmentMinutes),
      title: grade > 0.025 ? 'Subida sostenida' : grade < -0.025 ? 'Bajada con control' : index === 0 ? 'Salida contenida' : 'Terreno para avanzar',
      advice: grade > 0.025 ? 'Prioriza el esfuerzo constante. Caminar rápido puede ser más eficiente que forzar el ritmo.' : grade < -0.025 ? 'Aprovecha la bajada sin castigar las piernas; controla la técnica.' : index === 0 ? 'Empieza por debajo de tu esfuerzo habitual y deja margen para el final.' : 'Mantén una respiración cómoda y revisa cómo llegas al siguiente tramo.',
      type: grade > 0.025 ? 'climb' : grade < -0.025 ? 'descent' : 'flat',
    })
  }
  const totalHours = Math.floor(totalMinutes / 60)
  const remainingMinutes = Math.round(totalMinutes % 60)
  return { distanceKm: Number(route.distance.toFixed(1)), ascentM: Math.round(route.ascent), descentM: Math.round(route.descent), estimatedTime: `${totalHours} h ${String(remainingMinutes).padStart(2, '0')} min`, segments, note: 'Estimación orientativa calculada en el navegador. No considera terreno, clima, fatiga ni condiciones personales.' }
}
