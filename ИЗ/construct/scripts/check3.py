import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import model, frame, FreeCAD as App
fr=frame.load_frame()
parts=model.build(xf=model.XF_MAX)+[(f[2]+str(i),f[1]) for i,f in enumerate(model.fasteners())]
parts=[(k,model.to_rov(s)) for k,s in parts]
for fk,(kind,name,fs) in fr.items():
    dmin=1e9; hits=[]
    for k,s in parts:
        if s.BoundBox.intersect(fs.BoundBox):
            v=s.common(fs).Volume
            if v>0.01: hits.append((k,round(v,2)))
        d=s.distToShape(fs)[0]; dmin=min(dmin,d)
    print(kind, name, "min dist=%.2f"%dmin, "hits:",hits)
c=__import__('Part').makeCompound([s for _,s in parts]); print("gripper bbox in ROV:",c.BoundBox)
