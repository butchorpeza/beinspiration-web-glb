import bpy, numpy as np, os
from mathutils import Vector
def face_lum(o, img_path):
    im=bpy.data.images.load(img_path); w,h=im.size
    px=np.empty(w*h*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(h,w,4)
    lum=px[...,:3].mean(axis=2)
    me=o.data; uv=me.uv_layers["LM"].data
    uvs=np.empty(len(uv)*2,np.float32); uv.foreach_get("uv",uvs); uvs=uvs.reshape(-1,2)
    ls=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get("loop_start",ls)
    lt=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get("loop_total",lt)
    cen=np.add.reduceat(uvs,ls,axis=0)/lt[:,None]
    xi=np.clip((cen[:,0]*w).astype(int),0,w-1); yi=np.clip((cen[:,1]*h).astype(int),0,h-1)
    return lum[yi,xi]
if __name__=="__main__":
    d=os.environ["BAKEDIR"]
    for gi in range(3):
        o=bpy.data.objects[f"LM_{gi}"]; me=o.data
        L=face_lum(o, os.path.join(d,f"LM_{gi}.exr"))
        ar=np.empty(len(me.polygons),np.float32); me.polygons.foreach_get("area",ar)
        nr=np.empty(len(me.polygons)*3,np.float32); me.polygons.foreach_get("normal",nr); nr=nr.reshape(-1,3)
        ce=np.empty(len(me.polygons)*3,np.float32); me.polygons.foreach_get("center",ce); ce=ce.reshape(-1,3)
        room=np.array([0.0,0.0,1.4])
        toward=((room-ce)*nr).sum(1)>0
        dark=L<0.01
        print("FL",gi,"faces",len(L),"dark area %.1f of %.1f m2"%(ar[dark].sum(),ar.sum()),
              "| dark faces pointing toward room: %.1f m2, away: %.1f m2"%(ar[dark&toward].sum(),ar[dark&~toward].sum()),
              "| lit faces away: %.1f m2"%(ar[~dark&~toward].sum()))
