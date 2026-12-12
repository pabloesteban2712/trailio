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
  if (response.ok) return response.json()

  const fallback = 'No se pudo completar la solicitud.'
  let detail

  try {
    const body = await response.json()
    detail = body.detail
  } catch {
    throw new Error(fallback)
  }

  if (typeof detail === 'string') throw new Error(detail)
  if (!Array.isArray(detail)) throw new Error(fallback)

  const fields = detail.map((error) => error.loc?.at(-1)).filter(Boolean)
  const names = [...new Set(fields)].join(', ')
  throw new Error(
    names
      ? `Revisa los campos obligatorios y sus valores: ${names}.`
      : 'Revisa los campos obligatorios y sus valores.',
  )
}
