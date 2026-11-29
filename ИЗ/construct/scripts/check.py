import sys, importlib, time
sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import model; importlib.reload(model)
import FreeCAD as App, Part

t=time.time()
parts=model.build(xf=XF)
for k,s in parts:
    bb=s.BoundBox
    print(f"{k:10s} valid={s.isValid()} solids={len(s.Solids)} V={s.Volume:9.1f} bb=({bb.XMin:.1f},{bb.YMin:.1f},{bb.ZMin:.1f})..({bb.XMax:.1f},{bb.YMax:.1f},{bb.ZMax:.1f})")
F=model.fasteners()
allp=parts+[(f[2]+str(i),f[1]) for i,f in enumerate(F)]
print("build time",time.time()-t)
bad=0
for i in range(len(allp)):
    for j in range(i+1,len(allp)):
        a,b=allp[i][1],allp[j][1]
        if not a.BoundBox.intersect(b.BoundBox): continue
        try: v=a.common(b).Volume
        except Exception as e: v=-1
        if abs(v)>0.01: print("INTERSECT",allp[i][0],allp[j][0],round(v,3)); bad+=1
print("interferences:",bad)
c=Part.makeCompound([s for _,s in allp]); bb=c.BoundBox
print("overall",bb.XLength,bb.YLength,bb.ZLength)
