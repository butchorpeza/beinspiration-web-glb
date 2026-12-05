# EXR lightmaps -> 8-bit sRGB PNGs with a per-map scale factor (written to JSON)
import bpy, sys, os, json, numpy as np
a=sys.argv[sys.argv.index("--")+1:]; src,dst=a[0],a[1]; os.makedirs(dst,exist_ok=True)
out=[]
for f in sorted(x for x in os.listdir(src) if x.startswith("LM_") and x.endswith(".exr")):
    im=bpy.data.images.load(os.path.join(src,f)); w,h=im.size
    px=np.empty(w*h*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(h,w,4)[...,:3]
    # fill unwritten texels (sub-pixel sliver triangles leave holes) from baked neighbours
    hole=px.sum(axis=2)<=0
    print("HOLES",f,"%.1f%%"%(100*hole.mean()))
    val=px.copy(); wt=(~hole).astype(np.float32)
    for _ in range(24):
        if not hole.any(): break
        acc=np.zeros_like(val); cnt=np.zeros(hole.shape,np.float32)
        for dy,dx in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
            acc+=np.roll(np.roll(val*wt[...,None],dy,0),dx,1); cnt+=np.roll(np.roll(wt,dy,0),dx,1)
        fill=hole&(cnt>0)
        val[fill]=acc[fill]/cnt[fill][:,None]; wt[fill]=1; hole=hole&~fill
    px=val
    mx=px.max(axis=2); K=float(np.percentile(mx[mx>0],99.8)) if (mx>0).any() else 1.0
    v=np.clip(px/K,0,1)
    s=np.where(v<=0.0031308, v*12.92, 1.055*np.power(v,1/2.4)-0.055)
    rgba=np.concatenate([s,np.ones((h,w,1),np.float32)],axis=2)
    o=bpy.data.images.new(f[:-4]+"_enc",w,h,alpha=False); o.colorspace_settings.name='Non-Color'
    o.pixels.foreach_set(rgba.ravel()); o.filepath_raw=os.path.join(dst,f[:-4]+".png"); o.file_format='PNG'; o.save()
    out.append({"name":f[:-4],"scale":round(K,5)}); print("ENC",f,K)
json.dump(out,open(os.path.join(dst,"scales.json"),"w"))
