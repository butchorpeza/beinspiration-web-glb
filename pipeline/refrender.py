# Cycles reference at the user's chosen web camera (three.js y-up -> Blender z-up)
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix
a=sys.argv[sys.argv.index("--")+1:]; OUT,TEX,MAPJSON=a[0],a[1],a[2]
matfix.fix(TEX,MAPJSON); L.enable_gpu(); L.setup(22,-25,16,3,110)
px,py,pz=0.673,0.919,-0.448; yaw,pitch=math.radians(-132.5),math.radians(-0.4)
d3=Vector((-math.sin(yaw)*math.cos(pitch), math.sin(pitch), -math.cos(yaw)*math.cos(pitch)))
d=Vector((d3.x,-d3.z,d3.y))
sc=bpy.context.scene; c=sc.camera
c.location=(px,-pz,py); c.rotation_mode='QUATERNION'; c.rotation_quaternion=d.to_track_quat('-Z','Y')
asp=1600/995; vf=math.radians(37.7); hf=2*math.atan(math.tan(vf/2)*asp)
c.data.sensor_fit='HORIZONTAL'; c.data.angle=hf; c.data.shift_x=c.data.shift_y=0
sc.render.resolution_x=1600; sc.render.resolution_y=995; sc.render.resolution_percentage=100
sc.cycles.samples=128; sc.cycles.use_denoising=True; sc.view_settings.exposure=0.3
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print("DONE",math.degrees(hf))
