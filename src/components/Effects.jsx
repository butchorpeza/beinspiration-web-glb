import { EffectComposer, ToneMapping } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'

/**
 * Only AgX tone mapping (the same view transform Blender uses for the film and the bake),
 * plus MSAA on capable devices. No bloom/vignette/grain in 3D: those would differ from the
 * Cycles frames at the hand-off. The vignette + grain is a CSS layer over BOTH (see .grade).
 */
export default function Effects({ quality }) {
  return (
    <EffectComposer multisampling={quality === 'high' ? 4 : 0} enableNormalPass={false}>
      <ToneMapping mode={ToneMappingMode.AGX} />
    </EffectComposer>
  )
}
