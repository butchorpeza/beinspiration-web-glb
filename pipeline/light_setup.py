# shared golden-hour lighting setup (imported by test render and bake)
import bpy, math
from mathutils import Vector
def enable_gpu():
    p=bpy.context.preferences.addons['cycles'].preferences
    for t in ('METAL','OPTIX','CUDA'):
        try: p.compute_device_type=t; break
        except Exception: pass
    p.get_devices()
    for d in p.devices: d.use = (d.type != 'CPU')
    bpy.context.scene.cycles.device='GPU'
    print("DEVICES",[(d.name,d.type,d.use) for d in p.devices])
def setup(elev=22, azim=-25, sun_strength=6.0, sky=1.2, fill=300.0):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='None'; sc.view_settings.exposure=0
    sun=bpy.data.objects['Direct Sun']
    e,a=math.radians(elev),math.radians(azim)
    d=Vector((-math.cos(e)*math.cos(a), -math.cos(e)*math.sin(a), -math.sin(e)))  # travel direction (into room = -x)
    sun.rotation_mode='QUATERNION'; sun.rotation_quaternion=(-d).to_track_quat('Z','Y')
    sun.data.energy=sun_strength; sun.data.color=(1.0,0.66,0.38); sun.data.angle=math.radians(1.5)
    # sky: soft warm-blue world, seen only through the window
    w=sc.world; w.use_nodes=True; nt=w.node_tree
    bg=next((n for n in nt.nodes if n.type=='BACKGROUND'),None) or nt.nodes.new('ShaderNodeBackground')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD'); nt.links.new(bg.outputs[0],out.inputs[0])
    bg.inputs[0].default_value=(0.55,0.65,0.85,1); bg.inputs[1].default_value=sky
    # window glass must not block sun / sky
    for o in sc.objects:
        if any(s.material and s.material.name in('glass',) for s in o.material_slots) or 'glass' in o.name.lower():
            o.visible_shadow=False
    sc.cycles.max_bounces=6; sc.cycles.diffuse_bounces=4; sc.cycles.glossy_bounces=2; sc.cycles.transmission_bounces=4
    ld=bpy.data.lights.new("WindowFill","AREA"); ld.shape='RECTANGLE'; ld.size=1.15; ld.size_y=1.9
    ld.energy=fill; ld.color=(1.0,0.86,0.72)
    lo=bpy.data.objects.new("WindowFill",ld); sc.collection.objects.link(lo)
    lo.location=(2.80,-0.53,1.75); lo.rotation_mode='QUATERNION'; lo.rotation_quaternion=Vector((1,0,0)).to_track_quat('Z','Y')
    return sun
