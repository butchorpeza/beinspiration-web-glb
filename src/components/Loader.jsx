import { useEffect, useState } from 'react'

/**
 * Minimal loading screen: a thin bar that creeps forward until the first film frame is ready,
 * then completes and fades. (The rest of the film and the 3D room stream in behind the scenes.)
 */
export default function Loader({ ready }) {
  const [p, setP] = useState(0)
  const [done, setDone] = useState(false)

  useEffect(() => {
    let raf
    const tick = () => {
      setP((v) => (ready ? Math.min(100, v + (100 - v) * 0.2 + 0.5) : v + (90 - v) * 0.02))
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [ready])

  useEffect(() => {
    if (ready && p >= 100) {
      const t = setTimeout(() => setDone(true), 300)
      return () => clearTimeout(t)
    }
  }, [ready, p])

  return (
    <div className={`loader ${done ? 'loader--done' : ''}`} aria-hidden={done}>
      <div className="loader__inner">
        <div className="loader__bar">
          <span style={{ transform: `scaleX(${p / 100})` }} />
        </div>
      </div>
    </div>
  )
}
