import { useEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import pano from '../pano.json'

const IS_MOBILE = window.matchMedia('(pointer: coarse)').matches
const fileFor = (state) => `/pano/${state}_${IS_MOBILE ? '4k' : '8k'}.webp`

/**
 * 360° Cycles panoramas (one per time-of-day look) from the exact spot of the film's last frame,
 * blended in a shader by the time-of-day weights. Unlit and not tone-mapped: the pixels are
 * Cycles' own, so the hand-off from the film is seamless. Looking around = rotating the camera.
 */
const vertexShader = /* glsl */ `
  varying vec3 vDir;
  void main() {
    vDir = position;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`
const fragmentShader = /* glsl */ `
  uniform sampler2D tA;
  uniform sampler2D tB;
  uniform float mixB;
  uniform float yaw; // calibration: Blender equirect centre vs three.js -Z
  varying vec3 vDir;
  const float PI = 3.141592653589793;
  vec4 sampleEq(sampler2D t, vec3 d) {
    float c = cos(yaw), s = sin(yaw);
    vec3 r = vec3(c * d.x + s * d.z, d.y, -s * d.x + c * d.z);
    float u = atan(r.z, r.x) / (2.0 * PI) + 0.5;
    float v = asin(clamp(r.y, -1.0, 1.0)) / PI + 0.5;
    // seam-free mip selection where u wraps 1 → 0 (Tarini's trick)
    float u2 = fract(u + 0.5) - 0.5;
    float uu = fwidth(u) <= fwidth(u2) + 1e-6 ? u : u2;
    return texture2D(t, vec2(uu, v));
  }
  void main() {
    vec3 d = normalize(vDir);
    vec4 a = sampleEq(tA, d);
    vec4 col = mixB > 0.0 ? mix(a, sampleEq(tB, d), mixB) : a;
    gl_FragColor = vec4(col.rgb, 1.0);
    #include <colorspace_fragment>
  }
`

export default function Pano({ weights, onReady }) {
  const camera = useThree((s) => s.camera)
  const gl = useThree((s) => s.gl)
  const mesh = useRef()
  const [textures, setTextures] = useState({}) // state -> loaded texture
  const loading = useRef(new Set())

  // load a look's panorama only once it is (or is about to be) visible
  useEffect(() => {
    const loader = new THREE.TextureLoader()
    for (const [state, w] of Object.entries(weights)) {
      if (w <= 0.001 || textures[state] || loading.current.has(state)) continue
      loading.current.add(state)
      loader.load(fileFor(state), (tex) => {
        tex.colorSpace = THREE.SRGBColorSpace
        tex.wrapS = THREE.RepeatWrapping
        tex.anisotropy = gl.capabilities.getMaxAnisotropy()
        tex.minFilter = THREE.LinearMipmapLinearFilter
        setTextures((t) => ({ ...t, [state]: tex }))
      })
    }
  }, [weights, textures, gl])

  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        uniforms: {
          tA: { value: null },
          tB: { value: null },
          mixB: { value: 0 },
          yaw: { value: THREE.MathUtils.degToRad(pano.yawOffsetDeg) },
        },
        vertexShader,
        fragmentShader,
        side: THREE.BackSide,
        depthWrite: false,
      }),
    [],
  )

  // pick the two strongest loaded looks and their blend
  const ready = Object.keys(textures).length > 0
  useEffect(() => {
    const avail = Object.entries(weights)
      .filter(([s, w]) => w > 0.001 && textures[s])
      .sort((a, b) => b[1] - a[1])
    if (!avail.length) return
    const [[sa, wa], b] = avail
    material.uniforms.tA.value = textures[sa]
    material.uniforms.tB.value = b ? textures[b[0]] : textures[sa]
    material.uniforms.mixB.value = b ? b[1] / (wa + b[1]) : 0
  }, [weights, textures, material])

  useEffect(() => {
    if (!ready) return
    if (import.meta.env.DEV) window.__debug = { gl, camera, scene: mesh.current?.parent }
    const t = setTimeout(() => onReady?.(), 200)
    return () => clearTimeout(t)
  }, [ready, onReady, gl, camera])

  // the sphere travels with the camera, so only rotation matters (a true panorama)
  useFrame(() => mesh.current && mesh.current.position.copy(camera.position))

  return (
    <mesh ref={mesh} material={material} frustumCulled={false} renderOrder={-1} visible={ready}>
      <sphereGeometry args={[5, 96, 48]} />
    </mesh>
  )
}
