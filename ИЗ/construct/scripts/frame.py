# -*- coding: utf-8 -*-
import FreeCAD as App, Part, Import
ROOT="/home/semen_baki/NTO/ИЗ/construct"
FRAME_SHEETS={"Part__Feature050":"Пластина горизонтальная верхняя","Part__Feature052":"Пластина горизонтальная нижняя",
              "Part__Feature051":"Боковина правая","Part__Feature055":"Боковина левая"}
FOAM={"Part__Feature053":"Блок плавучести штатный 1","Part__Feature054":"Блок плавучести штатный 2"}
ZONES={"Part__Feature097":"Зона ограничения - движитель 1","Part__Feature098":"Зона ограничения - движитель 2",
       "Part__Feature099":"Зона ограничения - вертикальный движитель","Part__Feature100":"Зона ограничения - опора 1",
       "Part__Feature101":"Зона ограничения - опора 2","Part__Feature102":"Зона ограничения - опора 3",
       "Part__Feature103":"Зона ограничения - опора 4","Part__Feature104":"Зона ограничения - камера"}
_cache={}
def load_frame(all_objs=False):
    if 'doc' not in _cache:
        doc=App.newDocument("frame_src"); Import.insert(ROOT+"/input/261019 MROV.STEP", doc.Name); _cache['doc']=doc
    doc=_cache['doc']
    out={}
    for o in doc.Objects:
        if o.Name in FRAME_SHEETS: out[o.Name]=("sheet",FRAME_SHEETS[o.Name],o.Shape.copy())
        elif o.Name in FOAM: out[o.Name]=("foam",FOAM[o.Name],o.Shape.copy())
        elif o.Name in ZONES: out[o.Name]=("zone",ZONES[o.Name],o.Shape.copy())
    if all_objs:
        others=[o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature' and o.Name not in out and len(o.Shape.Solids)==1 and o.InList==[] ]
        return out, others
    return out
