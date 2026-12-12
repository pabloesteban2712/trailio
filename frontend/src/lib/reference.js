export function validatePrevious(previous) {
  const distance = Number(previous.distance)
  const hours = Number(previous.hours)
  const minutes = Number(previous.minutes)
  const totalMinutes = hours * 60 + minutes
  if (
    String(previous.distance).trim() === '' ||
    String(previous.hours).trim() === '' ||
    String(previous.minutes).trim() === '' ||
    !Number.isFinite(distance) ||
    distance <= 0 ||
    !Number.isInteger(hours) ||
    hours < 0 ||
    hours > 99 ||
    !Number.isInteger(minutes) ||
    minutes < 0 ||
    minutes > 59 ||
    !Number.isFinite(totalMinutes) ||
    totalMinutes <= 0 ||
    !Number.isFinite(totalMinutes / distance)
  ) {
    throw new Error('Introduce una distancia y un tiempo válidos de tu carrera anterior.')
  }
  return { distance, minutes: totalMinutes }
}
