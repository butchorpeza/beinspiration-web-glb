import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { MODEL } from './Room.jsx'

/**
 * Free-walk camera for finding shots.
 *  - Drag (mouse or finger) to look around
 *  - W A S D / arrow keys to walk, Q / E to go down / up, hold Shift to move faster
 *  - Mouse wheel to zoom (field of view)
 * Publishes the current pose for the HUD (see WalkHud.jsx) via a window event.
 */
export default function FreeCam() {
  const { camera, gl } = useThree()
  const { cameras } = useGLTF(MODEL)
  const keys = useRef({})
  const look = useRef({ yaw: 0, pitch: 0 })

  // start from wherever the camera currently is
  useEffect(() => {
    // opened straight in walk mode (?walk): start at the Blender camera instead of the default spot
    if (camera.position.distanceTo(new THREE.Vector3(0, 1.5, 3)) < 1e-3 && cameras[0]) {
      cameras[0].updateWorldMatrix(true, false)
      cameras[0].matrixWorld.decompose(camera.position, camera.quaternion, new THREE.Vector3())
    }
    const e = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ')
    look.current = { yaw: e.y, pitch: e.x }

    const el = gl.domElement
    let drag = null
    const down = (ev) => {
      drag = { x: ev.clientX, y: ev.clientY }
      el.setPointerCapture(ev.pointerId)
    }
    const move = (ev) => {
      if (!drag) return
      const dx = ev.clientX - drag.x
      const dy = ev.clientY - drag.y
      drag = { x: ev.clientX, y: ev.clientY }
      look.current.yaw -= dx * 0.0035
      look.current.pitch = THREE.MathUtils.clamp(look.current.pitch - dy * 0.0035, -1.45, 1.45)
    }
    const up = () => (drag = null)
    const wheel = (ev) => {
      ev.preventDefault()
      camera.fov = THREE.MathUtils.clamp(camera.fov + ev.deltaY * 0.02, 15, 100)
      camera.updateProjectionMatrix()
    }
    const kd = (ev) => (keys.current[ev.code] = true)
    const ku = (ev) => (keys.current[ev.code] = false)

    el.style.cursor = 'grab'
    el.style.touchAction = 'none'
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', up)
    el.addEventListener('wheel', wheel, { passive: false })
    window.addEventListener('keydown', kd)
    window.addEventListener('keyup', ku)
    return () => {
      el.style.cursor = ''
      el.style.touchAction = ''
      el.removeEventListener('pointerdown', down)
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointercancel', up)
      el.removeEventListener('wheel', wheel)
      window.removeEventListener('keydown', kd)
      window.removeEventListener('keyup', ku)
    }
  }, [camera, gl, cameras])

  const fwd = new THREE.Vector3()
  const right = new THREE.Vector3()
  const last = useRef(0)

  useFrame(({ clock }, dt) => {
    const k = keys.current
    camera.quaternion.setFromEuler(new THREE.Euler(look.current.pitch, look.current.yaw, 0, 'YXZ'))

    const speed = (k.ShiftLeft || k.ShiftRight ? 3 : 1.2) * dt
    camera.getWorldDirection(fwd)
    fwd.y = 0
    fwd.normalize()
    right.crossVectors(fwd, camera.up).normalize()
    if (k.KeyW || k.ArrowUp) camera.position.addScaledVector(fwd, speed)
    if (k.KeyS || k.ArrowDown) camera.position.addScaledVector(fwd, -speed)
    if (k.KeyD || k.ArrowRight) camera.position.addScaledVector(right, speed)
    if (k.KeyA || k.ArrowLeft) camera.position.addScaledVector(right, -speed)
    if (k.KeyE) camera.position.y += speed
    if (k.KeyQ) camera.position.y -= speed

    if (clock.elapsedTime - last.current > 0.15) {
      last.current = clock.elapsedTime
      const p = camera.position
      const q = camera.quaternion
      window.dispatchEvent(
        new CustomEvent('campose', {
          detail: {
            position: [p.x, p.y, p.z].map((v) => +v.toFixed(3)),
            quaternion: [q.x, q.y, q.z, q.w].map((v) => +v.toFixed(4)),
            yawDeg: +THREE.MathUtils.radToDeg(look.current.yaw).toFixed(1),
            pitchDeg: +THREE.MathUtils.radToDeg(look.current.pitch).toFixed(1),
            fov: +camera.fov.toFixed(1),
            aspect: +camera.aspect.toFixed(3),
          },
        }),
      )
    }
  })

  return null
}
