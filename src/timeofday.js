import { useEffect, useState } from 'react'

/**
 * Time-of-day "weather" driven by the visitor's local clock.
 * Keyframes (hours) → which Cycles-rendered look is shown; between keyframes the two looks
 * cross-fade (every look is rendered from identical cameras, so a pixel blend reads as the light
 * itself changing).
 */
export const STATES = ['golden', 'dusk', 'midnight']

const KEYS = [
  [0, 'midnight'],
  [5, 'midnight'],
  [6, 'dusk'], //      dawn blue hour
  [7.5, 'golden'],
  [17.5, 'golden'],
  [19, 'dusk'], //     evening blue hour
  [20.5, 'midnight'],
  [24, 'midnight'],
]

/** {golden: w, dusk: w, midnight: w} summing to 1 (at most two non-zero) for an hour 0..24 */
export function weightsAt(hour) {
  const h = ((hour % 24) + 24) % 24
  const w = Object.fromEntries(STATES.map((s) => [s, 0]))
  for (let i = 0; i < KEYS.length - 1; i++) {
    const [h0, s0] = KEYS[i]
    const [h1, s1] = KEYS[i + 1]
    if (h >= h0 && h <= h1) {
      const t = h1 === h0 ? 0 : (h - h0) / (h1 - h0)
      const e = t * t * (3 - 2 * t) // smoothstep: gentle start and end of each fade
      w[s0] += 1 - e
      w[s1] += e
      break
    }
  }
  return w
}

const params = new URLSearchParams(location.search)

/** Current hour as a float. Overrides for previewing: ?time=19.5  ·  ?cycle=120 (24 h in 120 s) */
function currentHour(startMs) {
  if (params.has('time')) return parseFloat(params.get('time'))
  if (params.has('cycle')) {
    const secs = Math.max(10, parseFloat(params.get('cycle')))
    return (((Date.now() - startMs) / 1000 / secs) * 24 + 17) % 24 // demo starts at 17:00
  }
  const d = new Date()
  return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600
}

/** React hook: live weights. Updates every 20 s (every frame-ish in ?cycle demo mode). */
export function useTimeOfDay() {
  const [start] = useState(() => Date.now())
  const [w, setW] = useState(() => weightsAt(currentHour(start)))
  useEffect(() => {
    const ms = params.has('cycle') ? 100 : 20000
    const id = setInterval(() => setW(weightsAt(currentHour(start))), ms)
    return () => clearInterval(id)
  }, [start])
  return w
}
