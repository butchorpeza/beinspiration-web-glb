# Cinematic Cycles sequence: wide reference shot -> user's desk angle. Frames are scrubbed by scroll on the site.
import bpy, sys, os, math
from mathutils import Vector, Quaternion
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix, restore
a=sys.argv[sys.argv.index("--")+1:]
TEX,MAPJSON,OUTDIR=a[0],a[1],a[2]; FRAMES=int(a[3]); W,H=int(a[4]),int(a[5]); SAMPLES=int(a[6])
ONLY=[int(x) for x in a[7].split(",")] if len(a)>7 and a[7] else None
matfix.fix(TEX,MAPJSON); restore.restore(TEX, os.path.join(TEX,'Wood_Interior.FBX')); L.enable_gpu()
bpy.context.scene.view_settings.exposure=0.0
restore.lighting(os.environ.get('PRESET','day'))   # golden | dusk | midnight | day
restore.window_view(os.environ.get('WINDOW','none'), os.environ.get('PRESET','day'), TEX)   # what you see outside
sc=bpy.context.scene; cam=bpy.data.objects['Camera']
cam.data.sensor_fit='HORIZONTAL'
# start: the original wide camera (matches the reference image)
p0=cam.matrix_world.translation.copy(); q0=cam.matrix_world.to_quaternion(); hf0=cam.data.angle
# end: the desk shot picked in free-camera mode (three.js Y-up -> Blender Z-up)
px,py,pz=0.673,0.919,-0.448; yaw,pitch=math.radians(-132.5),math.radians(-0.4)
d3=Vector((-math.sin(yaw)*math.cos(pitch), math.sin(pitch), -math.cos(yaw)*math.cos(pitch)))
p1=Vector((px,-pz,py)); q1=Vector((d3.x,-d3.z,d3.y)).to_track_quat('-Z','Y'); hf1=math.radians(57.53)
if q0.dot(q1)<0: q1.negate()
def ease(t): return t*t*(3-2*t) if t<1 else 1.0   # smoothstep
def ease5(t): return t*t*t*(t*(6*t-15)+10)       # smootherstep: gentle start and settle
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=92
os.makedirs(OUTDIR, exist_ok=True)
cam.rotation_mode='QUATERNION'
for f in range(FRAMES):
    if ONLY and f not in ONLY: continue
    out=os.path.join(OUTDIR,"f%03d.jpg"%f)
    if os.path.exists(out): continue          # resumable
    t=ease5(f/(FRAMES-1))
    pos=p0.lerp(p1,t); pos.z+=math.sin(math.pi*t)*0.12   # slight crane lift mid-move
    cam.location=pos; cam.rotation_quaternion=q0.slerp(q1,t); cam.data.angle=hf0+(hf1-hf0)*t
    sc.render.filepath=out; bpy.ops.render.render(write_still=True); print("FRAME",f,flush=True)
print("SEQ DONE")
