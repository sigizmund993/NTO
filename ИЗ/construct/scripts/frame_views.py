import FreeCAD as App, Part, Import
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
doc=App.newDocument(); Import.insert("/home/semen_baki/NTO/ИЗ/construct/input/261019 MROV.STEP", doc.Name)
objs={o.Name:o for o in doc.Objects}
def edges_xy(shape, proj):
    segs=[]
    for e in shape.Edges:
        pts=e.discretize(Deflection=0.3)
        segs.append([proj(p) for p in pts])
    return segs
out="/tmp/claude-1005/-home-semen-baki--claude-spares-spare-2wr1s7/0abca52d-d765-47b1-a39e-0f830dac5262/scratchpad/"
# top view (X,Z) of lower plate + red zones silhouettes at bottom
fig,ax=plt.subplots(figsize=(12,12))
for name,c in [("Part__Feature052",'b'),("Part__Feature050",'c'),("Part__Feature051",'k'),("Part__Feature055",'k')]:
    s=objs[name].Shape
    for seg in edges_xy(s, lambda p:(p.x,p.z)): ax.plot(*zip(*seg),c,lw=0.6)
for name in ["Part__Feature097","Part__Feature098","Part__Feature099","Part__Feature100","Part__Feature101","Part__Feature102","Part__Feature103","Part__Feature104"]:
    bb=objs[name].Shape.BoundBox
    ax.add_patch(plt.Rectangle((bb.XMin,bb.ZMin),bb.XLength,bb.ZLength,fill=False,ec='r',lw=1.2))
ax.set_aspect('equal'); ax.grid(True,lw=0.3); ax.set_xticks(range(-120,121,10)); ax.set_yticks(range(-130,181,10)); ax.tick_params(labelsize=6)
ax.set_title("top view X-Z: lower plate blue, upper cyan, red zones bbox"); fig.savefig(out+"top.png",dpi=110)
# side view (Z,Y) everything
fig,ax=plt.subplots(figsize=(13,12))
for o in doc.Objects:
    if o.TypeId!='Part::Feature' or not o.Shape.Solids or len(o.Shape.Solids)>1: continue
    if o.Shape.BoundBox.XMin>0: continue
    c='r' if 'Деталь11' in o.Label else ('b' if ('Пластина' in o.Label or 'Боковина' in o.Label) else '0.6')
    for seg in edges_xy(o.Shape, lambda p:(p.z,p.y)): ax.plot(*zip(*seg),c=c,lw=0.4)
ax.plot([0],[40],'yo',ms=12)
ax.set_aspect('equal'); ax.grid(True,lw=0.3); ax.set_xticks(range(-130,181,10)); ax.set_yticks(range(-120,141,10)); ax.tick_params(labelsize=6)
fig.savefig(out+"side.png",dpi=110)
s=objs["Part__Feature052"].Shape
print("lower plate faces", len(s.Faces))
# list circular holes in lower plate
import math
for e in s.Edges:
    if isinstance(e.Curve,Part.Circle) and abs(e.Curve.Center.y+62)<0.01 and e.Curve.Radius<6:
        c=e.Curve.Center; print("hole r=%.2f at x=%.1f z=%.1f"%(e.Curve.Radius,c.x,c.z))
