# 360° Cycles panorama from the exact hand-off position (= last film frame's camera position)
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix, restore
a=sys.argv[sys.argv.index("--")+1:]; TEX,MAPJSON,OUT=a[0],a[1],a[2]; W=int(a[3]); SAMPLES=int(a[4])
matfix.fix(TEX,MAPJSON); restore.restore(TEX, os.path.join(TEX,'Wood_Interior.FBX')); L.enable_gpu()
bpy.context.scene.view_settings.exposure=0.0
restore.lighting(os.environ.get('PRESET','day'))   # golden | dusk | midnight | day
restore.window_view(os.environ.get('WINDOW','none'), os.environ.get('PRESET','day'), TEX)   # what you see outside
sc=bpy.context.scene
cd=bpy.data.cameras.new("Pano"); cd.type='PANO'
try: cd.panorama_type='EQUIRECTANGULAR'
except Exception: cd.cycles.panorama_type='EQUIRECTANGULAR'
co=bpy.data.objects.new("Pano",cd); sc.collection.objects.link(co)
px,py,pz=0.673,0.919,-0.448
co.location=(px,-pz,py)
# camera looks along Blender +Y (= three.js -Z) at the image centre, Z up
co.rotation_euler=(math.radians(90),0,0)
sc.camera=co; sc.render.resolution_x=W; sc.render.resolution_y=W//2; sc.render.resolution_percentage=100
sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=93
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print("PANO DONE")
