import FreeCAD as App, Part, Import, sys
for fn in ["/home/semen_baki/NTO/ИЗ/construct/input/Коннектор.STEP","/home/semen_baki/NTO/ИЗ/construct/input/261019 MROV.STEP"]:
    doc=App.newDocument()
    Import.insert(fn, doc.Name)
    print("=====",fn)
    for o in doc.Objects:
        if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Solids:
            bb=o.Shape.BoundBox
            col = getattr(o.ViewObject,'ShapeColor',None) if App.GuiUp else None
            print(f"{o.Name:20s} {o.Label[:40]:40s} sol={len(o.Shape.Solids)} V={o.Shape.Volume:10.0f} bb=({bb.XMin:.1f},{bb.YMin:.1f},{bb.ZMin:.1f})-({bb.XMax:.1f},{bb.YMax:.1f},{bb.ZMax:.1f})")
