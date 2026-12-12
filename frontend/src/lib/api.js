export async function requestStrategy(file, previous) {
  return request('/api/strategy', file, previous)
}

export async function requestAnswer(file, previous, question) {
  return request('/api/ask', file, previous, { question })
}

export async function requestWeather(file) {
  const payload = new FormData()
  payload.append('gpx', file)
  return readResponse(await fetch('/api/weather', { method: 'POST', body: payload }))
}

async function request(path, file, previous, extra = {}) {
  const payload = new FormData()
  payload.append('gpx', file)
  payload.append('previous_distance_km', previous.distance)
  payload.append('previous_time_minutes', Number(previous.hours) * 60 + Number(previous.minutes))
  for (const [key, value] of Object.entries(extra)) payload.append(key, value)
  const response = await fetch(path, { method: 'POST', body: payload })
  return readResponse(response)
}

async function readResponse(response) {
  if (!response.ok) {
    let message = 'No se pudo generar la estrategia.'
    try {
      const { detail } = await response.json()
      if (typeof detail === 'string') message = detail
      else if (Array.isArray(detail)) {
        const fields = detail.map((error) => error.loc?.at(-1)).filter(Boolean)
        message = fields.length
          ? `Revisa los campos obligatorios y sus valores: ${[...new Set(fields)].join(', ')}.`
          : 'Revisa los campos obligatorios y sus valores.'
      }
    } catch { /* Response may not be JSON. */ }
    throw new Error(message)
  }
  return response.json()
}
