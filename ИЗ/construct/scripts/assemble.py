# -*- coding: utf-8 -*-
# Запуск: QT_QPA_PLATFORM=offscreen freecadcmd -c "exec(open(.../assemble.py).read())"
import sys, os
sys.path.insert(0,'/home/semen_baki/NTO/ИЗ/construct/scripts')
import FreeCAD as App, FreeCADGui as Gui
Gui.showMainWindow()
import Part, model, frame, balance, ImportGui
OUT="/home/semen_baki/NTO/ИЗ/construct/out"; os.makedirs(OUT,exist_ok=True)
import config
XF=globals().get('XF', model.XF_MAX); NAME=f"final/Модель_{config.PID}_"
os.makedirs(OUT+"/final", exist_ok=True)
bal=balance.compute()
H1=round(bal['H1']); H2=round(bal['H2'])
doc=App.newDocument("Zahvat")
def col(o,c):
    m=App.Material(); m.DiffuseColor=tuple(c[:3]); o.ViewObject.ShapeAppearance=(m,)
def add(label, shape, c, grp):
    o=doc.addObject("Part::Feature","P%03d"%len(doc.Objects)); o.Shape=shape; o.Label=label; col(o,c); grp.addObject(o); return o
g_grip=doc.addObject("App::Part","Zahvat"); g_grip.Label="Захват адаптивный АЗ.01.00.000"
g_frame=doc.addObject("App::Part","Rama"); g_frame.Label="Рама ТНПА (ответная часть)"
FCOL={"Винт ISO 10642 M3x10":(0.30,0.30,0.35),"Винт ISO 10642 M3x8":(0.45,0.25,0.55),"Винт ISO 10642 M3x12":(0.20,0.45,0.45),
      "Винт ISO 7046 M2x10":(0.55,0.35,0.20),"Винт ISO 4026 M3x10":(0.10,0.10,0.45),"Винт ISO 4026 M3x4":(0.40,0.10,0.10),
      "Шайба DIN 6799-4":(0.90,0.20,0.60),"Шайба ISO 7089 5":(0.60,0.60,0.20),"Винт ISO 4762 M5x16":(0.15,0.15,0.15)}
cnt={}
for k,s in model.build(xf=XF):
    inf=model.PARTS_INFO[k]; cnt[inf[2]]=cnt.get(inf[2],0)+1
    lab=(f"{inf[1]} {inf[2]}" if inf[1] else inf[2])+(f" ({cnt[inf[2]]})" if k in('jaw_r','jaw_l','rod_u','rod_d','bush_r','bush_l','spring_r','spring_l') else "")
    add(lab, model.to_rov(s), model.COL[k], g_grip)
for n,s,k in model.fasteners():
    cnt[n]=cnt.get(n,0)+1
    add(f"{n} ({cnt[n]})", model.to_rov(s), FCOL[n], g_grip)
fr=frame.load_frame()
for fk,(kind,name,s) in fr.items():
    c={"sheet":(0.55,0.75,0.95),"foam":(0.95,0.92,0.45),"zone":(0.85,0.15,0.15)}[kind]
    add(name, s, c, g_frame)
# блоки плавучести компенсационные
for i,(sx,H) in enumerate(((1,H1),(-1,H2))):
    x0=sx*balance.FOAM_X-balance.FOAM_W/2
    b=Part.makeBox(balance.FOAM_W,H,balance.FOAM_L,App.Vector(x0,balance.FOAM_Y0,bal['Zf']-balance.FOAM_L/2))
    b=b.makeFillet(3.0,[e for e in b.Edges if abs(abs(e.tangentAt(e.FirstParameter).y)-1)<1e-6])
    add(f"АЗ.02.00.00{i+1} Блок плавучести компенсационный {i+1}", b, (0.45,0.85,0.45), g_frame)
doc.recompute()
doc.saveAs(OUT+"/zahvat.FCStd")
App.ParamGet("User parameter:BaseApp/Preferences/Mod/Import").SetInt("ImportMode",0)
App.ParamGet("User parameter:BaseApp/Preferences/Mod/Part/STEP").SetString("Scheme","AP214IS")
App.ParamGet("User parameter:BaseApp/Preferences/Mod/Part/STEP").SetString("Product","Захват адаптивный ТНПА")
ImportGui.export([g_grip,g_frame], OUT+f"/{NAME}.step")
print("H1,H2",H1,H2,"objects",len(doc.Objects))
os._exit(0)
