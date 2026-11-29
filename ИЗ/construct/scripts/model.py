# -*- coding: utf-8 -*-
"""Параметрическая модель универсального адаптивного захвата для ТНПА.
Локальная СК захвата: x - вдоль ходового винта (поперёк ТНПА), y - вверх, z - вперёд (в нос).
Начало координат - на оси ходового винта, посередине между губками.
"""
import math
import FreeCAD as App
import Part

V = App.Vector
ROOT = "/home/semen_baki/NTO/ИЗ/construct"

# ---------------- основные параметры ----------------
P = dict(
    # губка
    jaw_carr_x=26.0, jaw_carr_y=18.5, jaw_carr_z=9.0,
    jaw_fing_x=14.0, jaw_fing_z=17.0, y_tip=-84.5,
    win_x0=3.0, win_x1=22.4, win_y=5.3,
    rod_y=12.0, rod_d=6.0, rod_bore=6.3, scr_hole=7.0,
    # профиль губок
    fun_r=10.2, fun_ch=3.0, fun_len=37.0, plug_off=5.1,         # воронка под порт D20
    plugv_depth=3.56, plugv_v0=36.0, plugv_v1=57.0,             # призма под корпус D15
    cylv_depth=10.0, cylv_vc=25.0,                              # призма 120 под цилиндр D40-50
    slot_v0=2.0, slot_v1=7.5, slot_depth=3.0,                   # паз под пластину 3-5 мм
    # пружина
    spr_d=1.0, spr_D=7.5, spr_n=5.5, spr_n1=7.0, spr_H0=13.5, spr_k=3.70,
    # гайка
    nut_len=8.0, nut_s=10.0,
    # корпус
    plate_x0=56.0, plate_x1=62.0, plate_y0=-20.0, plate_y1=19.5, plate_z0=-37.0, plate_z1=12.0,
    base_t=5.0, adapt_t=8.0,
    motor_z=-23.0,
    # передача
    m=1.0, z1=16, z2=30, gear_w=6.0, gear_x0=62.5,
    # положение на ТНПА
    rov_offset=(0.0, -102.5, 70.0),
)
XF_MIN, XF_MAX = 1.5, 28.0       # положение плоскости губки (полузазор)
XF_PLUG = P['plug_off']          # губки на корпусе штекера D15


# ---------------- примитивы ----------------
def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cylx(r, x0, x1, y=0.0, z=0.0):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def cyly(r, y0, y1, x=0.0, z=0.0):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def cylz(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def rbox(x0, x1, y0, y1, z0, z1, r, axis='y'):
    b = box(x0, x1, y0, y1, z0, z1)
    i = 'xyz'.index(axis)
    edges = [e for e in b.Edges if abs(abs(e.tangentAt(e.FirstParameter)[i]) - 1) < 1e-6]
    return b.makeFillet(r, edges)


def prism_z(pts, z0, z1):
    w = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    return Part.Face(w).extrude(V(0, 0, z1 - z0))


def prism_y(pts, y0, y1):
    w = Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])
    return Part.Face(w).extrude(V(0, y1 - y0, 0))


def prism_x(pts, x0, x1):
    w = Part.makePolygon([V(x0, y, z) for y, z in pts] + [V(x0, pts[0][0], pts[0][1])])
    return Part.Face(w).extrude(V(x1 - x0, 0, 0))


def csk_hole(p, d, D, depth, n):
    """Отверстие под потайную головку: p - точка на поверхности, n - направление внутрь."""
    n = V(n).normalize()
    k = (D - d) / 2.0
    cone = Part.makeCone(D / 2.0 + 0.3, d / 2.0, k + 0.3, p - n * 0.3, n)
    cyl = Part.makeCylinder(d / 2.0, depth + 0.6, p - n * 0.3, n)
    return cone.fuse(cyl)


def csk_screw(p, d, dk, L, n):
    n = V(n).normalize()
    k = (dk - d) / 2.0
    head = Part.makeCone(dk / 2.0, d / 2.0, k, p, n)
    sh = Part.makeCylinder(d / 2.0, L - k, p + n * k, n)
    s = head.fuse(sh)
    # шлиц/шестигранник условно
    return s.removeSplitter()


def soc_screw(p, d, dk, k, L, n):
    """Винт с цилиндрической головкой ISO 4762: p - опорная плоскость головки, n - направление стержня."""
    n = V(n).normalize()
    head = Part.makeCylinder(dk / 2.0, k, p - n * k, n)
    hexd = 4.0 if d >= 5 else 2.5
    hexs = Part.makeCylinder(hexd / 2.0 / math.cos(math.pi / 6), k * 0.6, p - n * k, n)
    head = head.cut(hexs)
    sh = Part.makeCylinder(d / 2.0, L, p, n)
    return head.fuse(sh)


def ring_x(r_out, r_in, x0, x1, y=0.0, z=0.0):
    return cylx(r_out, x0, x1, y, z).cut(cylx(r_in, x0 - 1, x1 + 1, y, z))


# ---------------- зубчатое колесо (эвольвента) ----------------
def gear_profile_pts(m, z, backlash=0.06, npt=10):
    alpha = math.radians(20)
    rp = m * z / 2.0
    ra = rp + m
    rf = rp - 1.25 * m
    rb = rp * math.cos(alpha)
    inv = lambda a: math.tan(a) - a
    half = math.pi / (2 * z) - backlash / (2 * rp)
    r_start = max(rb, rf)
    teeth = []
    for k in range(z):
        c = 2 * math.pi * k / z
        low, up = [], []
        for i in range(npt + 1):
            r = r_start + (ra - r_start) * i / npt
            ar = math.acos(min(1.0, rb / r))
            phi = half + inv(alpha) - inv(ar)
            low.append((r, c - phi))
            up.append((r, c + phi))
        teeth.append((low, up))
    return teeth, rf, ra


def gear_solid(m, z, width, phase_deg, x0, cy, cz):
    """Колесо с осью вдоль x; phase - угол оси первого зуба в плоскости (y,z) от +y к +z."""
    teeth, rf, ra = gear_profile_pts(m, z)
    ph = math.radians(phase_deg)
    P2 = lambda r, a: V(x0, cy + r * math.cos(a + ph), cz + r * math.sin(a + ph))
    edges = []
    for k, (low, up) in enumerate(teeth):
        # корневая радиальная линия
        a_low0 = low[0][1]
        if rf < low[0][0] - 1e-6:
            edges.append(Part.LineSegment(P2(rf, a_low0), P2(low[0][0], a_low0)).toShape())
        bs = Part.BSplineCurve(); bs.interpolate([P2(r, a) for r, a in low]); edges.append(bs.toShape())
        am = (low[-1][1] + up[-1][1]) / 2
        edges.append(Part.Arc(P2(ra, low[-1][1]), P2(ra, am), P2(ra, up[-1][1])).toShape())
        bs = Part.BSplineCurve(); bs.interpolate([P2(r, a) for r, a in reversed(up)]); edges.append(bs.toShape())
        a_up0 = up[0][1]
        if rf < up[0][0] - 1e-6:
            edges.append(Part.LineSegment(P2(up[0][0], a_up0), P2(rf, a_up0)).toShape())
        nlow = teeth[(k + 1) % z][0][0][1] + (2 * math.pi if k == z - 1 else 0)
        edges.append(Part.Arc(P2(rf, a_up0), P2(rf, (a_up0 + nlow) / 2), P2(rf, nlow)).toShape())
    w = Part.Wire(Part.__sortEdges__(edges))
    f = Part.Face(w)
    return f.extrude(V(width, 0, 0))


# ---------------- пружина ----------------
def spring_solid(L, x0, d=None, D=None, n1=None):
    d = d or P['spr_d']; D = D or P['spr_D']; n1 = n1 or P['spr_n1']
    pitch = (L - d) / (n1 - 1.0) if n1 > 1 else L
    # винтовая линия вдоль z, затем поворот на x
    h = pitch * (n1 + 0.5)
    helix = Part.makeHelix(pitch, h, D / 2.0)
    helix.translate(V(0, 0, -pitch * 0.75 + d / 2))
    prof = Part.Wire(Part.makeCircle(d / 2.0, helix.Edges[0].valueAt(helix.Edges[0].FirstParameter),
                                     helix.Edges[0].tangentAt(helix.Edges[0].FirstParameter)))
    ps = Part.BRepOffsetAPI.MakePipeShell(Part.Wire(helix))
    ps.setFrenetMode(True)
    ps.add(prof)
    ps.build(); ps.makeSolid()
    s = ps.shape()
    s = s.common(Part.makeBox(D + 4, D + 4, L, V(-D / 2 - 2, -D / 2 - 2, 0)))
    s.rotate(V(0, 0, 0), V(0, 1, 0), 90)   # z -> x
    s.translate(V(x0, 0, 0))
    return s


# ---------------- детали ----------------
def make_jaw_right():
    """Губка (с кареткой) с плоскостью рабочей грани x=0, тело в сторону +x."""
    q = P
    cx, cy, cz = q['jaw_carr_x'], q['jaw_carr_y'], q['jaw_carr_z']
    fx, fz, yt = q['jaw_fing_x'], q['jaw_fing_z'], q['y_tip']
    carr = box(0, cx, -cy, cy, -cz, cz)
    fing = box(0, fx, yt, -cy + 0.01, -fz, fz)
    # косынка между кареткой и пальцем (усиление)
    gus = prism_z([(fx - 0.01, -cy + 0.01), (cx, -cy + 0.01), (fx - 0.01, -cy - (cx - fx))], -cz, cz)
    j = carr.fuse(fing).fuse(gus).removeSplitter()
    # направляющие, винт, окно под гайку и пружину
    for yy in (q['rod_y'], -q['rod_y']):
        j = j.cut(cylx(q['rod_bore'] / 2, -1, cx + 1, yy, 0))
    j = j.cut(cylx(q['scr_hole'] / 2, -1, cx + 1, 0, 0))
    j = j.cut(box(q['win_x0'], q['win_x1'], -q['win_y'], q['win_y'], -cz - 1, cz + 1))
    # --- профиль рабочей грани ---
    off = q['plug_off']
    # воронка (полуотверстие D20.4) + заходная фаска
    fun = cyly(q['fun_r'], yt - 1, yt + q['fun_len'], -off, 0)
    fun = fun.fuse(Part.makeCone(q['fun_r'] + q['fun_ch'] + 0.3, q['fun_r'], q['fun_ch'] + 0.3,
                                 V(-off, yt - 0.3, 0), V(0, 1, 0)))
    j = j.cut(fun)
    # призма 120 град под корпус штекера D15 (вертикальная)
    h = q['plugv_depth']; w0 = h / math.tan(math.radians(30)); e = 2.0
    pv = prism_y([(-e, -(w0 + e / math.tan(math.radians(30)))), (h, 0.0), (-e, w0 + e / math.tan(math.radians(30)))],
                 yt + q['plugv_v0'], yt + q['plugv_v1'])
    j = j.cut(pv)
    # призма 120 град под цилиндр D40-50 (горизонтальная, вдоль z)
    h = q['cylv_depth']; w0 = h / math.tan(math.radians(30)); yc = yt + q['cylv_vc']
    cv = prism_z([(-e, yc - (w0 + e / math.tan(math.radians(30)))), (h, yc), (-e, yc + w0 + e / math.tan(math.radians(30)))],
                 -fz - 1, fz + 1)
    j = j.cut(cv)
    # паз под кромку пластины (подхват снизу)
    j = j.cut(box(-1, q['slot_depth'], yt + q['slot_v0'], yt + q['slot_v1'], -fz - 1, fz + 1))
    # клин на кончике губки
    j = j.cut(prism_z([(-1, yt - 1), (2.5, yt - 1), (-1, yt + 2.5)], -fz - 1, fz + 1))
    # фаски по наружным кромкам кончика
    j = j.cut(prism_z([(fx - 3, yt - 1), (fx + 1, yt - 1), (fx + 1, yt + 3)], -fz - 1, fz + 1))
    return j.removeSplitter()


def make_nut(x0, left=False):
    s = P['nut_s'] / 2
    n = box(x0, x0 + P['nut_len'], -s, s, -s, s)
    n = n.makeChamfer(0.5, [e for e in n.Edges if abs(e.tangentAt(e.FirstParameter).x) < 0.5])
    n = n.cut(cylx(3.0, x0 - 1, x0 + P['nut_len'] + 1))
    return n


def make_end_plate(right=True):
    q = P
    sgn = 1 if right else -1
    x0, x1 = q['plate_x0'], q['plate_x1']
    pl = box(x0, x1, q['plate_y0'], q['plate_y1'], q['plate_z0'], q['plate_z1'])
    edges = [e for e in pl.Edges if abs(abs(e.tangentAt(e.FirstParameter).x) - 1) < 1e-6 and
             abs(e.BoundBox.YMin - q['plate_y0']) < 1e-6]
    pl = pl.makeFillet(5.0, edges)
    pl = pl.cut(cylx(4.0, x0 - 1, x1 + 1))                      # под втулку D8
    for yy in (q['rod_y'], -q['rod_y']):
        pl = pl.cut(csk_hole(V(x1, yy, 0), 3.4, 6.72, x1 - x0, V(-1, 0, 0)))
    for zz in (-28.0, 6.0):                                     # резьба М3 под основание
        pl = pl.cut(cyly(1.5, q['plate_y1'] - 8, q['plate_y1'] + 1, (x0 + x1) / 2, zz))
    if right:
        mz = q['motor_z']
        pl = pl.cut(cylx(3.15, x0 - 1, x1 + 1, 0, mz))          # D6.3 - удерживает сальник
        for a in (45, 135, 225, 315):
            yy = 7.75 * math.cos(math.radians(a)); zz = mz + 7.75 * math.sin(math.radians(a))
            pl = pl.cut(csk_hole(V(x1, yy, zz), 2.2, 3.8, x1 - x0, V(-1, 0, 0)))
    if not right:
        pl = pl.mirror(V(0, 0, 0), V(1, 0, 0))
    return pl


def make_base():
    q = P
    y0 = q['plate_y1']; y1 = y0 + q['base_t']
    b = box(-q['plate_x1'], q['plate_x1'], y0, y1, q['plate_z0'], q['plate_z1'])
    edges = [e for e in b.Edges if abs(abs(e.tangentAt(e.FirstParameter).y) - 1) < 1e-6]
    b = b.makeFillet(4.0, edges)
    for xx in (-59.0, 59.0):
        for zz in (-28.0, 6.0):
            b = b.cut(csk_hole(V(xx, y1, zz), 3.4, 6.72, q['base_t'], V(0, -1, 0)))
    for xx in (-42.0, 42.0):
        for zz in (-30.0, 5.0):
            b = b.cut(csk_hole(V(xx, y0, zz), 3.4, 6.72, q['base_t'], V(0, 1, 0)))
    # облегчающее окно (не пересекается с крепежом)
    b = b.cut(rbox(-30, 30, y0 - 1, y1 + 1, -22, -8, 4.0))
    return b


def make_adapter():
    q = P
    y0 = q['plate_y1'] + q['base_t']; y1 = y0 + q['adapt_t']
    a = box(-50, 50, y0, y1, -40, 12)
    edges = [e for e in a.Edges if abs(abs(e.tangentAt(e.FirstParameter).y) - 1) < 1e-6]
    a = a.makeFillet(5.0, edges)
    for xx in (-15.0, 15.0):
        for zz in (-35.0, -25.0):
            a = a.cut(cyly(2.5, y0 - 1, y1 + 1, xx, zz))      # резьба М5
    for xx in (-42.0, 42.0):
        for zz in (-30.0, 5.0):
            a = a.cut(cyly(1.5, y0 - 1, y1 + 1, xx, zz))      # резьба М3
    # вырез по зоне вертикального движителя (ось X=-0.3, Z=-2.45 в СК ТНПА), зазор 1 мм
    zc = -2.45 - P['rov_offset'][2]
    a = a.cut(cyly(34.0, y0 - 1, y1 + 1, 0.0, zc))
    # облегчающие окна
    for xx0, xx1 in ((-34, -22), (22, 34)):
        a = a.cut(rbox(xx0, xx1, y0 - 1, y1 + 1, -18, 2, 3.0))
    return a


def make_screw():
    s = cylx(2.5, -64.0, -55.0)
    s = s.fuse(cylx(3.0, -55.0, -1.0)).fuse(cylx(2.25, -1.0, 1.0)).fuse(cylx(3.0, 1.0, 55.0)).fuse(cylx(2.5, 55.0, 69.0))
    s = s.removeSplitter()
    s = s.cut(ring_x(3.0, 2.0, -62.8, -62.1))                   # канавка под шайбу DIN 6799
    s = s.cut(box(62.0, 70, 2.0, 3, -3, 3))                      # лыска под установочный винт
    # фаски
    s = s.cut(ring_x(4, 3.0, 54.5, 55.0)) if False else s
    return s


def make_rod(yy):
    r = cylx(3.0, -56.0, 56.0, yy, 0)
    r = r.cut(cylx(1.5, -57, -48, yy, 0)).cut(cylx(1.5, 48, 57, yy, 0))
    return r


def make_bushing(right=True):
    b = cylx(5.5, 55.0, 56.0).fuse(cylx(4.0, 56.0, 62.0)).removeSplitter()
    b = b.cut(cylx(2.65, 50, 70))
    if not right:
        b = b.mirror(V(0, 0, 0), V(1, 0, 0))
    return b


def make_gear2(angle=0.0):
    q = P
    g = gear_solid(q['m'], q['z2'], q['gear_w'], -90.0 + angle, q['gear_x0'], 0, 0)
    g = g.cut(cylx(2.5, 60, 70).cut(box(60, 70, 2.0, 3, -3, 3)) if False else
              cylx(2.5, 60, 70).common(box(60, 70, -3, 2.0, -3, 3)))
    g = g.cut(cyly(1.5, 1.9, 20, q['gear_x0'] + q['gear_w'] / 2, 0))   # резьба М3
    hub = None
    g.rotate(V(0, 0, 0), V(1, 0, 0), 0)
    if angle:
        pass
    return g


def make_gear1():
    q = P
    mz = q['motor_z']
    g = gear_solid(q['m'], q['z1'], q['gear_w'], 90.0 + 360.0 / q['z1'] / 2, q['gear_x0'], 0, mz)
    g = g.cut(cylx(3.0, 60, 70, 0, mz).common(box(60, 70, -4, 1.0, mz - 4, mz + 4)))
    g = g.cut(cyly(1.5, 0.9, 12, q['gear_x0'] + q['gear_w'] / 2, mz))
    return g


def make_motor():
    mz = P['motor_z']
    m = cylx(12.5, 35.0, 56.0, 0, mz).fuse(cylx(11.0, 25.0, 35.0, 0, mz)).fuse(cylx(12.5, -1.0, 25.0, 0, mz))
    m = m.removeSplitter()
    for a in (45, 135, 225, 315):
        yy = 7.75 * math.cos(math.radians(a)); zz = mz + 7.75 * math.sin(math.radians(a))
        m = m.cut(cylx(1.0, 52.0, 57.0, yy, zz))
    sh = cylx(3.0, 56.0, 69.0, 0, mz).cut(box(62.0, 70, 1.0, 4, mz - 4, mz + 4))
    cab = cylx(2.25, -11.0, -1.0, 0, mz)
    return m.fuse(sh).fuse(cab).removeSplitter()


# ---------------- стандартные изделия ----------------
def fasteners(xf=XF_MAX):
    q = P
    F = []
    y_b1 = q['plate_y1'] + q['base_t']
    for xx in (-59.0, 59.0):
        for zz in (-28.0, 6.0):
            F.append(("Винт ISO 10642 M3x10", csk_screw(V(xx, y_b1, zz), 3.0, 6.72, 10.0, V(0, -1, 0)), "scr_base"))
    for xx in (-42.0, 42.0):
        for zz in (-30.0, 5.0):
            F.append(("Винт ISO 10642 M3x8", csk_screw(V(xx, q['plate_y1'], zz), 3.0, 6.72, 8.0, V(0, 1, 0)), "scr_adapt"))
    for sx in (-1, 1):
        for yy in (q['rod_y'], -q['rod_y']):
            F.append(("Винт ISO 10642 M3x12", csk_screw(V(sx * q['plate_x1'], yy, 0), 3.0, 6.72, 12.0, V(-sx, 0, 0)), "scr_rod"))
    mz = q['motor_z']
    for a in (45, 135, 225, 315):
        yy = 7.75 * math.cos(math.radians(a)); zz = mz + 7.75 * math.sin(math.radians(a))
        F.append(("Винт ISO 7046 M2x10", csk_screw(V(q['plate_x1'], yy, zz), 2.0, 3.8, 10.0, V(-1, 0, 0)), "scr_motor"))
    # установочные винты
    xg = q['gear_x0'] + q['gear_w'] / 2
    F.append(("Винт ISO 4026 M3x10", cyly(1.5, 2.0, 12.0, xg, 0), "set_z2"))
    F.append(("Винт ISO 4026 M3x4", cyly(1.5, 1.0, 5.0, xg, mz), "set_z1"))
    # стопорная шайба DIN 6799
    F.append(("Шайба DIN 6799-4", ring_x(4.5, 2.0, -62.7, -62.1), "eclip"))
    # крепление к раме ТНПА: М5 + шайбы (головки сверху нижней пластины ТНПА)
    y_a1 = y_b1 + q['adapt_t']           # = низ пластины ТНПА (-70 в СК ТНПА)
    y_top = y_a1 + 8.0                    # верх пластины ТНПА
    for xx in (-15.0, 15.0):
        for zz in (-35.0, -25.0):
            F.append(("Шайба ISO 7089 5", cyly(5.0, y_top, y_top + 1.0, xx, zz).cut(cyly(2.65, y_top - 1, y_top + 2, xx, zz)), "wash_m5"))
            F.append(("Винт ISO 4762 M5x16", soc_screw(V(xx, y_top + 1.0, zz), 5.0, 8.5, 5.0, 16.0, V(0, -1, 0)), "scr_m5"))
    return F


# ---------------- сборка ----------------
COL = {
    'base': (0.75, 0.75, 0.80), 'plate_r': (0.55, 0.60, 0.70), 'plate_l': (0.62, 0.66, 0.74),
    'jaw_r': (0.95, 0.55, 0.10), 'jaw_l': (0.95, 0.55, 0.10), 'screw': (0.55, 0.55, 0.50),
    'nut_r': (0.85, 0.70, 0.25), 'nut_l': (0.80, 0.62, 0.15), 'spring_r': (0.20, 0.70, 0.20), 'spring_l': (0.20, 0.70, 0.20),
    'rod_u': (0.85, 0.85, 0.88), 'rod_d': (0.85, 0.85, 0.88), 'bush_r': (0.70, 0.45, 0.20), 'bush_l': (0.70, 0.45, 0.20),
    'gear2': (0.90, 0.80, 0.30), 'gear1': (0.85, 0.30, 0.30), 'motor': (0.12, 0.12, 0.12), 'adapter': (0.35, 0.45, 0.80),
}


def build(xf=XF_MAX, comp=0.0, comp_l=None, screw_angle=0.0):
    """Возвращает список (key, shape) деталей захвата в локальной СК.
    xf - полузазор между рабочими гранями губок, comp - сжатие компенсатора (мм)."""
    q = P
    comp_l = comp if comp_l is None else comp_l
    parts = []
    jr = make_jaw_right()
    jl = jr.copy(); jl.rotate(V(0, 0, 0), V(0, 1, 0), 180)
    jr.translate(V(xf, 0, 0)); jl.translate(V(-xf, 0, 0))
    parts += [('jaw_r', jr), ('jaw_l', jl)]
    nx = xf + q['win_x1'] - q['nut_len'] - comp
    nr = make_nut(nx)
    nl = make_nut(nx).mirror(V(0, 0, 0), V(1, 0, 0))
    nxl = xf + q['win_x1'] - q['nut_len'] - comp_l
    nl = make_nut(nxl).mirror(V(0, 0, 0), V(1, 0, 0))
    parts += [('nut_r', nr), ('nut_l', nl)]
    sr = spring_solid(nx - (xf + q['win_x0']), xf + q['win_x0'])
    sl = spring_solid(nxl - (xf + q['win_x0']), xf + q['win_x0']).mirror(V(0, 0, 0), V(1, 0, 0))
    parts += [('spring_r', sr), ('spring_l', sl)]
    parts += [('screw', make_screw()), ('rod_u', make_rod(q['rod_y'])), ('rod_d', make_rod(-q['rod_y']))]
    parts += [('bush_r', make_bushing(True)), ('bush_l', make_bushing(False))]
    parts += [('plate_r', make_end_plate(True)), ('plate_l', make_end_plate(False))]
    parts += [('base', make_base()), ('adapter', make_adapter())]
    parts += [('gear2', make_gear2()), ('gear1', make_gear1()), ('motor', make_motor())]
    return parts


def to_rov(shape):
    s = shape.copy()
    s.translate(V(*P['rov_offset']))
    return s


# ---------------- объекты захвата и ответный порт ----------------
def connector(load=True):
    import Import
    doc = App.newDocument("conn_tmp")
    Import.insert(ROOT + "/input/Коннектор.STEP", doc.Name)
    s = [o for o in doc.Objects if o.TypeId == 'Part::Feature'][0].Shape.copy()
    App.closeDocument(doc.Name)
    return s


def place_connector(s, dy=0.0):
    """Ось коннектора (Z) -> -y захвата, кабель (Y) -> +z. Кончик вставки на 6 мм выше кончиков губок."""
    s = s.copy()
    m = App.Matrix(1, 0, 0, 0,
                   0, 0, -1, P['y_tip'] + 56.0 + dy,
                   0, 1, 0, 0)
    return s.transformGeometry(m) if False else _tr(s, m)


def _tr(s, m):
    s2 = s.copy(); s2.transformShape(m, False, False); return s2


def port_station(top_v=36.4):
    """Ответный порт донной станции: наружный D20, внутренний D15 с фаской 1х45, на плите-основании."""
    yt = P['y_tip'] + top_v
    tube = cyly(10.0, yt - 40.0, yt, 0, 0)
    bore = cyly(7.6, yt - 32.0, yt + 1, 0, 0)
    ch = Part.makeCone(8.6 + 0.01, 7.6, 1.0, V(0, yt, 0), V(0, -1, 0))
    tube = tube.cut(bore).cut(ch)
    base = cyly(30.0, yt - 46.0, yt - 40.0, 0, 0)
    return tube.fuse(base).removeSplitter()


def plate_obj(th=4.0):
    yt = P['y_tip']
    return box(-20, 20, yt + 2.5, yt + 2.5 + th, -20, 20)


def cyl_obj(D):
    return cylz(D / 2.0, -40, 40, 0, P['y_tip'] + P['cylv_vc'])


def xf_for_cyl(D):
    return D / 2.0 / math.cos(math.radians(30)) - P['cylv_depth']


XF_PLATE = 20.0 - P['slot_depth']


# ---------------- спецификация / материалы ----------------
# key: (поз., обозначение, наименование, материал, плотность кг/м3)
DES = "АЗ.01.00"
PARTS_INFO = {
    'base':    (1, DES + ".001", "Основание", "Д16Т ГОСТ 4784-2019", 2780),
    'plate_r': (2, DES + ".002", "Щека правая", "Д16Т ГОСТ 4784-2019", 2780),
    'plate_l': (3, DES + ".003", "Щека левая", "Д16Т ГОСТ 4784-2019", 2780),
    'jaw_r':   (4, DES + ".004", "Губка", "Капролон ПА6 ТУ 2224-036-00203803-2012", 1150),
    'jaw_l':   (4, DES + ".004", "Губка", "Капролон ПА6 ТУ 2224-036-00203803-2012", 1150),
    'screw':   (5, DES + ".005", "Винт ходовой", "Сталь 12Х18Н10Т ГОСТ 5632-2014", 7900),
    'nut_r':   (6, DES + ".006", "Гайка ходовая", "Латунь ЛС59-1 ГОСТ 15527-2004", 8500),
    'nut_l':   (7, DES + ".007", "Гайка ходовая левая", "Латунь ЛС59-1 ГОСТ 15527-2004", 8500),
    'rod_u':   (8, DES + ".008", "Ось направляющая", "Сталь 12Х18Н10Т ГОСТ 5632-2014", 7900),
    'rod_d':   (8, DES + ".008", "Ось направляющая", "Сталь 12Х18Н10Т ГОСТ 5632-2014", 7900),
    'bush_r':  (9, DES + ".009", "Втулка", "Бронза БрО5Ц5С5 ГОСТ 613-79", 8800),
    'bush_l':  (9, DES + ".009", "Втулка", "Бронза БрО5Ц5С5 ГОСТ 613-79", 8800),
    'gear2':   (10, DES + ".010", "Колесо зубчатое", "Латунь ЛС59-1 ГОСТ 15527-2004", 8500),
    'gear1':   (11, DES + ".011", "Шестерня", "Латунь ЛС59-1 ГОСТ 15527-2004", 8500),
    'spring_r': (12, DES + ".012", "Пружина", "Проволока 1,0-12Х18Н10Т ГОСТ 18143-72", 7900),
    'spring_l': (12, DES + ".012", "Пружина", "Проволока 1,0-12Х18Н10Т ГОСТ 18143-72", 7900),
    'adapter': (13, DES + ".013", "Кронштейн", "Д16Т ГОСТ 4784-2019", 2780),
    'motor':   (14, "", "Мотор-редуктор MUR Motor", "покупное", None),
}
MOTOR_MASS = 0.050
FASTENER_DENS = 7900
