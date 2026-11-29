import sys
sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import model, render
SP="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/"
parts=model.build(xf=XF)
F=model.fasteners()
sc=render.Scene(1280,720)
for k,s in parts: sc.add(k, render.shape_to_polydata(s), model.COL.get(k,(0.7,0.7,0.7)))
for i,(n,s,k) in enumerate(F): sc.add(k+str(i), render.shape_to_polydata(s), (0.3,0.3,0.32))
sc.camera((180,90,260),(0,-20,0)); sc.save(SP+"pv_iso.png")
sc.camera((260,-60,-200),(0,-20,0)); sc.save(SP+"pv_back.png")
sc.camera((0,-30,300),(0,-30,0),view_angle=40); sc.save(SP+"pv_front.png")
