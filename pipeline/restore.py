# Restore the original look (reference image): FBX paneling/floor/glass, paint & fabric colours, daylight.
import bpy, os, math
from mathutils import Vector
PANEL_PREFIX=("Object736","Object739","Object673","Object738","Object107","Object008")
FBX_KEEP=("Object008","Object107","Object673","Object736","Object738","Object739",
          "Object750","Object751","Object752","Object753","Object754","Text001","glass_window","object297")
DESK_REMOVE=("Object786","Object787","Object788","Object789","Box004","Line010","Line011","Object790")

def _tex_node(nt, path, noncolor=False):
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=bpy.data.images.load(path, check_existing=True)
    if noncolor: n.image.colorspace_settings.name='Non-Color'
    return n
def _bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def _tint(m, rgb):
    nt=m.node_tree; b=_bsdf(m); inp=b.inputs['Base Color']
    if inp.is_linked:
        src=inp.links[0].from_socket
        mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1.0
        nt.links.new(src, mix.inputs[6]); mix.inputs[7].default_value=(*rgb,1); nt.links.new(mix.outputs[2], inp)
    else: inp.default_value=(*rgb,1)
def restore(tex, fbx):
    sc=bpy.context.scene
    # 1) swap .blend's split/partial paneling for the FBX originals (fills the missing wall section)
    panel_mat=bpy.data.materials.get("Material #23")
    for o in list(sc.objects):
        if o.type=='MESH' and o.name.startswith(PANEL_PREFIX): bpy.data.objects.remove(o)
    floor=bpy.data.objects.get("Plane")
    if floor and floor.material_slots and floor.material_slots[0].material and floor.material_slots[0].material.name.startswith("Wooden_Planks"):
        bpy.data.objects.remove(floor)
    before=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=fbx)
    new=[o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.split('.')[0] not in FBX_KEEP: bpy.data.objects.remove(o)
    kept=[o for o in bpy.data.objects if o in set(new)]
    for o in kept:
        o.parent=None
        for s in o.material_slots:
            if not s.material: continue
            n=s.material.name
            if n.startswith("Material #23") and panel_mat: s.material=panel_mat
            elif n in ("F1","F2","F3","F4","F5","F6"):
                m=s.material; nt=m.node_tree; b=_bsdf(m)
                for x in [x for x in nt.nodes if x.type=='TEX_IMAGE' and not (x.image and os.path.exists(bpy.path.abspath(x.image.filepath)))]: nt.nodes.remove(x)
                for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
                b.inputs['Metallic'].default_value=0; b.inputs['Roughness'].default_value=0.42
                base=_tex_node(nt, os.path.join(tex,f"{n}plank001.jpg")); nt.links.new(base.outputs[0], b.inputs['Base Color'])
                nm=nt.nodes.get("Normal Map") or next((x for x in nt.nodes if x.type=='NORMAL_MAP'),None)
                p=os.path.join(tex,f"{n}plank001 nrm.jpg")
                if os.path.exists(p):
                    if nm is None: nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs[0], b.inputs['Normal'])
                    t=_tex_node(nt,p,True); nt.links.new(t.outputs[0], nm.inputs['Color']); nm.inputs['Strength'].default_value=0.6
            elif n.startswith("glass"):
                m=s.material; b=_bsdf(m)
                for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
                b.inputs['Base Color'].default_value=(1,1,1,1); b.inputs['Roughness'].default_value=0.02
                b.inputs['Transmission Weight'].default_value=1.0; b.inputs['IOR'].default_value=1.45
                o.visible_shadow=False
        o.name=o.name.replace(".030","").replace(".017","")
    # 2) wall paint (the room box had no material): warm grey-mauve like the reference
    wall=bpy.data.materials.get("wall paint") or bpy.data.materials.new("wall paint"); wall.use_nodes=True
    b=_bsdf(wall); b.inputs['Base Color'].default_value=(0.26,0.225,0.225,1); b.inputs['Roughness'].default_value=0.85
    for o in sc.objects:
        if o.type=='MESH' and (not o.material_slots or all(s.material is None for s in o.material_slots)) and o.name.startswith("Cube"):
            o.data.materials.clear(); o.data.materials.append(wall)
    # 3) fabrics: plum velvet armchair, dark aubergine leather chair
    for name,rgb in {"armchair":(0.30,0.13,0.19),"chair leather":(0.30,0.18,0.20)}.items():
        m=bpy.data.materials.get(name)
        if m: _tint(m,rgb)
    m=bpy.data.materials.get("armchair")
    if m: _bsdf(m).inputs['Sheen Weight'].default_value=0.6
    # 4) clear the desk (user request): open book + black lantern
    for o in list(sc.objects):
        if o.name.split('.')[0] in DESK_REMOVE or o.name.startswith("Lamp_Lanterna"): bpy.data.objects.remove(o)
def daylight(strength_sky=6.0, sun=2.5, fill=260.0):
    """Soft overcast-ish daylight from the tall window, like the reference."""
    sc=bpy.context.scene
    sc.render.engine='CYCLES'; sc.view_settings.view_transform='AgX'; sc.view_settings.look='None'
    s=bpy.data.objects['Direct Sun']
    e,a=math.radians(38),math.radians(-15)
    d=Vector((-math.cos(e)*math.cos(a), -math.cos(e)*math.sin(a), -math.sin(e)))
    s.rotation_mode='QUATERNION'; s.rotation_quaternion=(-d).to_track_quat('Z','Y')
    s.data.energy=sun; s.data.color=(1.0,0.96,0.92); s.data.angle=math.radians(12)
    w=sc.world; w.use_nodes=True; nt=w.node_tree
    bg=next((n for n in nt.nodes if n.type=='BACKGROUND'),None) or nt.nodes.new('ShaderNodeBackground')
    out=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD'); nt.links.new(bg.outputs[0],out.inputs[0])
    bg.inputs[0].default_value=(0.80,0.86,0.95,1); bg.inputs[1].default_value=strength_sky
    for o in sc.objects:
        if o.type=='MESH' and ('glass' in o.name.lower() or any(s_.material and s_.material.name.startswith('glass') for s_ in o.material_slots)):
            o.visible_shadow=False
    ld=bpy.data.lights.get("WindowFill") or bpy.data.lights.new("WindowFill","AREA"); ld.shape='RECTANGLE'; ld.size=1.15; ld.size_y=2.0
    ld.energy=fill; ld.color=(0.93,0.96,1.0)
    lo=bpy.data.objects.get("WindowFill") or bpy.data.objects.new("WindowFill",ld)
    if lo.name not in sc.collection.objects: sc.collection.objects.link(lo)
    lo.location=(2.78,-0.53,1.75); lo.rotation_mode='QUATERNION'; lo.rotation_quaternion=Vector((1,0,0)).to_track_quat('Z','Y')
    sc.cycles.max_bounces=8; sc.cycles.diffuse_bounces=5; sc.cycles.glossy_bounces=3; sc.cycles.transmission_bounces=6


# ---------------------------------------------------------------- time-of-day presets
def _sun(elev, azim, energy, color, angle_deg):
    s=bpy.data.objects['Direct Sun']; e,a=math.radians(elev),math.radians(azim)
    d=Vector((-math.cos(e)*math.cos(a), -math.cos(e)*math.sin(a), -math.sin(e)))
    s.rotation_mode='QUATERNION'; s.rotation_quaternion=(-d).to_track_quat('Z','Y')
    s.data.energy=energy; s.data.color=color; s.data.angle=math.radians(angle_deg)
def _point(name, loc, watts, color, radius):
    sc=bpy.context.scene
    ld=bpy.data.lights.get(name) or bpy.data.lights.new(name,"POINT")
    ld.energy=watts; ld.color=color; ld.shadow_soft_size=radius
    o=bpy.data.objects.get(name) or bpy.data.objects.new(name,ld)
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    o.location=loc
def _glow(matname, color, strength):
    m=bpy.data.materials.get(matname)
    if not m: return
    b=_bsdf(m); b.inputs['Emission Color'].default_value=(*color,1); b.inputs['Emission Strength'].default_value=strength
def lamps(level):
    """Floor globe lamp + cabinet table lamp. level 0 = off, 1 = full night brightness."""
    warm=(1.0,0.70,0.42)
    _point("Lamp_Globe",(0.92,-2.20,1.30), 45*level, warm, 0.06)
    _point("Lamp_Cabinet",(2.03,-2.28,1.17), 22*level, warm, 0.02)
    _glow("transp plastic", warm, 4.0*level)     # globe shade glows
    _glow("glass", warm, 12.0*level)              # bulb
def lighting(preset):
    """'golden' | 'dusk' | 'midnight' (daylight() is the original soft-daylight look)."""
    sc=bpy.context.scene
    daylight()  # sets up world, fill light, glass shadows, bounces
    w=sc.world.node_tree; bg=next(n for n in w.nodes if n.type=='BACKGROUND')
    fill=bpy.data.lights["WindowFill"]
    if preset=='golden':
        _sun(30,-30, 30.0,(1.0,0.52,0.22),0.8)   # strong, warm, sharp streak across the rug
        bg.inputs[0].default_value=(1.0,0.60,0.36,1); bg.inputs[1].default_value=2.6
        fill.energy=90; fill.color=(1.0,0.72,0.50); lamps(0.0); sc.view_settings.exposure=0.15
    elif preset=='dusk':
        _sun(5,-28, 0.0,(1,1,1),1)
        bg.inputs[0].default_value=(0.22,0.34,0.75,1); bg.inputs[1].default_value=2.2
        fill.energy=110; fill.color=(0.55,0.68,1.0); lamps(0.55); sc.view_settings.exposure=0.6
    elif preset=='midnight':
        _sun(38,-15, 0.35,(0.62,0.74,1.0),0.6)        # moonlight
        bg.inputs[0].default_value=(0.03,0.05,0.12,1); bg.inputs[1].default_value=1.0
        fill.energy=14; fill.color=(0.55,0.65,1.0); lamps(1.0); sc.view_settings.exposure=0.9
    else:
        lamps(0.0)


# ---------------------------------------------------------------- what you see through the window
# Backgrounds are visible to CAMERA (and glossy) rays only, so the approved room lighting is unchanged.
_SKY_BY_PRESET={  # (sun elevation deg, azimuth deg, strength, tint, stars)
    'golden':(9,-30,0.9,(1.0,0.86,0.72),0.0),
    'dusk':(-4,-30,1.6,(0.62,0.74,1.0),0.0),
    'midnight':(-25,-30,1.0,(0.32,0.45,0.95),1.0),   # moonlit blue
    'day':(35,-30,0.6,(1,1,1),0.0),
}
def _sky_node(nt, elev, azim):
    sky=nt.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING','NISHITA','SINGLE_SCATTERING','HOSEK_WILKIE'):
        try: sky.sky_type=t; break
        except Exception: pass
    if hasattr(sky,'sun_elevation'):
        sky.sun_elevation=math.radians(elev); sky.sun_rotation=math.radians((azim+180)%360)
        if hasattr(sky,'sun_disc'): sky.sun_disc=elev>0
        if hasattr(sky,'altitude'): sky.altitude=12.0
    return sky
def window_view(kind, preset, tex_dir):
    """kind: 'none' | 'sky' | 'facade' | 'forest'"""
    if kind=='none': return
    sc=bpy.context.scene; w=sc.world; nt=w.node_tree
    out=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD')
    lit=out.inputs[0].links[0].from_socket                      # the approved lighting background
    elev,azim,strength,tint,stars=_SKY_BY_PRESET.get(preset,_SKY_BY_PRESET['day'])
    if kind in ('sky','facade'):
        src=_sky_node(nt,elev,azim).outputs[0]
        if stars>0:   # sparse stars at night
            nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=900
            ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0.78; ramp.color_ramp.elements[1].position=0.80
            nt.links.new(nz.outputs['Fac'],ramp.inputs[0])
            add=nt.nodes.new('ShaderNodeMix'); add.data_type='RGBA'; add.blend_type='ADD'; add.inputs[0].default_value=0.6
            nt.links.new(src,add.inputs[6]); nt.links.new(ramp.outputs[0],add.inputs[7]); src=add.outputs[2]
    else:  # forest HDRI from the zip
        env=nt.nodes.new('ShaderNodeTexEnvironment'); env.image=bpy.data.images.load(os.path.join(tex_dir,"river_walk_2_4k.hdr"),check_existing=True)
        mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2]=math.radians(200)
        nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],env.inputs[0])
        # grade the daytime photo to the time of day: less colour + darker as night falls
        hs=nt.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value={'golden':1.0,'dusk':0.40,'midnight':0.12,'day':1.0}.get(preset,1.0)
        hs.inputs['Value'].default_value={'golden':1.0,'dusk':0.85,'midnight':0.75,'day':1.0}.get(preset,1.0)
        nt.links.new(env.outputs[0],hs.inputs['Color']); src=hs.outputs[0]
        strength={'golden':0.55,'dusk':0.13,'midnight':0.06,'day':1.0}.get(preset,1.0)
    mul=nt.nodes.new('ShaderNodeMix'); mul.data_type='RGBA'; mul.blend_type='MULTIPLY'; mul.inputs[0].default_value=1
    nt.links.new(src,mul.inputs[6]); mul.inputs[7].default_value=(*tint,1)
    bgv=nt.nodes.new('ShaderNodeBackground'); bgv.inputs[1].default_value=strength; nt.links.new(mul.outputs[2],bgv.inputs[0])
    lp=nt.nodes.new('ShaderNodeLightPath'); mx=nt.nodes.new('ShaderNodeMixShader')
    camlike=nt.nodes.new('ShaderNodeMath'); camlike.operation='MAXIMUM'
    nt.links.new(lp.outputs['Is Camera Ray'],camlike.inputs[0]); nt.links.new(lp.outputs['Is Glossy Ray'],camlike.inputs[1])
    nt.links.new(camlike.outputs[0],mx.inputs[0]); nt.links.new(lit,mx.inputs[1]); nt.links.new(bgv.outputs[0],mx.inputs[2])
    nt.links.new(mx.outputs[0],out.inputs[0])
    if kind=='facade':
        img=bpy.data.images.load(os.path.join(tex_dir,"facade_windows_balcony_121429_3415x3415.jpg"),check_existing=True)
        bpy.ops.mesh.primitive_plane_add(size=1); f=bpy.context.active_object; f.name="StreetFacade"
        f.scale=(13,13,1); f.rotation_euler=(math.radians(90),0,math.radians(-90)); f.location=(10.5,-0.6,3.2)
        m=bpy.data.materials.new("facade"); m.use_nodes=True; b=_bsdf(m)
        t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=img; m.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
        b.inputs['Roughness'].default_value=0.9; f.data.materials.append(m)
        # seen through the window, but it must not shade the room's approved light
        f.visible_shadow=False; f.visible_diffuse=False; f.visible_volume_scatter=False; f.visible_transmission=True
        if preset=='midnight':   # a few warm lit windows across the street
            b.inputs['Emission Color'].default_value=(1.0,0.62,0.30,1); b.inputs['Emission Strength'].default_value=0.0
