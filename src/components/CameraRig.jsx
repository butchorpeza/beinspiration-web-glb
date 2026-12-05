import { useEffect, useLayoutEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import seq from '../sequence.json'

/**
 * Real-time camera. It starts EXACTLY on the last frame of the Cycles sequence (same position,
 * rotation and the same cover-crop of a 16:9 frame), so the cross-fade from video to 3D is invisible.
 * Once `interactive` is true, drag (mouse or finger) to look around; the view eases with inertia.
 */
export const SHOT = {
  position: [0.673, 0.919, -0.448], // three.js world space (Y up)
  yawDeg: -132.5,
  pitchDeg: -0.4,
  hfovDeg: 57.53, // horizontal FOV of the 16:9 Cycles frames
}

const FRAME_ASPECT = seq.width / seq.height
// look-around range. The source scene is only modelled where the original cameras looked, so turning
// further right reveals unfinished floor; left/up/down are fully finished within these limits.
const LIMIT = {
  yawLeft: THREE.MathUtils.degToRad(70),
  yawRight: THREE.MathUtils.degToRad(50),
  pitch: THREE.MathUtils.degToRad(28),
}

export default function CameraRig({ interactive }) {
  const camera = useThree((s) => s.camera)
  const size = useThree((s) => s.size)
  const gl = useThree((s) => s.gl)

  // the cover-fit crop of a 16:9 frame, reproduced as a camera FOV
  useLayoutEffect(() => {
    const aspect = size.width / size.height
    const hfov = THREE.MathUtils.degToRad(SHOT.hfovDeg)
    const vfovFrame = 2 * Math.atan(Math.tan(hfov / 2) / FRAME_ASPECT)
    const vfov = aspect >= FRAME_ASPECT ? 2 * Math.atan(Math.tan(hfov / 2) / aspect) : vfovFrame
    camera.fov = THREE.MathUtils.radToDeg(vfov)
    camera.aspect = aspect
    camera.updateProjectionMatrix()
  }, [size, camera])

  const look = useRef({ yaw: 0, pitch: 0, tYaw: 0, tPitch: 0 })

  useEffect(() => {
    if (!interactive) return
    const el = gl.domElement
    let drag = null
    const down = (e) => {
      drag = { x: e.clientX, y: e.clientY }
      el.setPointerCapture(e.pointerId)
      el.style.cursor = 'grabbing'
    }
    const move = (e) => {
      if (!drag) return
      const k = 2.2 / Math.max(window.innerWidth, 600)
      const l = look.current
      l.tYaw = THREE.MathUtils.clamp(l.tYaw + (e.clientX - drag.x) * k, -LIMIT.yawRight, LIMIT.yawLeft)
      l.tPitch = THREE.MathUtils.clamp(l.tPitch + (e.clientY - drag.y) * k, -LIMIT.pitch, LIMIT.pitch)
      drag = { x: e.clientX, y: e.clientY }
    }
    const up = () => {
      drag = null
      el.style.cursor = 'grab'
    }
    el.style.cursor = 'grab'
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', up)
    return () => {
      el.style.cursor = ''
      el.removeEventListener('pointerdown', down)
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointercancel', up)
    }
  }, [interactive, gl])

  // when interaction is switched off (scrolling back into the film), glide back to the shot
  useEffect(() => {
    if (!interactive) look.current.tYaw = look.current.tPitch = 0
  }, [interactive])

  const pos = useRef(new THREE.Vector3(...SHOT.position))
  const euler = useRef(new THREE.Euler(0, 0, 0, 'YXZ'))
  useFrame((_, dt) => {
    const l = look.current
    l.yaw = THREE.MathUtils.damp(l.yaw, l.tYaw, 5, dt)
    l.pitch = THREE.MathUtils.damp(l.pitch, l.tPitch, 5, dt)
    camera.position.copy(pos.current)
    euler.current.set(
      THREE.MathUtils.degToRad(SHOT.pitchDeg) + l.pitch,
      THREE.MathUtils.degToRad(SHOT.yawDeg) + l.yaw,
      0,
    )
    camera.quaternion.setFromEuler(euler.current)
  })

  return null
}
