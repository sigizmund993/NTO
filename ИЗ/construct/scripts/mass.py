import sys, json; sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import model, FreeCAD as App
def COM(s):
    sl=s.Solids; v=sum(x.Volume for x in sl)
    return App.Vector(*[sum(x.Volume*x.CenterOfMass[i] for x in sl)/v for i in range(3)])
parts=model.build(xf=model.XF_MAX)
rows=[]
for k,s in parts:
    s=model.to_rov(s); inf=model.PARTS_INFO[k]
    V=s.Volume*1e-9; m= model.MOTOR_MASS if inf[4] is None else V*inf[4]
    c=COM(s)
    rows.append(dict(key=k,name=inf[2],V=V,m=m,c=(c.x,c.y,c.z)))
for n,s,k in model.fasteners():
    s=model.to_rov(s); V=s.Volume*1e-9; c=COM(s)
    rows.append(dict(key=k,name=n,V=V,m=V*model.FASTENER_DENS,c=(c.x,c.y,c.z)))
M=sum(r['m'] for r in rows); Vt=sum(r['V'] for r in rows)
cg=[sum(r['m']*r['c'][i] for r in rows)/M for i in range(3)]
cb=[sum(r['V']*r['c'][i] for r in rows)/Vt for i in range(3)]
for r in rows[:18]: print(f"{r['name']:28s} m={r['m']*1000:7.2f} g  V={r['V']*1e6:7.2f} cm3  c=({r['c'][0]:.1f},{r['c'][1]:.1f},{r['c'][2]:.1f})")
mf=sum(r['m'] for r in rows[18:]); vf=sum(r['V'] for r in rows[18:])
print(f"fasteners m={mf*1000:.2f} g V={vf*1e6:.2f} cm3")
print(f"TOTAL m={M*1000:.1f} g V={Vt*1e6:.1f} cm3 CG={[round(x,1) for x in cg]} CB={[round(x,1) for x in cb]}")
g=9.81; W=M*g-1000*Vt*g
print(f"Fт={M*g:.3f} N Fa={1000*Vt*g:.3f} N  W_wet={W:.3f} N")
json.dump(dict(rows=rows,M=M,V=Vt,cg=cg,cb=cb),open('/home/semen_baki/NTO/ИЗ/construct/scripts/mass.json','w'),ensure_ascii=False,indent=1)
