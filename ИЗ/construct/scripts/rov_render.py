import sys; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import FreeCAD as App, Import, render
SP="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/"
doc=App.newDocument("r"); Import.insert("/home/semen_baki/NTO/ИЗ/construct/out/Модель_ID_.step",doc.Name)
objs=[o for o in doc.Objects if o.TypeId=='Part::Feature' and o.Shape.Solids]
print("solids",len(objs)); print([o.Label for o in objs][:8])
import frame
fr,others=frame.load_frame(all_objs=True)
sc=render.Scene(1280,720)
import random
for i,o in enumerate(objs):
    l=o.Label; c=(0.7,0.7,0.7)
    if 'Зона' in l: c=(0.85,0.2,0.2)
    elif 'Пластина горизонт' in l or 'Боковина' in l: c=(0.6,0.78,0.95)
    elif 'штатный' in l: c=(0.95,0.92,0.45)
    elif 'компенсац' in l: c=(0.45,0.85,0.45)
    elif 'Губка' in l: c=(0.95,0.55,0.1)
    elif 'Кронштейн' in l: c=(0.35,0.45,0.8)
    elif 'MUR' in l: c=(0.12,0.12,0.12)
    sc.add("o%d"%i, render.shape_to_polydata(o.Shape,0.3), c, opacity=0.35 if 'Зона' in l else 1.0)
for i,s in enumerate(others): sc.add("x%d"%i, render.shape_to_polydata(s,0.5),(0.55,0.55,0.58))
sc.camera((420,180,520),(0,-30,20)); sc.save(SP+"rov_iso.png")
sc.camera((600,-20,0),(0,-30,0)); sc.save(SP+"rov_side.png")
