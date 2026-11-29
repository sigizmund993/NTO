import FreeCAD as App, Part, Import
doc=App.newDocument(); Import.insert("/home/semen_baki/NTO/ИЗ/construct/input/Коннектор.STEP", doc.Name)
s=[o for o in doc.Objects if o.TypeId=='Part::Feature'][0].Shape
seen=set()
for f in s.Faces:
    su=f.Surface; bb=f.BoundBox
    if isinstance(su,Part.Cylinder):
        k=("cyl",round(su.Radius,2),tuple(round(x,2) for x in su.Axis),round(bb.ZMin,1),round(bb.ZMax,1),round(bb.YMin,1),round(bb.YMax,1))
    elif isinstance(su,Part.Plane):
        k=("pln",tuple(round(x,2) for x in su.Axis), round(bb.ZMin,1),round(bb.ZMax,1),round(bb.YMin,1),round(bb.YMax,1), round(bb.XMin,1),round(bb.XMax,1))
    else:
        k=(type(su).__name__, round(bb.ZMin,1),round(bb.ZMax,1),round(bb.YMin,1),round(bb.YMax,1))
    if k not in seen: seen.add(k); print(k)
print("vol",s.Volume)
