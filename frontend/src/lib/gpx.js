const EARTH_KM = 6371

function distanceKm(a, b) {
  const radians = (value) => (value * Math.PI) / 180
  const latitude = radians(b.lat - a.lat)
  const longitude = radians(b.lon - a.lon)
  const arc = Math.sin(latitude / 2) ** 2 + Math.cos(radians(a.lat)) * Math.cos(radians(b.lat)) * Math.sin(longitude / 2) ** 2
  return 2 * EARTH_KM * Math.atan2(Math.sqrt(arc), Math.sqrt(1 - arc))
}

export function parseGpx(xml) {
  const document = new DOMParser().parseFromString(xml, 'application/xml')
  if (document.querySelector('parsererror')) throw new Error('El archivo GPX no tiene un formato válido.')
  if (document.documentElement?.localName !== 'gpx') throw new Error('El archivo debe ser un GPX válido.')
  const nodes = [...document.getElementsByTagName('*')].filter((node) => ['trkpt', 'rtept'].includes(node.localName))
  const points = nodes.map((node) => {
    const elevation = [...node.children].find((child) => child.localName === 'ele')
    return { lat: Number(node.getAttribute('lat')), lon: Number(node.getAttribute('lon')), ele: elevation ? Number(elevation.textContent) : null }
  })
  if (points.length < 2 || points.some((point) => !Number.isFinite(point.lat) || !Number.isFinite(point.lon) || Math.abs(point.lat) > 90 || Math.abs(point.lon) > 180)) {
    throw new Error('El GPX debe incluir al menos dos puntos con coordenadas válidas.')
  }
  return points
}

export function routeMetrics(points) {
  let distance = 0;
  let ascent = 0;
  let descent = 0
  const enriched = points.map((point, index) => {
    if (index > 0) {
      distance += distanceKm(points[index - 1], point)
      const difference = point.ele !== null && points[index - 1].ele !== null ? point.ele - points[index - 1].ele : 0
      if (difference > 0) ascent += difference
      else descent -= difference
    }
    return { ...point, distance }
  })
  if (distance < 0.1) throw new Error('El recorrido es demasiado corto para analizarlo.')
  return { distance, ascent, descent, points: enriched }
}
