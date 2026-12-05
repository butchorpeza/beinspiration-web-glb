import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix, restore
a=sys.argv[sys.argv.index("--")+1:]; TEX,MAPJSON,OUT,PRESET=a[:4]
matfix.fix(TEX,MAPJSON); restore.restore(TEX, os.path.join(TEX,'Wood_Interior.FBX')); L.enable_gpu(); restore.lighting(PRESET)
sc=bpy.context.scene; cam=sc.camera=bpy.data.objects['Camera']; cam.data.sensor_fit='HORIZONTAL'
sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.resolution_percentage=100
sc.cycles.samples=96; sc.cycles.use_denoising=True
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
sc.render.filepath=os.path.join(OUT,f"{PRESET}_wide.jpg"); bpy.ops.render.render(write_still=True)
# desk shot (same pose as the film's last frame)
px,py,pz=0.673,0.919,-0.448; yaw,pitch=math.radians(-132.5),math.radians(-0.4)
d3=Vector((-math.sin(yaw)*math.cos(pitch), math.sin(pitch), -math.cos(yaw)*math.cos(pitch)))
cam.location=(px,-pz,py); cam.rotation_mode='QUATERNION'; cam.rotation_quaternion=Vector((d3.x,-d3.z,d3.y)).to_track_quat('-Z','Y'); cam.data.angle=math.radians(57.53)
sc.render.filepath=os.path.join(OUT,f"{PRESET}_desk.jpg"); bpy.ops.render.render(write_still=True)
print("PREVIEW DONE",PRESET)
