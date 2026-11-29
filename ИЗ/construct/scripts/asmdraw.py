# -*- coding: utf-8 -*-
"""Сборочный и монтажный чертежи, спецификация."""
import sys, math
sys.path.insert(0, '/home/semen_baki/NTO/ИЗ/construct/scripts')
import numpy as np
import FreeCAD as App
import Part, TechDraw
import model, gost, balance
from gost import Sheet, VIEWS, fmtnum as F, rotmat, edge_pts

V = App.Vector
DES = model.DES

# позиции спецификации
POS = {'base': 1, 'plate_r': 2, 'plate_l': 3, 'jaw_r': 4, 'jaw_l': 4, 'screw': 5, 'nut_r': 6, 'nut_l': 7,
       'rod_u': 8, 'rod_d': 8, 'bush_r': 9, 'bush_l': 9, 'gear2': 10, 'gear1': 11, 'spring_r': 12, 'spring_l': 12,
       'adapter': 13}
STD = [  # поз., наименование, кол., ключ крепежа
    (14, "Винт ISO 4026 M3x4", 1, "set_z1"),
    (15, "Винт ISO 4026 M3x10", 1, "set_z2"),
    (16, "Винт ISO 7046 M2x10", 4, "scr_motor"),
    (17, "Винт ISO 10642 M3x8", 4, "scr_adapt"),
    (18, "Винт ISO 10642 M3x10", 4, "scr_base"),
    (19, "Винт ISO 10642 M3x12", 4, "scr_rod"),
    (20, "Шайба DIN 6799-4", 1, "eclip"),
]
MOTOR_POS = 21
HATCH = {'base': (45, 2.0), 'adapter': (135, 2.0), 'plate_r': (135, 2.5), 'plate_l': (135, 2.5), 'jaw_r': (45, 3.0),
         'jaw_l': (135, 3.0), 'nut_r': (135, 1.2), 'nut_l': (45, 1.2), 'bush_r': (45, 1.0), 'bush_l': (45, 1.0),
         'gear2': (45, 1.5), 'gear1': (45, 1.5)}
UNCUT = {'screw', 'rod_u', 'rod_d', 'motor'}


def faces_on_plane(shape, w0):
    polys = []
    for f in shape.Faces:
        if f.Surface.__class__.__name__ == "Plane" and abs(f.BoundBox.ZMin - w0) < 1e-4 and abs(f.BoundBox.ZMax - w0) < 1e-4:
            rings = []
            ow = f.OuterWire
            for wi in [ow] + [w for w in f.Wires if not w.isSame(ow)]:
                pts = []
                for ed in wi.OrderedEdges:
                    p = edge_pts(ed)
                    if len(pts) and np.linalg.norm(pts[-1][-1] - p[0]) > np.linalg.norm(pts[-1][-1] - p[-1]):
                        p = p[::-1]
                    pts.append(p)
                rings.append(np.vstack(pts))
            polys.append(rings)
    return polys


class AsmView:
    """Вид сборки с общим удалением невидимых линий; section=w0 - разрез (часть w<w0 остаётся)."""

    def __init__(self, sh, parts, R, k, center, pivot, section=None, thin=False, hidden=False, uncut=UNCUT, defl=0.03):
        self.s = sh; self.R = np.asarray(R, float); self.k = k; self.c = np.asarray(center, float)
        m = rotmat(R)
        pw = self.R @ np.asarray(pivot, float); self.pv = pw[:2]
        shapes = []
        self.cut = []
        big = 3000
        keep = Part.makeBox(2 * big, 2 * big, big, V(-big, -big, section - big)) if section is not None else None
        for key, sh3 in parts:
            c = sh3.copy(); c.transformShape(m, False, False)
            if section is not None and c.BoundBox.ZMin >= section - 1e-6:
                continue
            if section is not None and key not in uncut and not key.startswith(('scr', 'set', 'eclip', 'wash')):
                bb = c.BoundBox
                if bb.ZMax > section:
                    c = c.common(keep)
                    if c.isNull() or c.Volume < 1e-6:
                        continue
                    self.cut.append((key, faces_on_plane(c, section)))
            shapes.append(c)
        comp = Part.makeCompound(shapes)
        r = TechDraw.projectEx(comp, V(0, 0, 1))
        w = gost.S_THIN if thin else gost.S_MAIN
        for idx in (0, 3):
            if r[idx] and not r[idx].isNull():
                for e in r[idx].Edges:
                    sh.line(self.tr(edge_pts(e, defl)), w=w)
        if hidden:
            for idx in (5, 8):
                if r[idx] and not r[idx].isNull():
                    for e in r[idx].Edges:
                        sh.hidden(self.tr(edge_pts(e, defl)))
        for key, polys in self.cut:
            for rings in polys:
                rr = [self.tr(x) for x in rings]
                if key.startswith('spring'):
                    from matplotlib.patches import Polygon
                    sh.ax.add_patch(Polygon(rr[0], closed=True, color="k", lw=0, zorder=3))
                else:
                    a, sp = HATCH.get(key, (45, 2.0))
                    sh.hatch_poly(rr, spacing=sp, angle=a)

    def tr(self, pts2):
        return self.c + (np.asarray(pts2) - self.pv) * self.k

    def p(self, x, y, z):
        q = self.R @ np.array([x, y, z], float)
        return self.c + (q[:2] - self.pv) * self.k


def all_parts(xf=model.XF_MAX):
    parts = model.build(xf=xf)
    fas = [(k + str(i), s) for i, (n, s, k) in enumerate(model.fasteners()) if not k.startswith(('scr_m5', 'wash_m5'))]
    return parts, fas


def tech_lines(sh, lines, x, y, width, h=3.5, title=None):
    from drawings import tech_req
    return tech_req(sh, lines, x=x, y=y, width=width, h=h, title=bool(title))


# ================= СБОРОЧНЫЙ ЧЕРТЁЖ =================
def dw_assembly(pdf, mass_kg):
    parts, fas = all_parts()
    allp = parts + fas
    sh = Sheet("A3", name="Захват адаптивный\nСборочный чертёж", desig=DES + ".000 СБ", mass=F(mass_kg, 3),
               scale="1:1", litera="О")
    piv = (2.5, -26, -12)
    vm = AsmView(sh, allp, VIEWS["front"], 1.0, (118, 205), piv, section=0.0)
    vt = AsmView(sh, allp, VIEWS["top"], 1.0, (118, 100), piv)
    vl = AsmView(sh, allp, VIEWS["left"], 1.0, (215, 205), piv)
    noG = [(k, s) for k, s in allp if k not in ('gear1', 'gear2') and not k.startswith('set')]
    vb = AsmView(sh, noG, VIEWS["right"], 1.0, (288, 205), piv)
    sh.text(288, 283, "Б", h=5, ha="center")
    sh.text(288, 277, "(поз. 10, 11, 14, 15 не показаны)", h=2.5, ha="center")
    pb = vm.p(76, -5, 0)
    sh.thin([pb + (9, 0), pb]); sh.arrow(pb, (-1, 0)); sh.text(pb[0] + 4, pb[1] + 2, "Б", h=5)
    iso = AsmView(sh, allp, gost.iso_R(), 0.5, (372, 232), piv, defl=0.08)
    sh.text(372, 272, "(1:2)", h=3.5, ha="center")
    # размеры
    p = vm.p
    sh.dim(p(-64, 32.5, 0), p(-64, -84.5, 0), -10, "117*", ang='v')
    sh.dim(p(-28, -84.5, 0), p(28, -84.5, 0), -8, "56*", ang='h')
    p = vt.p
    sh.dim(p(-64, 0, 12), p(69, 0, 12), -10, "133*", ang='h')
    sh.dim(p(-15, 32.5, -35), p(15, 32.5, -35), 8, "30", ang='h')
    p = vl.p
    sh.dim(p(0, 32.5, -37), p(0, 32.5, 17), 14, "54*", ang='h')
    sh.dim(p(0, 32.5, -35), p(0, 32.5, -25), 6, "10", ang='h', flip_arrows=True)
    # позиции: верхний ряд
    pm = vm.p
    top = [(1, pm(-12, 22, 0)), (8, pm(5, 12, 0)), (5, pm(15, 0, 0)), (12, pm(34, 1.5, 0)),
           (6, pm(46, 0, 0)), (9, pm(55.5, 5, 0)), (2, pm(59, 15, 0))]
    xs = np.linspace(96, 180, len(top))
    for (n, pt), x in zip(top, xs):
        sh.posnum(pt, (x, 273), n)
    pl = vl.p
    sh.posnum(pl(-62, 12, 0), (251, 268), 19)
    sh.posnum(pl(-62.4, 0, 0), (251, 254), 20)
    pr = vb.p
    sh.posnum(pr(62, 5.48, -23 - 5.48), (318, 268), 16)
    # левая колонка
    left = [(13, pm(-40, 30, 0), 262), (3, pm(-59, 15, 0), 248), (7, pm(-46, 0, 0), 232), (4, pm(-35, -60, 0), 175), (MOTOR_POS, pm(-10, -9, -23), 155)]
    for n, pt, y in left:
        sh.posnum(pt, (34, y), n)
    pt_ = vt.p
    sh.posnum(pt_(-42, 32.5, -30), (34, 115), 17)
    right = [(10, pt_(66.5, 9, 10), 146), (15, pt_(65.5, 16, 0), 132), (18, pt_(59, 24.5, -28), 118), (14, pt_(65.5, 9, -23), 104), (11, pt_(66.5, 9, -28), 90)]
    for n, pt, y in right:
        sh.posnum(pt, (198, y), n)
    # --- технические характеристики и требования ---
    x0 = 236
    y = 66
    tr = ["Размеры для справок.",
          "Губки поз. 4 устанавливать симметрично относительно оси захвата: при вращении винта поз. 5 рабочие грани должны "
          "сходиться без перекоса; несимметричность не более 0,2 мм.",
          "Пружины поз. 12 устанавливать с предварительным поджатием до длины 11,4 мм (F1 = 8 Н).",
          "Резьбу винта поз. 5 и направляющие поз. 8 смазать водостойкой смазкой ЦИАТИМ-221.",
          "Установочные винты поз. 14, 15 застопорить фиксатором резьбы средней прочности.",
          "Ход губок от упора до упора - без заеданий при напряжении питания мотора 9 В."]
    top = tech_lines(sh, tr, x0, y, 178, h=2.8)
    ch = ["Тип привода - мотор-редуктор MUR Motor, 9 В, 100 об/мин, 0,0147 Н·м.",
          "Передача: зубчатая z1=16/z2=30 (i=1,875) + винт М6/М6LH (P = 1 мм).",
          "Усилие сжатия губок Fсж = 19,6 Н; компенсатор - пружины поз. 12 (F1 = 8 Н, ход 3,1 мм).",
          "Раскрытие губок 3...56 мм; время полного хода 30 с.",
          "Масса " + F(mass_kg, 3) + " кг; вес в воде 3,21 Н."]
    ch = ["Привод: MUR Motor 9 В, 100 об/мин, 0,0147 Н·м.", "Передача z1/z2 = 16/30 и винт М6/М6LH, P = 1 мм.",
          "Fсж = 19,6 Н; компенсатор: F1 = 8 Н, ход 3,1 мм.", "Раскрытие губок 3...56 мм, полный ход 30 с.",
          "Масса " + F(mass_kg, 3) + " кг, вес в воде 3,21 Н."]
    sh.text(x0 + 84, top + 1, "Технические требования", h=3.5, ha="center")
    yc = top + 8
    for i, l in enumerate(reversed(ch)):
        sh.text(x0 + 100, yc + i * 5.0, f"{len(ch) - i}. " + l, h=2.8) if False else None
    # характеристики - в правой колонке под изометрией
    sh.text(372, 190, "Технические характеристики", h=3.5, ha="center")
    yy = 183
    from drawings import tech_req
    tech_req(sh, ch, x=318, y=150, width=100, h=2.8)
    sh.save(pdf)


# ================= МОНТАЖНЫЙ ЧЕРТЁЖ =================
def dw_mount(pdf, bal, H1, H2):
    import frame
    fr = frame.load_frame()
    sheets = [s for k, (kind, nm, s) in fr.items() if kind == 'sheet']
    foams = [s for k, (kind, nm, s) in fr.items() if kind == 'foam']
    zones = [s for k, (kind, nm, s) in fr.items() if kind == 'zone']
    parts, fas = all_parts()
    grip = [model.to_rov(s) for k, s in parts + fas]
    m5 = [model.to_rov(s) for n, s, k in model.fasteners() if k in ('scr_m5', 'wash_m5')]
    blocks = []
    for sx, H in ((1, H1), (-1, H2)):
        x0 = sx * balance.FOAM_X - balance.FOAM_W / 2
        b = Part.makeBox(balance.FOAM_W, H, balance.FOAM_L, V(x0, balance.FOAM_Y0, bal['Zf'] - balance.FOAM_L / 2))
        blocks.append(b)
    sh = Sheet("A3", name="Захват адаптивный\nМонтажный чертёж", desig=DES + ".000 МЧ", scale="1:4" if False else "1:2",
               litera="О")
    k = 0.5
    # вид сбоку (СК ТНПА: Z вперёд -> на листе влево? используем вид слева: u=z, v=y)
    Rside = [(0, 0, 1), (0, 1, 0), (-1, 0, 0)]
    Rfront = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    vs = AsmView(sh, [('f', s) for s in sheets + foams], Rside, k, (102, 175), (0, -20, 20), thin=True)
    AsmView(sh, [('z', s) for s in zones], Rside, k, (102, 175), (0, -20, 20), thin=True)
    AsmView(sh, [('g', s) for s in grip + m5 + blocks], Rside, k, (102, 175), (0, -20, 20))
    vf = AsmView(sh, [('f', s) for s in sheets + foams], Rfront, k, (240, 175), (0, -20, 25), thin=True)
    AsmView(sh, [('g', s) for s in grip + m5 + blocks], Rfront, k, (240, 175), (0, -20, 25))
    sh.text(110, 252, "Вид слева", h=3.5, ha="center") if False else None
    # точка B и центр блоков
    import matplotlib.pyplot as plt
    for v in (vs,):
        b = v.p(0, 40, 0)
        sh.ax.add_patch(plt.Circle(b, 2.2, fill=False, lw=0.5 * gost.PT, zorder=6))
        sh.text(b[0] + 3, b[1] + 3, "B", h=5)
    p = vs.p
    sh.dim(p(0, 40, 0), p(0, 40, 70), 0, "", ang='h') if False else None
    sh.dim(p(0, -110, 0), p(0, -110, 70), -40, "70", ang='h')
    sh.dim(p(0, 40, 0), p(0, 40, bal['Zf']), 72, F(bal['Zf'], 0), ang='h')
    sh.dim(p(0, -70, 70), p(0, -187, 70), 0, "", ang='v') if False else None
    sh.dim(p(0, -70, 87), p(0, -187, 87), 60 * 0 + 30, "117", ang='v')
    sh.dim(p(0, 92, 25), p(0, 92, 95), 0, "", ang='h') if False else None
    sh.dim(p(0, 92 + H1, 25), p(0, 92 + H1, 95), 8, "70", ang='h')
    sh.dim(p(0, 40, -40), p(0, -110, -40), 0, "", ang='v') if False else None
    sh.dim(p(0, 40, -90), p(0, -110, -90), -8, "150", ang='v')
    sh.dim(p(0, 40, -85), p(0, 40, 0), 0, "", ang='h') if False else None
    q = vf.p
    sh.dim(q(-15, -70, 0), q(15, -70, 0), -66, "30", ang='h') if False else None
    sh.dim(q(37.5, 92 + H1, 0), q(97.5, 92 + H1, 0), 10, "60", ang='h')
    sh.dim(q(37.5, 92, 0), q(37.5, 92 + H1, 0), -6, F(H1), ang='v')
    sh.dim(q(-37.5, 92, 0), q(-37.5, 92 + H2, 0), 6, F(H2), ang='v')
    sh.dim(q(-67.5, 140, 0), q(67.5, 140, 0), 18 + (H1 - 48), "135", ang='h')
    sh.posnum(q(0, -150, 0), (315, 110), 1)
    sh.posnum(q(67.5, 92 + H1 / 2, 0), (300, 225), 2)
    sh.posnum(q(-67.5, 92 + H2 / 2, 0), (188, 262), 3)
    sh.posnum(q(15, -58, 45), (315, 160), 4)
    sh.posnum(q(-15, -61.5, 45), (176, 166), 5)
    # Таблица составных частей
    rows = [("1", DES + ".000", "Захват адаптивный", "1", ""),
            ("2", DES + ".014", "Блок плавучести", "1", "H=" + F(H1)),
            ("3", DES + ".014-01", "Блок плавучести", "1", "H=" + F(H2)),
            ("4", "", "Винт ISO 4762 M5x16", "4", ""),
            ("5", "", "Шайба ISO 7089 5", "4", "")]
    cw = [8, 35, 45, 8, 16]
    x0 = sh.W - 5 - sum(cw); y0 = 288
    hdr = ["Поз.", "Обозначение", "Наименование", "Кол.", "Примеч."]
    xx = x0
    for c, w_ in zip(hdr, cw):
        sh.rect(xx, y0 - 10, xx + w_, y0); sh.text_fit(xx, y0 - 10, xx + w_, y0, c, h=3.0); xx += w_
    for i, r in enumerate(rows):
        xx = x0
        for j, w_ in enumerate(cw):
            sh.rect(xx, y0 - 10 - (i + 1) * 8, xx + w_, y0 - 10 - i * 8, w=gost.S_THIN)
            sh.text_fit(xx, y0 - 10 - (i + 1) * 8, xx + w_, y0 - 10 - i * 8, r[j], h=3.0, ha="left" if j == 2 else "center")
            xx += w_
    tr = ["Рама ТНПА, зоны ограничения и штатные блоки плавучести показаны тонкими линиями.",
          "Захват поз. 1 крепить к нижней пластине рамы по существующим отв. ⌀5,5 (X = ±15; Z = 35 и 45 мм от B) "
          "винтами поз. 4 с шайбами поз. 5; новых отверстий в раме не требуется.",
          "Блоки плавучести поз. 2, 3 устанавливать на штатные блоки плавучести, центр блоков - Z = "
          + F(bal['Zf'], 0) + " мм от B, X = ±67,5 мм; крепление - клей-герметик полиуретановый + 2 нейлоновых хомута.",
          "Блок большей высоты (поз. 2) - со стороны мотора захвата (+X).",
          "После монтажа проверить нейтральную плавучесть и отсутствие дифферента в бассейне; при необходимости "
          "подрезать блоки по высоте."]
    tech_lines(sh, tr, 25, 10, 200, h=3.0)
    sh.save(pdf)


# ================= СПЕЦИФИКАЦИЯ =================
def spec_rows(total_std=True):
    R = []
    R.append(("H", "Документация"))
    R.append(("R", "A3", "", "", DES + ".000 СБ", "Сборочный чертёж", "", ""))
    R.append(("R", "A3", "", "", DES + ".000 МЧ", "Монтажный чертёж", "", ""))
    R.append(("R", "A4", "", "", DES + ".000 ПЗ", "Пояснительная записка", "", ""))
    R.append(("E",))
    R.append(("H", "Детали"))
    seen = set()
    fmt = {'jaw_r': 'A3', 'screw': 'A3'}
    cnt = {}
    for k in POS:
        cnt[POS[k]] = cnt.get(POS[k], 0) + 1
    for k, pos in sorted(POS.items(), key=lambda t: t[1]):
        if pos in seen:
            continue
        seen.add(pos)
        inf = model.PARTS_INFO[k]
        R.append(("R", fmt.get(k, 'A4'), "", str(pos), inf[1], inf[2], str(cnt[pos]), ""))
    R.append(("E",))
    R.append(("H", "Стандартные изделия"))
    for pos, nm, n, key in STD:
        R.append(("R", "", "", str(pos), "", nm.replace("x", "×"), str(n), ""))
    R.append(("E",))
    R.append(("H", "Прочие изделия"))
    R.append(("R", "", "", str(MOTOR_POS), "", "Мотор-редуктор MUR Motor", "1", "robocenter.net"))
    return R


def dw_spec(pdf):
    rows = spec_rows()
    cw = [6, 6, 8, 70, 63, 10, 22]
    hdr = ["Формат", "Зона", "Поз.", "Обозначение", "Наименование", "Кол.", "Приме-\nчание"]
    RH = 8
    # первый лист: от y=45 (над формой 2) до y=292-15(шапка)
    pages = []
    cur = []
    first_cap = int((292 - 15 - 45) / RH)
    cap = first_cap
    for r in rows:
        if len(cur) >= cap:
            pages.append(cur); cur = []; cap = int((292 - 15 - 20) / RH)
        cur.append(r)
    pages.append(cur)
    n = len(pages)
    for pi, pr in enumerate(pages):
        if pi == 0:
            sh = Sheet("A4", title_form=2, name="Захват адаптивный", desig=DES + ".000", sheet=1, sheets=n, litera="О")
            ybot = 45
        else:
            sh = Sheet("A4", title_form=3, desig=DES + ".000", sheet=pi + 1)
            ybot = 20
        x0 = 20; ytop = 292
        # шапка
        xx = x0
        for c, w_ in zip(hdr, cw):
            sh.rect(xx, ytop - 15, xx + w_, ytop)
            if w_ <= 8:
                sh.text((xx + xx + w_) / 2 + 1, ytop - 7.5, c.replace("\n", ""), h=2.5, ha="center", va="center", rot=90)
            else:
                sh._name(xx, ytop - 15, xx + w_, ytop, c, h=3.5)
            xx += w_
        nrows = int((ytop - 15 - ybot) / RH)
        for i in range(nrows):
            yy = ytop - 15 - (i + 1) * RH
            xx = x0
            for w_ in cw:
                sh.rect(xx, yy, xx + w_, yy + RH, w=gost.S_THIN)
                xx += w_
        # вертикальные основные линии
        xx = x0
        for w_ in cw + [0]:
            sh.line([(xx, ybot), (xx, ytop)])
            xx += w_
        for i, r in enumerate(pr):
            yy = ytop - 15 - (i + 1) * RH
            if r[0] == "H":
                xs = x0 + sum(cw[:4])
                sh.text(xs + cw[4] / 2, yy + 2.2, r[1], h=3.5, ha="center")
                sh.thin([(xs + cw[4] / 2 - sh.text_width(r[1], 3.5) / 2, yy + 1.4), (xs + cw[4] / 2 + sh.text_width(r[1], 3.5) / 2, yy + 1.4)])
            elif r[0] == "R":
                vals = r[1:]
                xx = x0
                for j, w_ in enumerate(cw):
                    t = vals[j]
                    if t:
                        if j in (3, 4):
                            hh = 3.5
                            if sh.text_width(t, hh) > w_ - 2:
                                hh = hh * (w_ - 2) / sh.text_width(t, hh)
                            sh.text(xx + 1.5, yy + 2.2, t, h=hh)
                        elif j == 6:
                            hh = 2.5
                            words = t
                            if sh.text_width(t, hh) > w_ - 1:
                                parts = t.split(" ", 1)
                                sh.text(xx + 1, yy + 4.6, parts[0], h=2.2); sh.text(xx + 1, yy + 1.2, parts[1] if len(parts) > 1 else "", h=2.2)
                            else:
                                sh.text(xx + 1, yy + 2.2, t, h=hh)
                        else:
                            sh.text(xx + w_ / 2, yy + 2.2, t, h=3.5, ha="center")
                    xx += w_
        sh.save(pdf)
