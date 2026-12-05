# Handoff prompt — "The Study" cinematic room website

Copy everything below the line into a new Claude Code session opened in this repository.

---

You are taking over a cinematic 3D website project. Read this whole brief before doing anything,
then read `README.md` and the scripts in `pipeline/`. Do not redo work that is already solved
below; the "gotchas" section exists because each item cost hours to discover.

## What the site is

A single full-screen page showing a photoreal study/reading room (walnut wall paneling, herringbone
oak floor, tall window, black desk + leather chair, walnut cabinet, plum velvet armchair, floor
globe lamp, wall shelves). No text on the page, only a thin loading bar.

- **Opens on the "desk shot"**: a 360° Cycles panorama shown in three.js; the visitor drags to look
  around (limits: 70° left, 50° right, ±28° up/down — the source scene is unfinished beyond that).
- **Scrolling down** plays a 120-frame Cycles film *backwards*: a pull-back from the desk shot to the
  wide shot. Scrolling up returns. The film's last frame and the panorama are rendered from the
  identical camera pose, so the hand-off is invisible (measured ~1% mean pixel difference).
- **Time of day ("weather")** follows the visitor's local clock and cross-fades live between three
  looks, each rendered separately in Cycles (film + panorama):
  - 07:30–17:30 golden hour · 17:30→19:00 fade to dusk · 19:00→20:30 fade to midnight ·
    20:30–05:00 midnight · 05:00→06:00→07:30 dawn back through dusk to golden.
  - Preview overrides: `?time=19.5` (fixed hour), `?cycle=120` (24 h in 120 s).
- **Window view**: the woodland HDRI from the source zip, graded per look (golden: natural;
  dusk: desaturated blue, dim; midnight: moonlit blue silhouettes). It is visible to camera/glossy
  rays only, so it does not change the approved room lighting.
- `?walk` opens a dev mode: the baked real-time GLB room with a free-fly camera and a
  "Copy camera" pose readout (used to pick shots).

Stack: React 19 + Vite 8, @react-three/fiber 9, drei 10, postprocessing, GSAP ScrollTrigger + Lenis.
Deploy target: Vercel (static Vite build, output `dist`).

## Source material (attached to the repo as a GitHub Release, not committed)

- `Beinspscene.zip` (~900 MB) → `Beinspiration_103.blend` + `Textures/` +
  `Textures/Wood_Interior.FBX` + reference renders. Download it with:
  `gh release download source-scene -R butchorpeza/beinspiration-web-glb -D ~/Downloads`
  (the user's original copy is also at `~/Downloads/Beinspscene.zip` on their Mac).
- Unzip to a scratch folder `$S/src`; copy `pipeline/*.py` to `$S/scripts/`,
  `pipeline/fbx_texture_map.json` to `$S/mapjson.txt`, and `npm i sharp` in `$S/tools`.
- Blender 5.1 at `/Applications/Blender.app`, Apple M2 GPU (Metal). Always run Blender with
  `-b --disable-autoexec`.
- Licensing: the scene's texture paths suggest it came from a third-party interior-scene pack.
  Keep the repo private unless the user confirms they have the rights to publish the assets.

## Current state (as of this handoff)

- Site code: done and verified (`src/`). Opening on desk shot, reversed film, time-of-day blending
  (film blends to within 0.8/255 of the exact mix; panorama blends correctly), full-DPR panorama.
- `public/seq/golden|dusk/…` and `public/pano/golden_*|dusk_*` are **temporary stand-ins** (old
  daylight renders, and a blue-tinted copy) used only to test blending. `public/seq/desktop|mobile`
  and `public/pano/room_*` are the old daylight look (book + lantern still on the desk) — delete
  once the real looks are in. There is no `midnight` asset yet → the site is blank at night hours
  until it is rendered.
- A full render was running on the user's Mac: `pipeline/render_all.sh` (golden → dusk → midnight;
  each = 120-frame film 1600×900 @128 spp + 8K panorama @128 spp, ~2 h per look) writing to
  `renders/` (gitignored). Check `renders/seq_<look>/` and `renders/pano_<look>.jpg`; `sequence.py`
  is resumable (skips frames that exist).
- Open decision for the user: render resolution. Options offered: keep 1600×900 + 8K (~6 h),
  1920×1080 + 12K (~9–10 h, recommended), or 2560×1440 + 16K (~17 h). Ask before restarting.

## Your remaining tasks

1. Finish (or, if the user chose a higher resolution, re-run) the renders:
   `pipeline/render_all.sh <scratch_dir> <repo>/renders` — keep the Mac awake
   (`caffeinate -i -w <pid>`), run in the background, never poll in a loop.
   For resolution changes edit the `1600 900` and `8192` arguments in `render_all.sh`,
   `sequence.json` (width/height), and the 4K mobile downscale in `convert_state.js`.
2. Convert each look: `node pipeline/convert_state.js <look> renders/seq_<look> renders/pano_<look>.jpg .`
   → `public/seq/<look>/{desktop,mobile}/f000–f119.webp`, `public/pano/<look>_{8k,4k}.webp`.
3. Delete the stand-ins and old daylight assets listed above.
4. Verify in a browser (measure, don't eyeball — the preview pane is often throttled):
   - `?time=12`, `?time=18.25`, `?time=20`, `?time=23`: at scroll top, render one frame of the 3D
     canvas and compare against `/seq/<look>/desktop/f119.webp` (expect mean abs diff ≲ 3/255);
     during fades compare against the weighted mix.
   - Mobile (375×812, touch): mobile assets load, framing cover-crops correctly.
   - No GLB / lightmap downloads on the normal page (only under `?walk`).
   - `npm run build` passes.
5. Update `README.md`, then help the user deploy to Vercel.

## Gotchas already solved (do not rediscover)

- **The .blend is a damaged 3ds Max conversion.** `pipeline/matfix.py` relinks textures by
  basename, resolves Max "Map #N" wrapper maps through the FBX connection graph
  (`fbx_texture_map.json`), pairs normal maps by `<name> nrm.jpg`, and unhooks Max
  reflection/gloss maps that were wired into *Metallic* (otherwise wood renders as metal).
- `pipeline/restore.py` swaps in the original full wall paneling, herringbone floor (F1–F6) and
  window glass from the FBX (same coordinates), sets wall paint `(0.26,0.225,0.225)`, tints the
  armchair plum and chair dark aubergine, removes the desk book + lantern
  (`DESK_REMOVE` + `Lamp_Lanterna*`), and defines `lighting(preset)` and `window_view(kind, …)`.
- Viewport-hidden but render-enabled objects are skipped by the glTF exporter → unhide them.
- Lighting presets (`restore.lighting`): golden = sun elev 30°/azim −30°, 30 W/m², color
  (1,.52,.22), sky (1,.6,.36)×2.6; dusk = no sun, sky (.22,.34,.75)×2.2, lamps 55%; midnight =
  moon 0.35, sky (.03,.05,.12)×1, lamps 100% (globe lamp 45 W, cabinet lamp 22 W, warm emission
  on globe shade + bulb). Exposure: golden 0.15, dusk 0.6, midnight 0.9. View transform AgX.
- **Panorama ↔ film alignment**: the shader in `src/components/Pano.jsx` uses
  `u = atan(r.z, r.x)/2π + 0.5`, `v = asin(r.y)/π + 0.5` with the direction rotated by
  `yawOffsetDeg = -90` (`src/pano.json`). Calibrated numerically against the last film frame; do not
  "fix" the sign. Seam-free mips use Tarini's fwidth trick.
- Camera shot (three.js, Y-up): position `[0.673, 0.919, -0.448]`, yaw −132.5°, pitch −0.4°,
  horizontal FOV 57.53° for 16:9. Blender = (x, −z, y). `CameraRig.jsx` reproduces the film's
  cover-crop as a FOV so the hand-off matches at any aspect ratio.
- Real-time baked room (only for `?walk`): Blender's Smart UV packed lightmaps at 12% utilisation →
  use xatlas (pip, into a local `pylib/`); normalise UV-set names before joining (`UVChannel_1` vs
  `UVMap` scramble textures); Blender glTF only exports UV sets a texture uses → a dummy occlusion
  texture on UV `LM` forces `TEXCOORD_1`; three.js `scene.environment` ignores `envMapIntensity`
  and double-lights lightmapped rooms → strip `getIBLIrradiance` in `onBeforeCompile`. Even so the
  converted geometry (overlapping thin trims) bakes with streaks — that's why the page uses
  Cycles panoramas instead. Don't spend time on the real-time path unless asked.
- Cycles bakes must join objects per group first (per-object bakes re-sync the scene each time),
  and use GPU only (CPU+GPU hybrid crashed).
- The browser preview pane in the Claude desktop app can be "hidden" and throttled (1 s timer
  alignment); render the canvas yourself in JS and compare pixels instead of trusting screenshots.

## Constraints from the user

- Ultra-realistic, cinematic, matches their reference image `Be_inspscenepng.png` in spirit.
- No text/overlays on the page. Desk stays empty.
- Show previews for review before any multi-hour render; ask before restarting renders.
- Keep it fast: 60 fps desktop, no lag on mobile (the page is images + one textured sphere).
