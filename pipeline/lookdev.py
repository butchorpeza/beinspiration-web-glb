import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import light_setup as L, matfix, restore
a=sys.argv[sys.argv.index("--")+1:]; OUT,TEX,MAPJSON,FBX=a[:4]; sky,sun,fill,exp=map(float,a[4:8])
matfix.fix(TEX,MAPJSON); restore.restore(TEX,FBX); L.enable_gpu(); restore.daylight(sky,sun,fill)
sc=bpy.context.scene; sc.camera=bpy.data.objects['Camera']
sc.render.resolution_x=1200; sc.render.resolution_y=900; sc.render.resolution_percentage=100
sc.cycles.samples=96; sc.cycles.use_denoising=True; sc.view_settings.exposure=exp
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print("DONE")
