import test from 'node:test'
import assert from 'node:assert/strict'
import { routeMetrics } from '../src/lib/gpx.js'
import { buildLocalStrategy, validatePrevious } from '../src/lib/strategy.js'

test('no conecta segmentos GPX separados ni suma su desnivel', () => {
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
  const strategy = buildLocalStrategy(route, { distance: '18', hours: '2', minutes: '24' })
  assert.ok(strategy.segments.every((segment) => Math.abs(segment.elevationChange) < 40))
})

test('redondea el tiempo total una sola vez y valida la referencia', () => {
  const route = routeMetrics([
    { lat: 0, lon: 0, ele: 100, segment: 1 },
    { lat: 0, lon: 0.01, ele: 120, segment: 1 },
  ])
  const strategy = buildLocalStrategy(route, { distance: '1', hours: '0', minutes: '59' })
  const rounded = Math.round(strategy.segments.reduce((sum, segment) => sum + segment.minutes, 0))
  assert.equal(strategy.estimatedTime, `${Math.floor(rounded / 60)} h ${String(rounded % 60).padStart(2, '0')} min`)
  assert.throws(() => validatePrevious({ distance: '', hours: '2', minutes: '24' }))
  assert.throws(() => validatePrevious({ distance: '18', hours: '1.5', minutes: '24' }))
})

test('avisa cuando faltan altitudes y no inventa desnivel', () => {
  const route = routeMetrics([
    { lat: 0, lon: 0, ele: 100, segment: 1 },
    { lat: 0, lon: 0.01, ele: null, segment: 1 },
    { lat: 0, lon: 0.02, ele: 200, segment: 1 },
  ])
  assert.equal(route.missingElevation, true)
  assert.equal(route.ascent, 0)
  const strategy = buildLocalStrategy(route, { distance: '18', hours: '2', minutes: '24' })
  assert.match(strategy.note, /Faltan altitudes/)
})
