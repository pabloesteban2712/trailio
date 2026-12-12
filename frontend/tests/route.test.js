import test from 'node:test'
import assert from 'node:assert/strict'
import { routeMetrics } from '../src/lib/gpx.js'
import { validatePrevious } from '../src/lib/reference.js'
import { requestStrategy } from '../src/lib/api.js'

test('la vista previa no conecta segmentos GPX separados', () => {
  const route = routeMetrics([
    { lat: 0, lon: 0, ele: 100, segment: 1 },
    { lat: 0, lon: 0.01, ele: 120, segment: 1 },
    { lat: 40, lon: 40, ele: 1000, segment: 2 },
    { lat: 40, lon: 40.01, ele: 1010, segment: 2 },
  ])
  assert.ok(route.distance > 1 && route.distance < 3)
  assert.equal(route.ascent, 30)
  assert.equal(route.descent, 0)
  assert.equal(route.points[2].edgeDistance, 0)
})

test('avisa cuando faltan altitudes y valida la carrera anterior', () => {
  const route = routeMetrics([
    { lat: 0, lon: 0, ele: 100, segment: 1 },
    { lat: 0, lon: 0.01, ele: null, segment: 1 },
    { lat: 0, lon: 0.02, ele: 200, segment: 1 },
  ])
  assert.equal(route.missingElevation, true)
  assert.equal(route.ascent, 0)
  assert.deepEqual(validatePrevious({ distance: '18', hours: '2', minutes: '24' }), {
    distance: 18,
    minutes: 144,
  })
  assert.throws(() => validatePrevious({ distance: '', hours: '2', minutes: '24' }))
  assert.throws(() => validatePrevious({ distance: '18', hours: '1.5', minutes: '24' }))
})

test('la estrategia se solicita a FastAPI con el GPX y la referencia', async () => {
  const originalFetch = globalThis.fetch
  globalThis.fetch = async (path, options) => {
    assert.equal(path, '/api/strategy')
    assert.equal(options.method, 'POST')
    assert.equal(options.body.get('previous_distance_km'), '18')
    assert.equal(options.body.get('previous_time_minutes'), '144')
    assert.ok(options.body.get('gpx') instanceof Blob)
    return new Response(JSON.stringify({ estimatedTime: '2 h 30 min' }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  }
  try {
    const result = await requestStrategy(new Blob(['<gpx/>']), {
      distance: '18',
      hours: '2',
      minutes: '24',
    })
    assert.equal(result.estimatedTime, '2 h 30 min')
  } finally {
    globalThis.fetch = originalFetch
  }
})
