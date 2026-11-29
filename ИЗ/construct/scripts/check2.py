import sys, importlib
sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import model; importlib.reload(model)
import FreeCAD as App, Part
conn=model.place_connector(model.connector())
states=[("min",model.XF_MIN,0,None),("plug",model.XF_PLUG,3.0,conn),("plate",model.XF_PLATE,3.0,model.plate_obj()),
        ("cyl50",model.xf_for_cyl(50),3.1,model.cyl_obj(50)),("cyl40",model.xf_for_cyl(40),3.1,model.cyl_obj(40)),
        ("port",model.XF_PLUG,3.0,model.port_station())]
for name,xf,comp,obj in states:
    parts=model.build(xf=xf,comp=comp)
    if name=="port": parts.append(("conn",conn))
    if obj is not None: parts.append(("OBJ",obj))
    bad=[]
    for i in range(len(parts)):
        for j in range(i+1,len(parts)):
            a,b=parts[i][1],parts[j][1]
            if not a.BoundBox.intersect(b.BoundBox): continue
            v=a.common(b).Volume
            if abs(v)>0.01: bad.append((parts[i][0],parts[j][0],round(v,3)))
    # minimal distance object<->jaw
    extra=""
    if obj is not None:
        dj=min(obj.distToShape(s)[0] for k,s in parts if k.startswith('jaw'))
        extra=f" dist(obj,jaw)={dj:.3f}"
    print(name, "xf=%.2f"%xf, "interf:",bad, extra)
