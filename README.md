# The Study — cinematic 3D room (hybrid: Cycles film + Cycles 360° look-around)

```bash
npm install
npm run dev        # http://localhost:5173   (add ?walk for the free camera tools)
npm run build      # production build in dist/
```

The original Blender scene (`Beinspscene.zip`, ~900 MB) is attached to the **source-scene**
release, not committed (too large for Git):

```bash
gh release download source-scene -R butchorpeza/beinspiration-web-glb -D ~/Downloads
```

Deploy to **Vercel**: push this folder to GitHub → "Add New Project" on vercel.com → it detects Vite
(build `npm run build`, output `dist`). Or run `npx vercel` here.

## How the page works

0. **Opens on the desk shot** with drag-to-look-around (the Cycles panorama). Scrolling down plays
   the film backwards — a pull-back that reveals the room — ending on the wide shot.
1. **Scroll = film.** 120 frames rendered in Blender Cycles play as you scroll (Lenis + GSAP
   ScrollTrigger). Photoreal, identical on every device, costs no GPU (it's images on a 2D canvas).
2. **End of film = look around.** The last frame is the exact desk shot. A Cycles **360° panorama**
   rendered from that same spot fades in on top (measured difference vs. the last frame: ~1% per
   pixel), then you drag to look around (70° left, 50° right, ±28° up/down — the source scene is
   unfinished beyond that). It is one image shown as a three.js background: 60 fps on any phone.
3. **One grade over both** (CSS vignette + film grain); everything is Cycles + AgX, so it matches.

Why a panorama instead of the real-time model: this scene is a 3ds Max conversion full of
overlapping thin trim pieces; baked lightmaps on it streak and blotch, and real-time lighting can't
match Cycles. The panorama is the same renderer as the film, so the hand-off is seamless. The
baked real-time room still works as a dev tool at `?walk` (fly around, copy camera poses).

```
public/
  seq/desktop/f000–f119.webp   film frames 1600×900, 12 MB   (seq/mobile: 960×540, 4.4 MB)
  pano/room_8k.webp            360° Cycles panorama, 4.5 MB  (room_4k.webp for phones: 1.2 MB)
  models/, lightmaps/, env/    real-time room for ?walk only (never downloaded by the page)
src/
  App.jsx                      scroll track, film → panorama hand-off, lazy-loads ?walk tools
  sequence.json, pano.json     frame count/size, panorama files + yaw calibration
  components/
    Sequence.jsx               progressive frame loader + scroll-scrubbed canvas
    Pano.jsx                   panorama as scene background (no lighting, no tone mapping)
    CameraRig.jsx              hand-off camera (SHOT, same cover-crop as the frames) + drag-to-look
    Loader.jsx                 minimal progress bar
    Room.jsx, Effects.jsx,
    FreeCam.jsx, WalkHud.jsx   ?walk dev tools (baked real-time room)
pipeline/                      the Blender/Node scripts that made every asset (see below)
```

## What was done to the Blender scene

The .blend was a 3ds Max conversion that had lost a lot; it was restored from the
`Wood_Interior.FBX` in the same zip (same coordinates):

- **Textures**: relinked 30+ missing maps by resolving 3ds Max wrapper maps through the FBX node graph;
  normal maps paired by `<name> nrm.jpg`; Max reflection/gloss maps unhooked from *Metallic*.
- **Geometry**: original full wall paneling (fills the missing section), herringbone oak floor
  (F1–F6 planks), window glass, all swapped in from the FBX.
- **Look**: grey-mauve wall paint, plum velvet armchair, dark aubergine leather chair (tints on the
  original textures), soft window daylight (sky + soft sun + window fill), AgX view transform.

### Real-time bake (what the pipeline does — `pipeline/bake.py`)

1. Decimate meshes > 4k faces (capped 25k): 2.1M → ~700k faces. Apply scale.
2. Split into 3 groups of equal surface area, one UV set per object (`UVMap`), join each group.
3. **Lightmap UVs with xatlas** (tight packing, ~88% utilisation, even ~140 texels/m).
   Blender's Smart UV Project packed long thin triangles very poorly (12% usage → black seams).
4. Normals facing check: bake twice (as-is, flipped) at low res, keep the side each face is lit from.
5. Bake **Diffuse, Direct + Indirect, Color off**, 2048², 256 samples, margin 8 → EXR.
6. Restore materials; add a dummy occlusion texture on UV `LM` so the glTF exporter keeps `TEXCOORD_1`.
7. Export GLB (no lights), then:

```bash
npx @gltf-transform/cli optimize room_raw.glb public/models/room.glb \
  --compress meshopt --texture-compress webp --texture-size 2048 \
  --simplify false --join false --instance false --flatten false
```

`--join/--instance false` keep the lightmap groups and transforms intact; `--simplify false` keeps
lightmap UVs where they were baked. For KTX2 (less GPU memory) install KTX-Software and use
`gltf-transform etc1s` / `uastc`, then add a KTX2 loader to `useGLTF`.

### Film render (`sequence.py`)

Same restored scene and lighting, Cycles 128 samples + OpenImageDenoise, 1600×900, 120 frames,
camera eased (smootherstep) from the wide reference shot to the desk shot with a slight crane lift.
~48 s/frame on an M2. Frames → WebP (desktop 1600, mobile 960).

## Adding more shots later

Open `?walk`, fly to a view, **Copy camera**, and send the pose. Each new move = another Cycles
sequence segment appended to the film; the real-time hand-off can stay at the end or move.
