# -*- coding: utf-8 -*-
"""Чертежи оригинальных деталей. Запуск внутри FreeCAD (freecadcmd)."""
import sys, math
sys.path.insert(0, '/home/semen_baki/NTO/ИЗ/construct/scripts')
import numpy as np
import FreeCAD as App
import Part
import model
import gost
from gost import Sheet, View, VIEWS, fmtnum as F

V = App.Vector
DES = model.DES
TT_GEN = "Неуказанные предельные отклонения размеров: отверстий H14, валов h14, остальных ±IT14/2."
TT_EDGE = "Острые кромки притупить 0,3...0,5 мм."
R_TOP_Z = [(0, 0, 1), (1, 0, 0), (0, 1, 0)]       # вид сверху с горизонталью вдоль z
MAT_AL5 = "Лист Б-ПН-5 ГОСТ 21631-76\nД16Т ГОСТ 4784-2019"
MAT_AL6 = "Лист Б-ПН-6 ГОСТ 21631-76\nД16Т ГОСТ 4784-2019"
MAT_AL8 = "Лист Б-ПН-8 ГОСТ 21631-76\nД16Т ГОСТ 4784-2019"


def mass_of(key, shape):
    return shape.Volume * 1e-9 * model.PARTS_INFO[key][4]


def mtxt(m):
    return F(m, 3)


def tech_req(sh, lines, x=None, y=None, h=3.5, width=185, title=False):
    x = sh.tx0 + 5 if x is None else x
    yy = (5 + 55 + 8) if y is None else y
    wrapped = []
    for i, l in enumerate(lines):
        words = (f"{i + 1}. " + l).split(" ")
        cur = ""
        for w_ in words:
            t = (cur + " " + w_) if cur else w_
            if sh.text_width(t, h) > width - 10:
                wrapped.append(cur); cur = "    " + w_
            else:
                cur = t
        wrapped.append(cur)
    for i, l in enumerate(reversed(wrapped)):
        sh.text(x, yy + i * h * 1.85, l, h=h)
    top = yy + len(wrapped) * h * 1.85
    if title:
        sh.text(x + (width - 10) / 2, top + 2, "Технические требования", h=5, ha="center")
    return top


def rough_on(sh, p, txt, up=True):
    """Знак шероховатости на поверхности (точка p - на линии контура)."""
    x, y = p
    s = 1 if up else -1
    sh.thin([(x - 1.73, y + 3 * s), (x, y), (x + 3.46 * 1.6, y + 6 * s)])
    sh.thin([(x + 5.5, y + 6 * s), (x + 7 + sh.text_width(txt, 3.0), y + 6 * s)])
    sh.text(x + 6.5, y + (7 if up else -10), txt, h=3.0)


def standard_req(sh, extra, ra="Ra 6,3", edge=True, **kw):
    sh.roughness(sh.W - 50, sh.H - 5 - 14, ra)
    tech_req(sh, extra + [TT_GEN] + ([TT_EDGE] if edge else []), **kw)


# ============== 1. Основание ==============
def dw_base(pdf):
    s = model.make_base()
    sh = Sheet("A4", name="Основание", desig=DES + ".001", material=MAT_AL5, mass=mtxt(mass_of('base', s)),
               scale="1:1", litera="О")
    v = View(sh, s, VIEWS["top"], 1.0, (110, 218), pivot=(0, 22, -12.5))
    p = v.p
    y = 24.5
    sh.dim(p(-62, y, -37), p(62, y, -37), 12, "124", ang='h')
    sh.dim(p(62, y, -37), p(62, y, 12), 16, "49", ang='v')
    sh.dim(p(-59, y, 6), p(59, y, 6), -20, "118", ang='h')
    sh.dim(p(-42, y, 5), p(42, y, 5), -12, "84", ang='h')
    sh.dim(p(-62, y, -37), p(-62, y, -28), -8, "9", ang='v', flip_arrows=True)
    sh.dim(p(-62, y, -28), p(-62, y, 6), -8, "34", ang='v')
    sh.dim(p(-62, y, -37), p(-62, y, -30), -20, "7", ang='v', flip_arrows=True)
    sh.dim(p(-62, y, -30), p(-62, y, 5), -20, "35", ang='v')
    sh.dim(p(-30, y, -8), p(30, y, -8), 5, "60", ang='h')
    sh.dim(p(30, y, -22), p(30, y, -8), 5, "14", ang='v')
    sh.dim(p(30, y, -37), p(30, y, -22), 5, "15", ang='v')
    sh.radius(p(-26, y, -12), 4.0, 135, "R4", L=6)
    for xx in (-59, 59):
        for zz in (-28, 6):
            v.cross(p(xx, y, zz), 3.4)
    for xx in (-42, 42):
        for zz in (-30, 5):
            v.cross(p(xx, y, zz), 3.4)
    v.cl(p(0, y, -40), p(0, y, 15), ext=0)
    sh.leader(p(-59, y, 6) + (1.2, -1.2), p(-59, y, 6) + (8, -36), "4 отв. ⌀3,4, зенк. ⌀6,7×90°", h=3.0)
    sh.leader(p(42, y, 5) + (-1.2, -1.2), p(42, y, 5) + (-22, -44), "4 отв. ⌀3,4, зенк. ⌀6,7×90° с обр. стороны", h=3.0)
    pa1 = p(-70, y, 6); pa2 = p(70, y, 6)
    sh.secmark(pa1, pa2, "А", (0, -1))
    sa = View(sh, s, VIEWS["front"], 1.0, (110, 140), pivot=(0, 22, 6), section=6.0)
    q = sa.p
    sh.text(110, 150, "А–А", h=5, ha="center")
    sh.dim(q(62, 19.5, 6), q(62, 24.5, 6), 8, "5", ang='v', flip_arrows=True)
    sa.cl(q(-59, 16, 6), q(-59, 28, 6), ext=0); sa.cl(q(59, 16, 6), q(59, 28, 6), ext=0)
    standard_req(sh, ["Радиусы скругления наружных углов R4.", "Покрытие: Ан.Окс.нхр."])
    sh.save(pdf)


# ============== 2, 3. Щеки ==============
R_PLATE_R = [(0, 0, -1), (0, 1, 0), (1, 0, 0)]      # наблюдатель снаружи (+x)
R_PLATE_L = [(0, 0, 1), (0, 1, 0), (-1, 0, 0)]      # наблюдатель снаружи (-x)


def dw_plate(pdf, right=True):
    s = model.make_end_plate(right)
    key = 'plate_r' if right else 'plate_l'
    nm = "Щека правая" if right else "Щека левая"
    sg = 1 if right else -1
    sh = Sheet("A4", name=nm, desig=DES + (".002" if right else ".003"), material=MAT_AL6,
               mass=mtxt(mass_of(key, s)), scale="2:1", litera="О")
    R = R_PLATE_R if right else R_PLATE_L
    X0 = 59 * sg
    v = View(sh, s, R, 2.0, (118, 205), pivot=(X0, 0, -12.5))
    p = lambda y, z: v.p(X0, y, z)
    zl = 12 if right else -37      # левая кромка на виде
    zr = -37 if right else 12
    sh.dim(p(19.5, -37), p(19.5, 12), 10, "49", ang='h')
    sh.dim(p(-20, zr), p(19.5, zr), 20, "39,5", ang='v')
    sh.dim(p(0, zl), p(19.5, zl), -16, "19,5", ang='v')
    sh.dim(p(-12, zl), p(12, zl), -28, "24", ang='v')
    v.cross(p(0, 0), 8.0); v.cross(p(12, 0), 3.4); v.cross(p(-12, 0), 3.4)
    for zz in (-28, 6):
        v.cl(p(9, zz), p(21, zz), ext=0)
    sh.dim(p(-20, 12), p(-20, 0), -12, "12", ang='h', tpos=0.3)
    sh.dim(p(-20, -28), p(-20, 6), -24, "34", ang='h')
    sh.dim(p(-20, 6), p(-20, 12), -24, "6", ang='h', flip_arrows=True)
    sh.radius(p(0, 0), 8.0, 160 if right else 20, "⌀8H7", L=14)
    pa = p(12, 0); sa_ = 1 if pa[0] > 118 else -1
    sh.leader(pa + np.array([1.7 * sa_, 1.7]), np.array([pa[0] + 6 * sa_, 270]), "2 отв. ⌀3,4, зенк. ⌀6,7×90°", h=3.0)
    pm3 = p(16, -28 if right else 6); sm = 1 if pm3[0] > 118 else -1
    sh.leader(pm3, np.array([pm3[0] + 6 * sm, 263]), "2 отв. М3-7Н, глуб. 8", h=3.0)
    if right:
        mz = model.P['motor_z']
        v.cross(p(0, mz), 6.3)
        sh.dim(p(-20, mz), p(-20, 0), -12, "23", ang='h')
        sh.radius(p(0, mz), 6.3, -70, "⌀6,3", L=30)
        c = p(0, mz)
        import matplotlib.pyplot as plt
        sh.ax.add_patch(plt.Circle(c, 7.75 * 2, fill=False, lw=gost.S_THIN * gost.PT, ls=(0, (10, 2, 1, 2)), zorder=2))
        hs = [p(a_, mz + b_) for a_ in (-5.48, 5.48) for b_ in (-5.48, 5.48)]
        hp = max(hs, key=lambda t: t[0] - t[1])          # правое нижнее на листе
        sh.leader(hp + (1.2, -1.2), np.array([hp[0] + 5, 147]), "4 отв. ⌀2,2, зенк. ⌀3,8×90°", h=3.0)
        sh.text(hp[0] + 6, 141, "на ⌀15,5 под 45° к осям", h=3.0)
    a1 = v.p(X0, 0, 12 + 4 * sg) if False else p(0, zl) + (-10, 0)
    a2 = p(0, zr) + (10, 0)
    sh.secmark(a1, a2, "А", (0, -1))
    Rs = [tuple(R[0]), tuple(np.cross((0, 1, 0), R[0])), (0, 1, 0)]
    sa = View(sh, s, Rs, 2.0, (118, 116), pivot=(X0, 0, -12.5), section=0.0)
    q = lambda xx, zz: sa.p(xx, 0, zz)
    sh.text(118, 131, "А–А", h=5, ha="center")
    sh.dim(q(56 * sg, zr), q(62 * sg, zr), 10, "6", ang='v', flip_arrows=True)
    sa.cl(q(50 * sg, 0), q(68 * sg, 0), ext=0)
    if right:
        sa.cl(q(50 * sg, model.P['motor_z']), q(68 * sg, model.P['motor_z']), ext=0)
    standard_req(sh, ["Отв. ⌀8H7 под втулку поз. 9 (запрессовка).", "Радиусы скругления нижних углов R5.", "Покрытие: Ан.Окс.нхр."])
    sh.save(pdf)


# ============== 4. Губка ==============
def dw_jaw(pdf):
    s = model.make_jaw_right()
    q = model.P
    sh = Sheet("A3", name="Губка", desig=DES + ".004", material="Капролон ПА6\nТУ 2224-036-00203803-2012",
               mass=mtxt(mass_of('jaw_r', s)), scale="2:1", litera="О")
    k = 2.0
    yt = q['y_tip']
    vf = View(sh, s, VIEWS["left"], k, (112, 170), pivot=(0, -33, 0))
    vs = View(sh, s, VIEWS["back"], k, (205, 170), pivot=(13, -33, 0))
    p = vf.p
    sh.dim(p(0, yt, -17), p(0, yt, 17), -12, "34", ang='h')
    sh.dim(p(0, 18.5, -9), p(0, 18.5, 9), 8, "18", ang='h')
    sh.dim(p(0, yt, -17), p(0, 18.5, -17), -26, "103", ang='v')
    sh.dim(p(0, -18.5, -9), p(0, 18.5, -9), -10, "37", ang='v')
    sh.dim(p(0, yt, 17), p(0, yt + q['slot_v0'], 17), 8, "2", ang='v', flip_arrows=True)
    sh.dim(p(0, yt + q['slot_v0'], 17), p(0, yt + q['slot_v1'], 17), 8, "5,5", ang='v', flip_arrows=True, tshift=7)
    sh.dim(p(0, yt, 17), p(0, yt + q['cylv_vc'], 17), 20, F(q['cylv_vc']), ang='v')
    sh.dim(p(0, yt, 17), p(0, yt + q['plugv_v0'], 17), 30, F(q['plugv_v0']), ang='v')
    sh.dim(p(0, yt + q['plugv_v0'], 17), p(0, yt + q['plugv_v1'], 17), 30, F(q['plugv_v1'] - q['plugv_v0']), ang='v')
    sh.dim(p(0, yt + q['plugv_v1'], -6.17), p(0, yt + q['plugv_v1'], 6.17), 6, "12,3", ang='h')
    fw = math.sqrt(q['fun_r'] ** 2 - q['plug_off'] ** 2)
    sh.dim(p(0, yt + 33, -fw), p(0, yt + 33, fw), -7, "17,7", ang='h')
    vf.cl(p(0, yt - 4, 0), p(0, 22, 0), ext=0)
    for yy in (12, 0, -12):
        vf.cl(p(0, yy, -12), p(0, yy, 12), ext=0)
    sh.radius(p(0, 12, 0), 6.3, 30, "2 отв. ⌀6,3H11", L=10)
    sh.radius(p(0, 0, 0), 7.0, 205, "⌀7", L=8)
    # профиль
    p = vs.p
    sh.dim(p(0, 18.5, 0), p(26, 18.5, 0), 8, "26", ang='h')
    sh.dim(p(0, yt, 0), p(14, yt, 0), -12, "14", ang='h')
    sh.dim(p(26, 0, 0), p(26, 12, 0), -8, "12", ang='v')
    sh.dim(p(26, -12, 0), p(26, 0, 0), -8, "12", ang='v')
    sh.dim(p(q['win_x0'], 5.3, 0), p(q['win_x1'], 5.3, 0), 18, "19,4", ang='h')
    sh.dim(p(0, 5.3, 0), p(q['win_x0'], 5.3, 0), 18, "3", ang='h', flip_arrows=True)
    sh.dim(p(0, -5.3, 0), p(0, 5.3, 0), 8, "10,6", ang='v')
    yc = yt + q['cylv_vc']
    sh.leader(p(20, -24.5, 0), p(20, -24.5, 0) + (40, 8), "12×45°", h=3.0)
    sh.leader(p(5, yc + 8.66, 0), p(5, yc + 8.66, 0) + (36, 14), "призма 120°, глуб. 10 (вдоль грани)", h=3.0)
    sh.leader(p(1.5, yt + 4.75, 0), p(1.5, yt + 4.75, 0) + (36, 20), "паз 5,5, глуб. 3", h=3.0)
    sh.leader(p(0.75, yt + 0.75, 0), p(0.75, yt + 0.75, 0) + (36, 10), "1,5×45°", h=3.0)
    sh.leader(p(13, yt + 1, 0), p(13, yt + 1, 0) + (-8, -10), "2×45°", h=3.0)
    for yy in (12, 0, -12):
        vs.cl(p(-3, yy, 0), p(29, yy, 0), ext=0)
    yA = yt + 15
    sh.secmark(vs.p(30, yA, 0), vs.p(-4, yA, 0), "А", (0, -1))
    sa = View(sh, s, R_TOP_Z, k, (365, 235), pivot=(7, yA, 0), section=yA)
    sh.text(365, 256, "А–А", h=5, ha="center")
    p = sa.p
    c = p(-q['plug_off'], yA, 0)
    sh.radius(c, q['fun_r'] * k, 50, "R10,2", L=14)
    sh.ax.plot(*c, marker="+", color="k", ms=8)
    sh.dim(p(0, yA, -17), p(14, yA, -17), -10, "14", ang='v')
    sh.dim(c, p(0, yA, 17), 10, "5,1", ang='v')
    sh.dim(p(0, yA, -17), p(0, yA, 17), -10, "34", ang='h')
    sh.roughness(sh.W - 50, sh.H - 5 - 14, "Ra 6,3")
    tech_req(sh, ["Профиль рабочей грани (воронка R10,2, призмы 120°, паз) фрезеровать на станке с ЧПУ по 3D-модели.",
                  "Ось воронки R10,2 и призмы 120° под корпус штекера ⌀15 вынесена за рабочую грань на 5,1 мм.",
                  "Отв. ⌀6,3H11 под направляющие обрабатывать в сборе с парной губкой (кондуктор).",
                  TT_GEN, TT_EDGE], x=25, y=10, width=205)
    sh.save(pdf)


# ============== 5. Винт ходовой ==============
def dw_screw(pdf):
    s = model.make_screw()
    sh = Sheet("A3", name="Винт ходовой", desig=DES + ".005", material="Круг 7-h11 ГОСТ 7417-75\n12Х18Н10Т ГОСТ 5632-2014",
               mass=mtxt(mass_of('screw', s)), scale="2:1", litera="О")
    k = 2.0
    v = View(sh, s, VIEWS["front"], k, (200, 200), pivot=(2.5, 0, 0))
    p = lambda x, y=0: v.p(x, y, 0)
    v.cl(p(-67), p(72), ext=0)
    # условное изображение резьбы - тонкие линии по внутреннему диаметру
    d1 = 4.917 / 2
    for a, b in ((-55, -1), (1, 55)):
        sh.thin([p(a + 0.5, d1), p(b - 0.5, d1)]); sh.thin([p(a + 0.5, -d1), p(b - 0.5, -d1)])
    sh.dim(p(-64, 3), p(69, 3), 40, "133", ang='h')
    sh.dim(p(-64, 3), p(-55, 3), 14, "9", ang='h')
    sh.dim(p(-55, 3), p(-1, 3), 14, "54", ang='h')
    sh.dim(p(-1, 3), p(1, 3), 14, "2", ang='h', flip_arrows=True)
    sh.dim(p(1, 3), p(55, 3), 14, "54", ang='h')
    sh.dim(p(55, 3), p(69, 3), 14, "14", ang='h')
    sh.dim(p(62, 3), p(69, 3), 26, "7", ang='h')
    sh.dim(p(-64, -2.5), p(-62.8, -2.5), -12, "1,2", ang='h', flip_arrows=True)
    sh.dim(p(-62.8, -2.5), p(-62.1, -2.5), -24, "0,7", ang='h', flip_arrows=True)
    sh.leader(p(-30, 3), p(-30, 3) + (-10, 22), "М6LH-6g", h=3.5)
    sh.leader(p(30, 3), p(30, 3) + (10, 22), "М6-6g", h=3.5)
    sh.dim(p(-60, -2.5), p(-60, 2.5), -30, "⌀5f7", ang='v')
    sh.dim(p(60, -2.5), p(60, 2.5), 30 + 22, "⌀5f7", ang='v') if False else None
    sh.leader(p(58, 2.5), p(58, 2.5) + (16, 30), "⌀5f7", h=3.5)
    sh.leader(p(0, -2.25), p(0, -2.25) + (8, -22), "⌀4,5", h=3.5)
    sh.leader(p(-62.45, -2.0), p(-62.45, -2.0) + (-14, -36), "⌀4h11", h=3.5)
    # разрез А-А по лыске
    a1 = v.p(65.5, 0, 0) + (0, 14); a2 = v.p(65.5, 0, 0) - (0, 14)
    sh.secmark(a1, a2, "А", (1, 0))
    sa = View(sh, s, [(0, 0, -1), (0, 1, 0), (1, 0, 0)], 4.0, (330, 140), pivot=(65.5, 0, 0), section=65.5 * 1)
    sh.text(330, 160, "А–А (4:1)", h=5, ha="center")
    sh.dim(sa.p(65.5, -2.5, 0), sa.p(65.5, 2.0, 0), 20, "4,5", ang='v')
    sa.cross(sa.p(65.5, 0, 0), 10)
    sh.roughness(sh.W - 50, sh.H - 5 - 14, "Ra 3,2")
    rough_on(sh, p(-59, 2.5), "Ra 0,8")
    rough_on(sh, p(57, 2.5), "Ra 0,8")
    tech_req(sh, ["Резьба М6LH-6g - левая, М6-6g - правая; сбег резьбы к проточке ⌀4,5.",
                  "Канавка под стопорную шайбу DIN 6799-4.",
                  "Лыску выполнять после нарезания резьбы.", TT_GEN, "Неуказанные фаски 0,5×45°.", "Пассивировать."],
             x=236, width=178)
    sh.save(pdf)


# ============== 6, 7. Гайки ==============
def dw_nut(pdf, left=False):
    s = model.make_nut(0.0)
    key = 'nut_l' if left else 'nut_r'
    sh = Sheet("A4", name="Гайка ходовая" + (" левая" if left else ""), desig=DES + (".007" if left else ".006"),
               material="Квадрат 10 ЛС59-1 ГОСТ 2060-2006", mass=mtxt(mass_of(key, s)), scale="5:1", litera="О")
    k = 5.0
    v1 = View(sh, s, [(0, 0, -1), (0, 1, 0), (1, 0, 0)], k, (80, 195), pivot=(4, 0, 0))
    v2 = View(sh, s, VIEWS["front"], k, (165, 195), pivot=(4, 0, 0))
    p = v1.p
    sh.dim(p(8, -5, 5), p(8, -5, -5), -14, "10", ang='h')
    sh.dim(p(8, -5, -5), p(8, 5, -5), 12, "10", ang='v')
    v1.cross(p(8, 0, 0), 15)
    sh.radius(p(8, 0, 0), 15, 45, "М6LH-7H" if left else "М6-7H", L=20)
    p = v2.p
    sh.dim(p(0, 5, 0), p(8, 5, 0), 12, "8", ang='h')
    sh.leader(p(0, 5, 0) + (1.2, -1.2), p(0, 5, 0) + (-30, 22), "0,5×45° (8 кромок)", h=3.0)
    v2.cl(p(-1, 0, 0), p(9, 0, 0), ext=2)
    d1 = 4.917 / 2
    standard_req(sh, (["Резьба левая."] if left else []) + ["Допуск перпендикулярности торцев к оси резьбы 0,05 мм."], ra="Ra 3,2")
    sh.save(pdf)


# ============== 8. Ось направляющая ==============
def dw_rod(pdf):
    s = model.make_rod(0.0)
    sh = Sheet("A4", name="Ось направляющая", desig=DES + ".008", material="Пруток 6-h9 ГОСТ 7417-75\n12Х18Н10Т ГОСТ 5632-2014",
               mass=mtxt(mass_of('rod_u', s)), scale="1:1", litera="О")
    v = View(sh, s, VIEWS["front"], 1.0, (112, 200))
    p = lambda x, y=0: v.p(x, y, 0)
    v.cl(p(-59), p(59), ext=0)
    sh.dim(p(-56, 3), p(56, 3), 16, "112", ang='h')
    sh.dim(p(56, -3), p(56, 3), 10, "⌀6h9", ang='v')
    sh.dim(p(48, -1.5), p(56, -1.5), -14, "8", ang='h')
    sh.leader(p(-52, 1.5), p(-52, 1.5) + (12, 30), "М3-7Н, глуб. резьбы 6 (2 отв.)", h=3.5)
    rough_on(sh, p(10, 3), "Ra 0,8")
    standard_req(sh, ["Неуказанные фаски 0,5×45°.", "Пассивировать."], ra="Ra 3,2")
    sh.save(pdf)


# ============== 9. Втулка ==============
def dw_bushing(pdf):
    s = model.make_bushing(True)
    sh = Sheet("A4", name="Втулка", desig=DES + ".009", material="Пруток БрО5Ц5С5 ГОСТ 613-79",
               mass=mtxt(mass_of('bush_r', s)), scale="5:1", litera="О")
    k = 5.0
    v = View(sh, s, VIEWS["front"], k, (110, 190), pivot=(58.5, 0, 0), section=0.0)
    p = lambda x, y: v.p(x, y, 0)
    v.cl(p(53, 0), p(64, 0), ext=0)
    sh.dim(p(55, 5.5), p(62, 5.5), 14, "7", ang='h')
    sh.dim(p(55, 5.5), p(56, 5.5), 6, "1", ang='h', flip_arrows=True)
    sh.dim(p(55, -5.5), p(55, 5.5), -12, "⌀11", ang='v')
    sh.dim(p(62, -4), p(62, 4), 12, "⌀8p6", ang='v')
    sh.dim(p(62, -2.65), p(62, 2.65), 30, "⌀5,3H9", ang='v')
    standard_req(sh, ["Неуказанные фаски 0,3×45°."], ra="Ra 3,2")
    rough_on(sh, p(59, 2.65), "Ra 0,8", up=False) if False else None
    sh.save(pdf)


# ============== 10, 11. Зубчатые колёса ==============
def gear_table(sh, m, z, d, x0=None, y0=None):
    rows = [("Модуль", "m", F(m)), ("Число зубьев", "z", str(z)), ("Нормальный исходный контур", "-", "ГОСТ 13755-2015"),
            ("Коэффициент смещения", "x", "0"), ("Степень точности по ГОСТ 1643-81", "-", "8-B"),
            ("Делительный диаметр", "d", F(d))]
    x0 = sh.W - 5 - 110 if x0 is None else x0
    y0 = sh.H - 5 - 30 if y0 is None else y0
    cw = [65, 12, 33]; rh = 8
    for i, (a, b, c) in enumerate(rows):
        yy = y0 - (i + 1) * rh
        sh.rect(x0, yy, x0 + sum(cw), yy + rh, w=gost.S_THIN)
        sh.thin([(x0 + cw[0], yy), (x0 + cw[0], yy + rh)]); sh.thin([(x0 + cw[0] + cw[1], yy), (x0 + cw[0] + cw[1], yy + rh)])
        sh.text_fit(x0, yy, x0 + cw[0], yy + rh, a, h=3.0, ha="left")
        sh.text_fit(x0 + cw[0], yy, x0 + cw[0] + cw[1], yy + rh, b, h=3.5)
        sh.text_fit(x0 + cw[0] + cw[1], yy, x0 + sum(cw), yy + rh, c, h=3.5)
    sh.rect(x0, y0 - len(rows) * rh, x0 + sum(cw), y0, w=gost.S_MAIN)


def dw_gear(pdf, big=True):
    q = model.P
    if big:
        s = model.make_gear2(); key = 'gear2'; z = q['z2']; cz = 0.0; nm = "Колесо зубчатое"; des = ".010"
    else:
        s = model.make_gear1(); key = 'gear1'; z = q['z1']; cz = q['motor_z']; nm = "Шестерня"; des = ".011"
    s.translate(V(0, 0, -cz))
    m = q['m']; d = m * z; da = d + 2 * m
    sh = Sheet("A4", name=nm, desig=DES + des, material="Пруток ЛС59-1 ГОСТ 2060-2006" if True else "",
               mass=mtxt(mass_of(key, s)), scale="4:1" if not big else "2:1", litera="О")
    k = 4.0 if not big else 2.0
    xm = q['gear_x0'] + q['gear_w'] / 2
    # разрез по оси (плоскость z=0, оставляем z<0)
    sa = View(sh, s, VIEWS["front"], k, (65, 175), pivot=(xm, 0, 0), section=0.0)
    vf = View(sh, s, [(0, 0, -1), (0, 1, 0), (1, 0, 0)], k, (145, 175), pivot=(xm, 0, 0))
    p = lambda x, y: sa.p(x, y, 0)
    x0, x1 = q['gear_x0'], q['gear_x0'] + q['gear_w']
    sh.dim(p(x0, da / 2), p(x1, da / 2), 8, F(q['gear_w']), ang='h')
    sh.dim(p(x0, -da / 2), p(x0, da / 2), -10, "⌀" + F(da) + "h11", ang='v')
    sh.thin([p(x0 - 1, d / 2), p(x1 + 1, d / 2)], dashes=(10, 3, 2, 3))
    sa.cl(p(x0 - 4, 0), p(x1 + 4, 0), ext=0)
    pv = vf.p
    vf.cross(pv(x1, 0, 0), da / 2 * k + 3)
    import matplotlib.pyplot as plt
    sh.ax.add_patch(plt.Circle(pv(x1, 0, 0), d / 2 * k, fill=False, lw=gost.S_THIN * gost.PT, ls=(0, (12, 3, 2, 3)), zorder=2))
    if big:
        sh.radius(pv(x1, 0, 0), 2.5 * k, 225, "⌀5H7", L=18)
        sh.dim(pv(x1, -2.5, 0), pv(x1, 2.0, 0), 22, "4,5", ang='v')
        sh.leader(p(xm, 6), p(xm, 6) + (-28, 26), "М3-7Н", h=3.5)
    else:
        sh.radius(pv(x1, 0, 0), 3.0 * k, 225, "⌀6H7", L=16)
        sh.dim(pv(x1, -3.0, 0), pv(x1, 1.0, 0), 24, "4", ang='v')
        sh.leader(p(xm, 4), p(xm, 4) + (-26, 28), "М3-7Н", h=3.5)
    gear_table(sh, m, z, d)
    standard_req(sh, ["Зубья нарезать модульной фрезой m=1 на фрезерном станке с делительной головкой.",
                      "Резьбовое отверстие М3 под установочный винт - на середине ширины венца, ось через впадину."], ra="Ra 3,2")
    sh.save(pdf)


# ============== 12. Пружина ==============
def dw_spring(pdf):
    q = model.P
    H0 = q['spr_H0']
    s = model.spring_solid(H0, 0.0)
    sh = Sheet("A4", name="Пружина", desig=DES + ".012", material="Проволока 1,0-12Х18Н10Т\nГОСТ 18143-72",
               mass=mtxt(mass_of('spring_r', s)), scale="5:1", litera="О")
    k = 5.0
    v = View(sh, s, VIEWS["front"], k, (70, 205), pivot=(H0 / 2, 0, 0), hidden=False)
    p = lambda x, y: v.p(x, y, 0)
    v.cl(p(-2, 0), p(H0 + 2, 0), ext=0)
    D = q['spr_D']; dw = q['spr_d']
    sh.dim(p(0, D / 2 + dw / 2), p(H0, D / 2 + dw / 2), 12, "H₀=" + F(H0) + "±0,3", ang='h')
    sh.dim(p(H0, -(D + dw) / 2), p(H0, (D + dw) / 2), 12, "⌀8,5 max", ang='v')
    sh.dim(p(0, -(D - dw) / 2), p(0, (D - dw) / 2), -10, "⌀6,5 min", ang='v')
    # диаграмма испытаний F-H
    F1, F2, F3 = 8.0, 19.5, 25.9
    kk = q['spr_k']
    H1, H2, H3 = H0 - F1 / kk, H0 - F2 / kk, H0 - F3 / kk
    ox, oy = 130, 150
    sx, sy = 4.0, 3.0
    sh.thin([(ox, oy), (ox + 60, oy)]); sh.arrow((ox + 60, oy), (1, 0))
    sh.thin([(ox, oy), (ox, oy + 90)]); sh.arrow((ox, oy + 90), (0, 1))
    sh.text(ox + 58, oy - 6, "H, мм", h=3.0); sh.text(ox + 2, oy + 88, "F, Н", h=3.0)
    for H, Fv, nm in ((H1, F1, "1"), (H2, F2, "2"), (H3, F3, "3")):
        xx = ox + (H0 - H) * sx; yy = oy + Fv * sy
        sh.thin([(xx, oy), (xx, yy)], dashes=(3, 2)); sh.thin([(ox, yy), (xx, yy)], dashes=(3, 2))
        sh.text(ox - 2, yy - 1.5, f"F{nm}={F(Fv, 1)}", h=2.5, ha="right")
        sh.text(xx, oy - 5 - (0 if nm != "2" else 4), f"H{nm}={F(H, 1)}", h=2.5, ha="center", rot=0)
    sh.line([(ox, oy), (ox + (H0 - H3) * sx, oy + F3 * sy)], w=gost.S_MAIN)
    tech_req(sh, ["Число рабочих витков n = 5,5; полное число витков n₁ = 7.",
                  "Направление навивки - правое.",
                  "Крайние витки поджать по 0,75 витка и зашлифовать на 3/4 окружности.",
                  "Жёсткость c = " + F(kk, 2) + " Н/мм; F₃ (при соприкосновении витков) = " + F(F3, 1) + " Н.",
                  "Пружина рассчитана по ГОСТ 13765-86, класс II, разряд 1.",
                  "* Размеры для справок.", TT_GEN])
    sh.roughness(sh.W - 50, sh.H - 5 - 14, "Ra 6,3") if False else None
    sh.save(pdf)


# ============== 13. Кронштейн ==============
def dw_adapter(pdf):
    s = model.make_adapter()
    sh = Sheet("A4", name="Кронштейн", desig=DES + ".013", material=MAT_AL8, mass=mtxt(mass_of('adapter', s)),
               scale="1:1", litera="О")
    v = View(sh, s, VIEWS["top"], 1.0, (115, 205), pivot=(0, 28.5, -14))
    p = lambda x, z: v.p(x, 32.5, z)
    sh.dim(p(-50, -40), p(50, -40), 30, "100", ang='h')
    sh.dim(p(-50, -40), p(-50, 12), -37, "52", ang='v')
    sh.dim(p(-15, -35), p(15, -35), 18, "30", ang='h')
    sh.dim(p(-42, 5), p(42, 5), -14, "84", ang='h')
    sh.dim(p(-50, -40), p(-50, -35), -14, "5", ang='v', flip_arrows=True)
    sh.dim(p(-50, -35), p(-50, -25), -14, "10", ang='v', flip_arrows=True)
    sh.dim(p(-50, -40), p(-50, -30), -26, "10", ang='v')
    sh.dim(p(-50, -30), p(-50, 5), -26, "35", ang='v')
    sh.dim(p(22, 2), p(34, 2), -6, "12", ang='h')
    sh.dim(p(34, -18), p(34, 2), 6, "20", ang='v')
    sh.dim(p(-22, 2), p(22, 2), -6, "44", ang='h')
    sh.dim(p(-34, -40), p(-34, -18), -4, "22", ang='v') if False else None
    # R34 вогнутой дуги: размерная линия со стороны центра, стрелка на дуге
    cR = np.asarray(p(0, -72.45), float); aR = math.radians(-96)
    uR = np.array([math.cos(aR), math.sin(aR)])
    pR = cR + uR * 34.0; qR = pR - uR * 9.0
    sh.thin([pR, qR]); sh.arrow(pR, uR)
    twR = sh.text_width("R34", 3.5)
    sh.thin([qR, qR - (twR + 2, 0)]); sh.text(qR[0] - twR - 1, qR[1] + 0.8, "R34", h=3.5)
    sh.radius(p(-28, -15), 3.0, 135, "R3", L=6)
    for xx in (-15, 15):
        for zz in (-35, -25):
            v.cross(p(xx, zz), 5)
    for xx in (-42, 42):
        for zz in (-30, 5):
            v.cross(p(xx, zz), 3.5)
    v.cl(p(0, -48), p(0, 16), ext=0)
    sh.leader(p(15, -35) + (1.8, 1.8), p(50, -35) + (8, 4), "4 отв. М5-7Н", h=3.0)
    sh.leader(p(42, -30) + (1.1, -1.1), p(50, -30) + (8, -14), "4 отв. М3-7Н", h=3.0)
    sh.secmark(p(-58, -30), p(58, -30), "А", (0, 1))
    sa = View(sh, s, [(1, 0, 0), (0, 1, 0), (0, 0, 1)], 1.0, (115, 128), pivot=(0, 28.5, -30), section=-30.0)
    sh.text(115, 140, "А–А", h=5, ha="center")
    sh.dim(sa.p(50, 24.5, -30), sa.p(50, 32.5, -30), 8, "8", ang='v', flip_arrows=True)
    standard_req(sh, ["Радиусы скругления наружных углов R5.", "Центр дуги R34 лежит на оси симметрии в 32,45 мм за задней кромкой (ось вертикального движителя ТНПА); "
                      "дуга обеспечивает зазор 1 мм до зоны движителя.",
                      "Покрытие: Ан.Окс.нхр."])
    sh.save(pdf)


# ============== 14. Блок плавучести (групповой) ==============
def dw_foam(pdf, H1, H2, Zf):
    import balance
    W, L = balance.FOAM_W, balance.FOAM_L
    b = Part.makeBox(W, H1, L)
    b = b.makeFillet(3.0, [e for e in b.Edges if abs(abs(e.tangentAt(e.FirstParameter).y) - 1) < 1e-6])
    sh = Sheet("A4", name="Блок плавучести", desig=DES + ".014", material="Пенопласт ПВХ закрытоячеистый,\nρ = 70 кг/м³",
               mass="см. табл.", scale="1:1", litera="О")
    v = View(sh, b, VIEWS["front"], 1.0, (80, 215))
    vt = View(sh, b, VIEWS["left"], 1.0, (160, 215))
    p = v.p
    sh.dim(p(0, H1, L), p(W, H1, L), 10, "60", ang='h')
    sh.dim(p(W, 0, L), p(W, H1, L), 10, "H", ang='v')
    sh.dim(vt.p(0, H1, 0), vt.p(0, H1, L), 10, "70", ang='h')
    sh.radius(vt.p(0, H1, L), 0.1, 45, "", L=1) if False else None
    sh.text(80, 170, "R3 по вертикальным рёбрам", h=3.0, ha="center")
    # таблица исполнений
    x0, y0 = 30, 150
    cols = [("Обозначение", 50), ("H, мм", 18), ("V, см³", 20), ("Масса, кг", 22), ("Подъёмн. сила в воде, Н", 50)]
    rows = []
    for des, H in ((DES + ".014", H1), (DES + ".014-01", H2)):
        Vb = (W * H * L - 4 * (3 ** 2 - math.pi * 9 / 4) * H) * 1e-3
        rows.append((des, F(H), F(Vb, 1), F(Vb * 1e-6 * 70, 4), F((1000 - 70) * 9.81 * Vb * 1e-6, 2)))
    xx = x0
    for (c, w_) in cols:
        sh.rect(xx, y0 - 10, xx + w_, y0, w=gost.S_MAIN); sh.text_fit(xx, y0 - 10, xx + w_, y0, c, h=3.0)
        xx += w_
    for i, r in enumerate(rows):
        xx = x0
        for j, (c, w_) in enumerate(cols):
            sh.rect(xx, y0 - 10 - (i + 1) * 8, xx + w_, y0 - 10 - i * 8, w=gost.S_THIN)
            sh.text_fit(xx, y0 - 10 - (i + 1) * 8, xx + w_, y0 - 10 - i * 8, r[j], h=3.5)
            xx += w_
    tech_req(sh, ["Изготавливать фрезерованием из плиты пенопласта; кромки скруглить R3.",
                  "Покрытие: два слоя эпоксидного лака (защита от водонасыщения).",
                  f"Установка - по монтажному чертежу {DES}.000 МЧ (центр блоков Z = {F(Zf, 0)} мм от центра величины B).",
                  "Допуск на размер H ±0,5 мм; после изготовления блоки взвесить, при отклонении массы более 2 г - подогнать по H."])
    sh.save(pdf)
