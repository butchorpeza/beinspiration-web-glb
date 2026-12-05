import { useEffect, useRef } from 'react'
import seq from '../sequence.json'

const IS_MOBILE = window.matchMedia('(pointer: coarse)').matches
const url = (state, i) =>
  `/seq/${state}/${IS_MOBILE ? 'mobile' : 'desktop'}/f${String(i).padStart(3, '0')}.webp`

/**
 * Pre-rendered Cycles film, scrubbed by scroll (progressRef.current: 0..1), blended across
 * time-of-day looks (weights: {golden, dusk, midnight}). A look's frames only download once
 * its weight is above zero; the first frames, the last frame (hand-off) and a coarse spread
 * load first so scrubbing is smooth early.
 */
export default function Sequence({ progressRef, weights, onFirstFrame }) {
  const canvasRef = useRef()
  const weightsRef = useRef(weights)
  const api = useRef(null)
  weightsRef.current = weights

  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d', { alpha: false })
    const sets = {} // state -> Image[]
    let raf
    let cancelled = false
    let firstSent = false
    let lastKey = ''

    const order = []
    const seen = new Set()
    const push = (i) => !seen.has(i) && i < seq.frames && (seen.add(i), order.push(i))
    push(seq.frames - 1) // the opening frame (desk shot) first
    push(0)
    for (const step of [8, 4, 2, 1]) for (let i = 0; i < seq.frames; i += step) push(i)

    const ensure = (state) => {
      if (sets[state]) return
      const imgs = (sets[state] = new Array(seq.frames))
      const loadNext = (k) => {
        if (cancelled || k >= order.length) return
        const i = order[k]
        const img = new Image()
        img.decoding = 'async'
        img.onload = img.onerror = () => {
          if (!firstSent && i === seq.frames - 1 && img.naturalWidth) {
            firstSent = true
            onFirstFrame?.()
          }
          lastKey = '' // force redraw with the new frame
          loadNext(k + 4)
        }
        img.src = url(state, i)
        imgs[i] = img
      }
      for (let k = 0; k < 4; k++) loadNext(k)
    }

    const nearest = (state, i) => {
      const imgs = sets[state]
      if (!imgs) return null
      for (let d = 0; d < seq.frames; d++) {
        for (const j of [i - d, i + d]) if (imgs[j]?.complete && imgs[j].naturalWidth) return imgs[j]
      }
      return null
    }

    const drawCover = (img, alpha) => {
      const cw = canvas.width
      const ch = canvas.height
      const s = Math.max(cw / img.naturalWidth, ch / img.naturalHeight)
      const w = img.naturalWidth * s
      const h = img.naturalHeight * s
      ctx.globalAlpha = alpha
      ctx.drawImage(img, (cw - w) / 2, (ch - h) / 2, w, h)
      ctx.globalAlpha = 1
    }

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio, 2)
      canvas.width = Math.round(window.innerWidth * dpr)
      canvas.height = Math.round(window.innerHeight * dpr)
      lastKey = ''
    }

    const tick = () => {
      const w = weightsRef.current
      const active = Object.entries(w).filter(([, v]) => v > 0.001).sort((a, b) => b[1] - a[1])
      active.forEach(([s]) => ensure(s))
      const i = Math.round(progressRef.current * (seq.frames - 1))
      const key = i + '|' + active.map(([s, v]) => s + v.toFixed(3)).join(',')
      if (key !== lastKey) {
        lastKey = key
        const imgs = active.map(([s, v]) => [nearest(s, i), v]).filter(([img]) => img)
        if (imgs.length) {
          // base look opaque, second look on top with its share of the blend
          drawCover(imgs[0][0], 1)
          if (imgs[1]) drawCover(imgs[1][0], imgs[1][1] / (imgs[0][1] + imgs[1][1]))
        }
      }
      raf = requestAnimationFrame(tick)
    }

    api.current = { ensure }
    resize()
    window.addEventListener('resize', resize)
    raf = requestAnimationFrame(tick)
    return () => {
      cancelled = true
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', resize)
    }
  }, [progressRef, onFirstFrame])

  return <canvas ref={canvasRef} className="seq" />
}
