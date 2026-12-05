import bpy, sys, os, json, time, math
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix, restore
import numpy as np
a=sys.argv[sys.argv.index("--")+1:]
TEX, MAPJSON, OUTDIR = a[0], a[1], a[2]
NGROUPS=int(a[3]) if len(a)>3 else 3; RES=int(a[4]) if len(a)>4 else 2048; SAMPLES=int(a[5]) if len(a)>5 else 256
os.makedirs(OUTDIR, exist_ok=True)
t0=time.time()
def log(*x): print("BAKE",round(time.time()-t0),*x, flush=True)
sc=bpy.context.scene
matfix.fix(TEX, MAPJSON)
restore.restore(TEX, os.path.join(TEX,'Wood_Interior.FBX')); L.enable_gpu(); restore.daylight(6,5,220)
# --- clean: drop non-rendered meshes & empties
for o in list(sc.objects):
    if o.type=='MESH' and (o.hide_render or len(o.data.polygons)==0): bpy.data.objects.remove(o)
    elif o.type=='EMPTY': bpy.data.objects.remove(o)
meshes=[o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)>0]
for o in sc.objects: o.hide_set(False); o.select_set(False)
def is_glass(o): return 'glass' in o.name.lower() or any(s.material and s.material.name in ('glass',) for s in o.material_slots)
# --- single-user data, apply scale, decimate heavy meshes
before=sum(len(o.data.polygons) for o in meshes)
for o in meshes:
    if o.data.users>1: o.data=o.data.copy()
with bpy.context.temp_override(selected_editable_objects=meshes, selected_objects=meshes, active_object=meshes[0], object=meshes[0]):
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
for o in meshes:
    f=len(o.data.polygons)
    if f>4000:
        tgt=min(25000, 3000+0.2*(f-3000))
        m=o.modifiers.new("dec","DECIMATE"); m.ratio=tgt/f
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_apply(modifier=m.name)
after=sum(len(o.data.polygons) for o in meshes)
log("faces",before,"->",after)
# --- consistent normals within each connected piece, and tag every face with its piece id
import bmesh
_next_comp=0
for o in meshes:
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # consistent winding inside each connected piece
    lay=bm.faces.layers.int.get("comp") or bm.faces.layers.int.new("comp")
    seen=set()
    for f in bm.faces:
        if f.index in seen: continue
        stack=[f]; seen.add(f.index)
        while stack:
            g=stack.pop(); g[lay]=_next_comp
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        _next_comp+=1
    bm.to_mesh(o.data); bm.free()
log("pieces",_next_comp)
# --- groups balanced by surface area (glass excluded)
def area(o):
    mw=o.matrix_world; return sum(p.area for p in o.data.polygons)  # scale applied, rotation irrelevant
cands=[o for o in meshes if not is_glass(o)]
glass=[o for o in meshes if is_glass(o)]
groups=[[] for _ in range(NGROUPS)]; tot=[0.0]*NGROUPS
for o in sorted(cands,key=area,reverse=True):
    i=tot.index(min(tot)); groups[i].append(o); tot[i]+=area(o)
log("group areas",[round(t,1) for t in tot],[len(g) for g in groups])
# normalise UVs: keep only the render UV set, named "UVMap", so join can't mix channels
for o in cands:
    me=o.data
    if not me.uv_layers: me.uv_layers.new(name="UVMap")
    keep=next((l for l in me.uv_layers if l.active_render), me.uv_layers[0])
    for l in [l for l in me.uv_layers if l.name!=keep.name]: me.uv_layers.remove(l)
    me.uv_layers[0].name="UVMap"
for gi,g in enumerate(groups):
    bpy.ops.object.select_all(action='DESELECT')
    for o in g: o.select_set(True)
    bpy.context.view_layer.objects.active=g[0]
    bpy.ops.object.join()
    j=bpy.context.view_layer.objects.active; j.name=f"LM_{gi}"; j.data.name=f"LM_{gi}"
    groups[gi]=[j]
log("joined")
# --- lightmap UVs (second UV layer "LM") generated with xatlas (handles thin slivers, packs tightly)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"pylib"))
import xatlas
for gi,g in enumerate(groups):
    o=g[0]; me=o.data
    # triangulate so every loop maps 1:1 to an xatlas index
    m=o.modifiers.new("tri","TRIANGULATE")
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier=m.name)
    if not me.uv_layers: me.uv_layers.new(name="UVMap")
    lm=me.uv_layers.get("LM") or me.uv_layers.new(name="LM")
    me.uv_layers[0].active_render=True
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
    lv=np.empty(len(me.loops),np.int32); me.loops.foreach_get("vertex_index",lv)
    atlas=xatlas.Atlas(); atlas.add_mesh(co, lv.reshape(-1,3).astype(np.uint32))
    copt=xatlas.ChartOptions(); copt.max_iterations=1
    popt=xatlas.PackOptions(); popt.resolution=RES; popt.padding=4; popt.bilinear=True; popt.rotate_charts=True
    atlas.generate(copt, popt)
    vmap, idx, uvs = atlas.get_mesh(0)
    lm.data.foreach_set("uv", uvs[idx.reshape(-1)].astype(np.float32).ravel())
    log("xatlas group",gi,"tris",len(lv)//3,"charts",atlas.chart_count,"atlases",atlas.atlas_count,"util",atlas.utilization)
# --- per-group material copies with active bake target
import facelum
sc.render.bake.margin=8; sc.render.bake.margin_type='EXTEND'
orig_slots={}
images=[]
for gi,g in enumerate(groups):
    img=bpy.data.images.new(f"LM_{gi}",RES,RES,float_buffer=True,alpha=False); images.append(img)
    cache={}
    for o in g:
        orig_slots[o.name]=[s.material for s in o.material_slots]
        if not o.material_slots: o.data.materials.append(bpy.data.materials.new("lm_default"))
        for s in o.material_slots:
            m=s.material
            if m is None: m=s.material=bpy.data.materials.new("lm_default")
            if m.name not in cache:
                c=m.copy()
                n=c.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; n.name="LM_TARGET"
                c.node_tree.nodes.active=n; cache[m.name]=c
            s.material=cache[m.name]
def bake_all(res, samples, tag):
    sc.cycles.samples=samples; sc.cycles.use_denoising=False
    paths=[]
    for gi,g in enumerate(groups):
        img=images[gi]
        if tuple(img.size)!=(res,res): img.scale(res,res)
        bpy.ops.object.select_all(action='DESELECT')
        for o in g: o.select_set(True)
        bpy.context.view_layer.objects.active=g[0]
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT','INDIRECT'}, uv_layer="LM", margin=8, use_clear=True)
        p=os.path.join(OUTDIR,f"{tag}_LM_{gi}.exr" if tag else f"LM_{gi}.exr")
        img.filepath_raw=p; img.file_format='OPEN_EXR'; img.save(); paths.append(p)
        log("baked",tag or "final","group",gi)
    return paths
def flip(o, mask):
    me=o.data
    me.polygons.foreach_set("select", mask.tolist())
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.mesh.flip_normals(only_clnors=False)
    bpy.ops.object.mode_set(mode='OBJECT')
# pass A (as modelled) and pass B (all flipped), cheap: decide each face's facing from real light
DRES,DSAMP=512,24
pa=bake_all(DRES,DSAMP,"A")
LA=[facelum.face_lum(g[0],p) for g,p in zip(groups,pa)]
for g in groups:
    bpy.ops.object.select_all(action='DESELECT')
    flip(g[0], np.ones(len(g[0].data.polygons),bool))
pb=bake_all(DRES,DSAMP,"B")
LB=[facelum.face_lum(g[0],p) for g,p in zip(groups,pb)]
for gi,g in enumerate(groups):
    me=g[0].data; n=len(me.polygons)
    ar=np.empty(n,np.float32); me.polygons.foreach_get("area",ar)
    comp=np.empty(n,np.int32); me.attributes["comp"].data.foreach_get("value",comp)
    k=comp.max()+1
    wa=np.bincount(comp,weights=ar*LA[gi],minlength=k); wb=np.bincount(comp,weights=ar*LB[gi],minlength=k)
    flip_piece=(wb>wa*1.5)&(wb>0)                 # the other side of this piece is clearly the lit one
    keepA=~flip_piece[comp]
    log("group",gi,"pieces flipped",int(flip_piece[np.unique(comp)].sum()),"of",len(np.unique(comp)),"area %.1f m2"%ar[~keepA].sum())
    flip(g[0], keepA)   # currently all flipped: flip back the ones that keep the original side
images_final=bake_all(RES,SAMPLES,"")
# --- restore materials, join per group, tag
for gi,g in enumerate(groups):
    for o in g:
        for s,m in zip(o.material_slots,orig_slots[o.name]): s.material=m
    g[0].data.uv_layers.active=g[0].data.uv_layers[0]
for o in glass: o.name="GLASS_"+o.name
# force the exporter to keep the "LM" UV set: tiny dummy occlusion texture read through it
ng=bpy.data.node_groups.get("glTF Material Output")
if ng is None:
    ng=bpy.data.node_groups.new("glTF Material Output","ShaderNodeTree")
    ng.interface.new_socket("Occlusion",in_out='INPUT',socket_type='NodeSocketFloat')
dummy=bpy.data.images.new("lm_uv_keeper",4,4); dummy.pixels.foreach_set([1.0]*64)
dummy.filepath_raw=os.path.join(OUTDIR,"lm_uv_keeper.png"); dummy.file_format='PNG'; dummy.save()
lm_mats=set()
for o in sc.objects:
    if o.name.startswith("LM_"):
        for s_ in o.material_slots:
            if s_.material: lm_mats.add(s_.material)
for m in lm_mats:
    nt=m.node_tree
    uv=nt.nodes.new('ShaderNodeUVMap'); uv.uv_map="LM"
    tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=dummy
    sp=nt.nodes.new('ShaderNodeSeparateColor')
    gn=nt.nodes.new('ShaderNodeGroup'); gn.node_tree=ng
    nt.links.new(uv.outputs[0],tx.inputs[0]); nt.links.new(tx.outputs[0],sp.inputs[0]); nt.links.new(sp.outputs[0],gn.inputs[0])
log("uv keeper on",len(lm_mats),"materials")
for o in [x for x in sc.objects if x.type=='LIGHT']: bpy.data.objects.remove(o)
for m in [m for m in bpy.data.materials if m.users==0]: bpy.data.materials.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTDIR,"Beinspiration_baked.blend"), compress=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUTDIR,"room.glb"), export_format='GLB', export_cameras=True,
    export_lights=False, export_apply=True, export_yup=True, export_texcoords=True, export_extras=True,
    export_image_format='AUTO', export_materials='EXPORT', use_selection=False)
log("exported")
