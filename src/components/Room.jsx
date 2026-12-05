import { useEffect, useLayoutEffect, useMemo } from 'react'
import { useGLTF, useTexture, Environment } from '@react-three/drei'
import { useThree } from '@react-three/fiber'
import * as THREE from 'three'
import lightmaps from '../lightmaps.json'

export const IS_MOBILE = typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches
// desktop: 2048px textures (sharp close-ups) · phones: 1024px textures (¼ the memory, 10 MB download)
export const MODEL = IS_MOBILE ? '/models/room_mobile.glb' : '/models/room.glb'

/**
 * The room. All lighting is BAKED in Blender (Cycles) into lightmaps that live
 * on the second UV set (TEXCOORD_1 → three's `uv1`, texture.channel = 1).
 * There are zero real-time lights. The environment map only adds reflections.
 */
export default function Room({ quality, onReady }) {
  const { scene } = useGLTF(MODEL) // meshopt decoding is built into drei's useGLTF

  // phones get 1024px lightmaps (¼ the GPU memory); desktops get 2048px
  const lmTextures = useTexture(lightmaps.maps.map((m) => (IS_MOBILE ? m.urlLow : m.url)))

  // prepare lightmap textures once
  useMemo(() => {
    lmTextures.forEach((t) => {
      t.flipY = false // glTF UV convention
      t.channel = 1 // read from the lightmap UV set
      t.colorSpace = THREE.SRGBColorSpace // stored gamma-encoded for 8-bit precision in the darks
      t.anisotropy = 4
      t.needsUpdate = true
    })
  }, [lmTextures])

  const gl = useThree((s) => s.gl)
  const camera = useThree((s) => s.camera)
  useLayoutEffect(() => {
    if (import.meta.env.DEV) window.__debug = { scene, gl, camera, THREE } // handy for tuning in the console
    scene.traverse((obj) => {
      if (!obj.isMesh) return
      obj.castShadow = obj.receiveShadow = false
      obj.matrixAutoUpdate = false // static scene: skip per-frame matrix math
      obj.updateMatrix()

      const group = findLightmapGroup(obj)
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material]

      const next = mats.map((src) => {
        const m = src.clone() // a material can be shared by meshes in different lightmap groups
        // the GLB carries a 4×4 white "occlusion" texture only to force Blender to export the
        // lightmap UV set — drop it, the real lightmap replaces it
        m.aoMap = null
        if (group !== null) {
          const info = lightmaps.maps[group]
          m.lightMap = lmTextures[group]
          // baked "diffuse lighting" ×π matches three's Lambert; ×scale undoes the 8-bit range packing
          m.lightMapIntensity = Math.PI * info.scale * lightmaps.intensity
          // Diffuse light comes ONLY from the bake. three.js would otherwise add the environment's
          // diffuse light on top (scene.environment ignores envMapIntensity), lighting the room
          // twice and washing it out. Strip that term; keep the environment's reflections.
          m.onBeforeCompile = (shader) => {
            shader.fragmentShader = shader.fragmentShader.replace(
              '#include <lights_fragment_maps>',
              THREE.ShaderChunk.lights_fragment_maps.replace(
                'iblIrradiance += getIBLIrradiance( geometryNormal );',
                '',
              ),
            )
          }
          m.customProgramCacheKey = () => 'baked-lightmap'
        }
        if (obj.name.startsWith('GLASS') || /glass/i.test(src.name)) {
          m.transparent = true
          m.opacity = 0.25
          m.depthWrite = false
          m.envMapIntensity = 1.5
        }
        return m
      })
      obj.material = Array.isArray(obj.material) ? next : next[0]
    })
  }, [scene, lmTextures])

  // tell the page the room is ready (assets loaded + materials prepared)
  useEffect(() => {
    const t = setTimeout(() => onReady?.(), 300)
    return () => clearTimeout(t)
  }, [onReady])

  return (
    <>
      {/* Reflection probe rendered from inside the room in Blender, so reflections
          show the actual room + window instead of a random outdoor HDRI */}
      <Environment
        files={lightmaps.envMap}
        environmentIntensity={lightmaps.envIntensity}
        resolution={quality === 'high' ? 256 : 128}
      />
      <primitive object={scene} />
    </>
  )
}

function findLightmapGroup(obj) {
  for (let o = obj; o; o = o.parent) {
    const m = /^LM_(\d+)/.exec(o.name)
    if (m) return Number(m[1])
  }
  return null
}

useGLTF.preload(MODEL)
