import { Suspense, lazy, useCallback, useEffect, useRef, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import * as THREE from 'three'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import Lenis from 'lenis'
import lightmaps from './lightmaps.json'

import CameraRig from './components/CameraRig.jsx'
import Pano from './components/Pano.jsx'
import Loader from './components/Loader.jsx'
import Sequence from './components/Sequence.jsx'
import { useTimeOfDay } from './timeofday.js'
// the baked real-time room is only a dev tool now (?walk): load its code + 26 MB model on demand
const Room = lazy(() => import('./components/Room.jsx'))
const Effects = lazy(() => import('./components/Effects.jsx'))
const FreeCam = lazy(() => import('./components/FreeCam.jsx'))
const WalkHud = lazy(() => import('./components/WalkHud.jsx'))

gsap.registerPlugin(ScrollTrigger)
const WALK_TOOLS = new URLSearchParams(location.search).has('walk')

/**
 * Hybrid page:
 *   scroll 0 → 100%  : pre-rendered Cycles film (photoreal, identical on every device)
 *   end of the film  : the real-time 3D room fades in on the exact same frame → drag to look around
 * Open with ?walk for the free camera tools (finding new shots).
 */
export default function App() {
  const [quality, setQuality] = useState(() =>
    window.matchMedia('(pointer: coarse)').matches ? 'low' : 'high',
  )
  // The page only draws one panorama image: cheap at full sharpness, so use the screen's real
  // pixel density (Retina = 2). Only the ?walk 3D room needs the adaptive [1, 1.5] cap.
  const fullDpr = Math.min(2, window.devicePixelRatio || 1)
  const [dpr, setDpr] = useState(WALK_TOOLS ? (quality === 'high' ? 1.5 : 1) : fullDpr)
  const [walk, setWalk] = useState(WALK_TOOLS)

  const weights = useTimeOfDay() // {golden, dusk, midnight} from the visitor's local time
  // film position 0 (wide shot) .. 1 (desk shot). The page OPENS on the desk shot (look-around);
  // scrolling down plays the film backwards: a pull-back that reveals the whole room.
  const progress = useRef(1) // read per frame, no re-renders
  const [filmReady, setFilmReady] = useState(false)
  const [roomReady, setRoomReady] = useState(false)
  const [phase, setPhase] = useState('live') // 'film' | 'blend' | 'live'

  // Lenis smooth scroll + ScrollTrigger scrubbing the film
  useEffect(() => {
    if (WALK_TOOLS) return
    const lenis = new Lenis({ lerp: 0.08, smoothWheel: true, syncTouch: true })
    lenis.on('scroll', ScrollTrigger.update)
    const raf = (t) => lenis.raf(t * 1000)
    gsap.ticker.add(raf)
    gsap.ticker.lagSmoothing(0)
    const st = ScrollTrigger.create({
      trigger: '.scroll-track',
      start: 'top top',
      end: 'bottom bottom',
      onUpdate: (self) => {
        const pos = 1 - self.progress // scroll down = pull back toward the wide shot
        progress.current = pos
        setPhase(pos > 0.995 ? 'live' : pos > 0.85 ? 'blend' : 'film')
      },
    })
    return () => {
      st.kill()
      gsap.ticker.remove(raf)
      lenis.destroy()
    }
  }, [])

  const live = phase === 'live' && roomReady
  const onFirstFrame = useCallback(() => setFilmReady(true), [])
  const onRoomReady = useCallback(() => setRoomReady(true), [])

  return (
    <>
      <div className="scroll-track" style={{ height: WALK_TOOLS ? '100svh' : '520svh' }}>
        <div className="stage">
          {!WALK_TOOLS && <Sequence progressRef={progress} weights={weights} onFirstFrame={onFirstFrame} />}

          <div className={`canvas-wrap ${live || WALK_TOOLS ? 'canvas-wrap--on' : ''}`}>
            <Canvas
              dpr={dpr}
              // the GPU sits idle while the film plays; 3D starts rendering just before the hand-off
              frameloop={phase === 'film' && !WALK_TOOLS ? 'never' : 'always'}
              camera={{ near: 0.05, far: 50, fov: 45, position: [0, 1.5, 3] }}
              gl={{
                antialias: false,
                powerPreference: 'high-performance',
                stencil: false,
                toneMapping: THREE.NoToneMapping, // pano is already graded by Cycles (AgX); 3D dev mode uses <Effects/>
                toneMappingExposure: lightmaps.exposure,
              }}
            >
              <PerformanceMonitor
                bounds={() => [45, 58]}
                flipflops={3}
                onDecline={() => {
                  setQuality('low')
                  if (WALK_TOOLS) setDpr(1)
                }}
                onIncline={() => {
                  setQuality('high')
                  if (WALK_TOOLS) setDpr(Math.min(1.5, window.devicePixelRatio))
                }}
                onFallback={() => {
                  setQuality('low')
                  if (WALK_TOOLS) setDpr(1)
                }}
              >
                <Suspense fallback={null}>
                  {WALK_TOOLS ? (
                    // dev tool: the baked real-time room, free flying
                    <>
                      <Room quality={quality} onReady={onRoomReady} />
                      {walk ? <FreeCam /> : <CameraRig interactive />}
                      <Effects quality={quality} />
                    </>
                  ) : (
                    // the page: Cycles 360° panorama from the film's final camera position
                    <>
                      <Pano weights={weights} onReady={onRoomReady} />
                      <CameraRig interactive={live} />
                    </>
                  )}
                </Suspense>
              </PerformanceMonitor>
            </Canvas>
          </div>

          {/* one cinematic grade over BOTH film and 3D so the hand-off is seamless */}
          <div className="grade" aria-hidden />
        </div>
      </div>

      {WALK_TOOLS && (
        <Suspense fallback={null}>
          <WalkHud walk={walk} setWalk={setWalk} />
        </Suspense>
      )}
      <Loader ready={WALK_TOOLS ? roomReady : filmReady} />
    </>
  )
}
