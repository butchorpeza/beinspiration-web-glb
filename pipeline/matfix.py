import bpy, os, json
def fix(texdir, mapjson):
    avail={f.lower():os.path.join(texdir,f) for f in os.listdir(texdir)}
    fbxmap=json.load(open(mapjson))
    def find(fn): return avail.get(fn.lower()) if fn else None
    def nrm_for(fn):
        stem=os.path.splitext(fn)[0]
        for c in (stem+" nrm.jpg", stem+"_nrm.jpg", stem+"_normal.jpg"):
            if find(c): return find(c)
        if stem.lower().startswith("ave velvet"): return find("velvetqwe nrm.jpg")
        return None
    def exists(im): return im and im.source=='FILE' and os.path.exists(bpy.path.abspath(im.filepath))
    def load(path):
        im=bpy.data.images.load(path, check_existing=True); return im
    # 1) relink by basename
    for img in bpy.data.images:
        if img.source!='FILE': continue
        p=find(os.path.basename(img.filepath.replace('\\','/')))
        if p: img.filepath=p
    log=[]
    for m in bpy.data.materials:
        if not m.use_nodes or m.users==0: continue
        nt=m.node_tree
        bsdf=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not bsdf: continue
        # 2) drop reflection/gloss maps wired into Metallic
        for l in list(bsdf.inputs['Metallic'].links):
            nt.links.remove(l)
            if not any(k in m.name.lower() for k in ('chrome','lmet','metal')): bsdf.inputs['Metallic'].default_value=0.0
        if 'Specular IOR Level' in bsdf.inputs and not bsdf.inputs['Specular IOR Level'].is_linked: bsdf.inputs['Specular IOR Level'].default_value=0.5
        base_file=None
        texnodes=[n for n in nt.nodes if n.type=='TEX_IMAGE']
        # 3) base color
        for n in texnodes:
            if any(l.to_socket.name in('Base Color','A') for l in n.outputs[0].links):
                if not exists(n.image):
                    key=n.image.name.split('.')[0] if n.image else ''
                    cands=[f for f in fbxmap.get(key,[]) if find(f) and 'ref' not in f.lower() and 'dirt' not in f.lower()]
                    if m.name=='Wooden_Planks_ulyobjsn': cands=['F1plank001.jpg']
                    if cands:
                        n.image=load(find(cands[0])); log.append((m.name,'base',cands[0]))
                if exists(n.image): base_file=os.path.basename(n.image.filepath)
        # 4) normal map
        for n in texnodes:
            if any(l.to_node.type=='NORMAL_MAP' for l in n.outputs[0].links) and not exists(n.image) and base_file:
                p=nrm_for(base_file)
                if p:
                    n.image=load(p); n.image.colorspace_settings.name='Non-Color'; log.append((m.name,'normal',os.path.basename(p)))
        # 5) remove anything still broken
        for n in list(nt.nodes):
            if n.type=='TEX_IMAGE' and not exists(n.image): nt.nodes.remove(n)
        # AO mix on floor: if mix lost an input, wire albedo straight in
        for n in list(nt.nodes):
            if n.type=='MIX':
                src=[l.from_socket for s in n.inputs for l in s.links if l.from_node.type=='TEX_IMAGE']
                if src and not bsdf.inputs['Base Color'].is_linked or (src and len(src)==1):
                    nt.links.new(src[0], bsdf.inputs['Base Color']); nt.nodes.remove(n)
    for r in log: print("PATCH",r)
    # unhide render-enabled objects the author hid in the viewport (wall panel frames)
    for o in bpy.context.scene.objects:
        if not o.hide_render and o.hide_get(): o.hide_set(False); print("UNHID",o.name)
    # placeholder viewport colours left by the Max converter on materials whose maps are gone
    for name,col in {'black paint':(0.02,0.02,0.02),'blakc plastic':(0.02,0.02,0.02),'glossyblack hands':(0.015,0.015,0.015)}.items():
        m=bpy.data.materials.get(name)
        if m:
            b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            if not b.inputs['Base Color'].is_linked: b.inputs['Base Color'].default_value=(*col,1); print("COLOR",name)
    # floor: tile the single-plank texture at real plank size
    fl=bpy.data.objects['Plane']; me=fl.data; uv=me.uv_layers.active.data
    us=[d.uv[0] for d in uv]; vs=[d.uv[1] for d in uv]
    ur=max(us)-min(us); vr=max(vs)-min(vs); dx,dy=fl.dimensions.x,fl.dimensions.y
    mp=next(n for n in bpy.data.materials['Wooden_Planks_ulyobjsn'].node_tree.nodes if n.type=='MAPPING')
    mp.inputs['Scale'].default_value=((dx/0.15)/ur,(dy/0.9)/vr,1)
    print("FLOOR uv",ur,vr,"scale",tuple(mp.inputs['Scale'].default_value))
    
