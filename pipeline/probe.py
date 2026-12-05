# Equirect reflection probe rendered from inside the lit room (same lighting as the bake)
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix, restore
a=sys.argv[sys.argv.index("--")+1:]; TEX,MAPJSON,OUT=a[0],a[1],a[2]
matfix.fix(TEX,MAPJSON); restore.restore(TEX, os.path.join(TEX,'Wood_Interior.FBX')); L.enable_gpu(); restore.daylight(6,5,220)
sc=bpy.context.scene
cd=bpy.data.cameras.new("Probe"); cd.type='PANO'
try: cd.panorama_type='EQUIRECTANGULAR'
except Exception: cd.cycles.panorama_type='EQUIRECTANGULAR'
co=bpy.data.objects.new("Probe",cd); sc.collection.objects.link(co)
co.location=(0.2,-0.4,1.3); co.rotation_euler=(math.radians(90),0,math.radians(-90))
sc.camera=co; sc.render.resolution_x=1024; sc.render.resolution_y=512; sc.render.resolution_percentage=100
sc.cycles.samples=128; sc.cycles.use_denoising=True
sc.render.image_settings.file_format='HDR'; sc.render.filepath=OUT
sc.view_settings.view_transform='Standard'
bpy.ops.render.render(write_still=True); print("PROBE",OUT)
