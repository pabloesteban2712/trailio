const EARTH_KM = 6371
const MAX_POINTS = 50_000
const GPX_NAMESPACES = new Set([
  '',
  'http://www.topografix.com/GPX/1/0',
  'http://www.topografix.com/GPX/1/1',
])

function distanceKm(a, b) {
  const radians = (value) => (value * Math.PI) / 180
  const latitude = radians(b.lat - a.lat)
  const longitude = radians(b.lon - a.lon)
  const arc =
    Math.sin(latitude / 2) ** 2 +
    Math.cos(radians(a.lat)) * Math.cos(radians(b.lat)) * Math.sin(longitude / 2) ** 2
  return (
    2 *
    EARTH_KM *
    Math.atan2(Math.sqrt(Math.max(0, Math.min(1, arc))), Math.sqrt(Math.max(0, 1 - arc)))
  )
}

function childrenOf(parent, name, namespace) {
  return [...parent.children].filter(
    (child) => child.localName === name && (child.namespaceURI || '') === namespace,
  )
}

export function parseGpx(xml) {
  const document = new DOMParser().parseFromString(xml, 'application/xml')
  const root = document.documentElement
  const namespace = root?.namespaceURI || ''
  if (
    document.querySelector('parsererror') ||
    document.doctype ||
    root?.localName !== 'gpx' ||
    !GPX_NAMESPACES.has(namespace)
  ) {
    throw new Error('El archivo debe ser un GPX válido, sin DTD ni entidades.')
  }
  const points = []
  let segment = 0
  for (const track of childrenOf(root, 'trk', namespace)) {
    for (const trackSegment of childrenOf(track, 'trkseg', namespace)) {
      segment += 1
      for (const node of childrenOf(trackSegment, 'trkpt', namespace)) {
        if (points.length >= MAX_POINTS)
          throw new Error('El GPX supera el límite de 50 000 puntos.')
        const latitude = node.getAttribute('lat')
        const longitude = node.getAttribute('lon')
        const elevation = childrenOf(node, 'ele', namespace)[0]
        const lat = Number(latitude)
        const lon = Number(longitude)
        const ele = elevation ? Number(elevation.textContent) : null
        if (
          latitude === null ||
          longitude === null ||
          latitude.trim() === '' ||
          longitude.trim() === '' ||
          !Number.isFinite(lat) ||
          !Number.isFinite(lon) ||
          Math.abs(lat) > 90 ||
          Math.abs(lon) > 180 ||
          (elevation && (elevation.textContent.trim() === '' || !Number.isFinite(ele)))
        ) {
          throw new Error('El GPX contiene coordenadas o altitudes inválidas.')
        }
        points.push({ lat, lon, ele, segment })
      }
    }
  }
  if (!points.some((point, index) => index > 0 && point.segment === points[index - 1].segment)) {
    throw new Error('El GPX debe incluir al menos dos puntos en un mismo segmento trk/trkseg.')
  }
  return points
}

export function routeMetrics(points) {
  let distance = 0
  let ascent = 0
  let descent = 0
  const enriched = points.map((point, index) => {
    let edgeDistance = 0
    let edgeElevationChange = 0
    if (index > 0 && point.segment === points[index - 1].segment) {
      edgeDistance = distanceKm(points[index - 1], point)
      if (edgeDistance > 1e-12 && point.ele !== null && points[index - 1].ele !== null) {
        edgeElevationChange = point.ele - points[index - 1].ele
        ascent += Math.max(0, edgeElevationChange)
        descent += Math.max(0, -edgeElevationChange)
      }
      distance += edgeDistance
    }
    return { ...point, distance, edgeDistance, edgeElevationChange }
  })
  if (distance < 0.001) throw new Error('El GPX debe contener al menos un metro de recorrido.')
  return {
    distance,
    ascent,
    descent,
    missingElevation: points.some((point) => point.ele === null),
    points: enriched,
  }
}
