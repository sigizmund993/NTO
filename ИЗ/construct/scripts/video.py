# -*- coding: utf-8 -*-
"""Демонстрационное видео 1280x720, 25 к/с (VTK offscreen -> ffmpeg)."""
import sys, math, subprocess
sys.path.insert(0, '/home/semen_baki/NTO/ИЗ/construct/scripts')
import numpy as np
import vtk
import FreeCAD as App
import Part
import model, render, frame

V = App.Vector
OUT = globals().get('OUT', "/home/semen_baki/NTO/ИЗ/construct/out/demo.mp4")
IMG = "/home/semen_baki/NTO/ИЗ/construct/out/img/"
FPS = 25
W, H = 1280, 720
q = model.P
YT = q['y_tip']


def T(dx=0, dy=0, dz=0):
    M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M


def Rx(a, cy=0, cz=0):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4); M[1, 1] = c; M[1, 2] = -s; M[2, 1] = s; M[2, 2] = c
    return T(0, cy, cz) @ M @ T(0, -cy, -cz)


def Sx(k):
    M = np.eye(4); M[0, 0] = k; return M


sc = render.Scene(W, H)
pd = render.shape_to_polydata
# --- детали захвата в "нулевом" положении ---
jr = model.make_jaw_right()
jl = jr.copy(); jl.rotate(V(0, 0, 0), V(0, 1, 0), 180)
L0 = q['win_x1'] - q['nut_len'] - q['win_x0']           # 11.4
static = {k: s for k, s in model.build(xf=model.XF_MAX) if k in ('screw', 'rod_u', 'rod_d', 'bush_r', 'bush_l', 'plate_r',
                                                               'plate_l', 'base', 'adapter', 'gear2', 'gear1', 'motor')}
COL = model.COL
actors = {}


def add(key, shape, col, op=1.0, tol=0.05):
    a = sc.add(key, pd(shape, tol), col, opacity=op)
    actors[key] = a
    return a


add('jaw_r', jr, COL['jaw_r']); add('jaw_l', jl, COL['jaw_l'])
add('nut_r', model.make_nut(0.0), COL['nut_r'])
add('nut_l', model.make_nut(0.0).mirror(V(0, 0, 0), V(1, 0, 0)), COL['nut_l'])
add('spring_r', model.spring_solid(L0, 0.0), COL['spring_r'])
add('spring_l', model.spring_solid(L0, 0.0).mirror(V(0, 0, 0), V(1, 0, 0)), COL['spring_l'])
for k, s in static.items():
    add(k, s, COL[k])
fas = model.fasteners()
for i, (n, s, k) in enumerate(fas):
    if k in ('scr_m5', 'wash_m5'):
        continue
    add('f%d' % i, s, (0.3, 0.3, 0.33))
GRIP = list(actors.keys())
# объекты
plate = model.plate_obj(); add('plate', plate, (0.55, 0.62, 0.70))
stones = Part.makeSphere(1.5, V(-12, YT + 1.0, 0)).fuse(Part.makeSphere(1.5, V(12, YT + 1.0, 8))).fuse(Part.makeSphere(1.5, V(0, YT + 1.0, -14)))
add('stones', stones, (0.45, 0.42, 0.38))
cyl = model.cyl_obj(50); add('cyl', cyl, (0.85, 0.75, 0.20))
conn = model.place_connector(model.connector()); add('conn', conn, (0.90, 0.88, 0.80))
port = model.port_station(); add('port', port, (0.25, 0.45, 0.65))
ground = Part.makeBox(400, 4, 300, V(-200, YT - 4.5, -150))
add('ground', ground, (0.76, 0.70, 0.55), tol=1.0)
# рама для обзора
fr = frame.load_frame()
FR = []
for k, (kind, nm, s) in fr.items():
    col = {"sheet": (0.60, 0.78, 0.95), "foam": (0.95, 0.92, 0.45), "zone": (0.85, 0.20, 0.20)}[kind]
    add('fr_' + k, s, col, op=0.3 if kind == 'zone' else 1.0, tol=0.5); FR.append('fr_' + k)
import balance
bal = balance.compute()
for i, (sx, H_) in enumerate(((1, round(bal['H1'])), (-1, round(bal['H2'])))):
    b = Part.makeBox(balance.FOAM_W, H_, balance.FOAM_L, V(sx * balance.FOAM_X - 30, balance.FOAM_Y0, bal['Zf'] - 35))
    add('foam%d' % i, b, (0.45, 0.85, 0.45), tol=0.5); FR.append('foam%d' % i)

# плоскость сечения для сцены стыковки
clip = vtk.vtkPlane(); clip.SetOrigin(0, 0, 0.01); clip.SetNormal(0, 0, -1)
CLIPPED = ['jaw_r', 'jaw_l', 'conn', 'port']


_bf = {}
def set_clip(on):
    for k in CLIPPED:
        m = actors[k].GetMapper()
        m.RemoveAllClippingPlanes()
        if on:
            m.AddClippingPlane(clip)
            if k not in _bf:
                bp = vtk.vtkProperty(); c = actors[k].GetProperty().GetColor()
                bp.SetColor(c[0] * 0.45, c[1] * 0.45, c[2] * 0.45); bp.SetAmbient(0.6); bp.SetDiffuse(0.3)
                _bf[k] = bp
            actors[k].SetBackfaceProperty(_bf[k])


def vis(keys_on):
    for k, a in actors.items():
        a.SetVisibility(1 if k in keys_on else 0)


def apply_state(st):
    """st: xf, comp, grp (4x4 для всего захвата), obj (имя объекта), objM, theta0"""
    xf, comp = st['xf'], st['comp']
    G = st['grp']
    nx = xf + q['win_x1'] - q['nut_len'] - comp
    sc.set_matrix('jaw_r', G @ T(xf)); sc.set_matrix('jaw_l', G @ T(-xf))
    sc.set_matrix('nut_r', G @ T(nx)); sc.set_matrix('nut_l', G @ T(-nx))
    Ls = nx - (xf + q['win_x0'])
    sc.set_matrix('spring_r', G @ T(xf + q['win_x0']) @ Sx(Ls / L0))
    sc.set_matrix('spring_l', G @ T(-(xf + q['win_x0'])) @ Sx(Ls / L0))
    th = 2 * math.pi * (nx - 50.4)            # угол винта, рад (шаг 1 мм)
    i = q['z2'] / q['z1']
    for k in static:
        if k == 'screw' or k == 'gear2':
            sc.set_matrix(k, G @ Rx(th))
        elif k == 'gear1':
            sc.set_matrix(k, G @ Rx(-th * i, 0, q['motor_z']))
        else:
            sc.set_matrix(k, G)
    for kk in actors:
        if kk.startswith('f') and kk[1:].isdigit():
            sc.set_matrix(kk, G)
    for o in ('plate', 'cyl', 'conn', 'stones', 'port', 'ground'):
        sc.set_matrix(o, st.get('M_' + o, np.eye(4)))


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * ease(t)


# --------- сценарий: список сегментов (длительность, функция t->state, caption, visible, camera, clip) ----------
XO, XC = model.XF_MAX, model.XF_MIN
XP = model.XF_PLATE; XCY = model.xf_for_cyl(50); XPL = model.XF_PLUG
ROV = T(*q['rov_offset'])
segs = []


def S(dur, f, cap, keys, cam, clipon=False):
    segs.append((dur, f, cap, keys, cam, clipon))


base_keys = GRIP
CAM_CLOSE = ((170, 40, 260), (0, -35, 0))
CAM_LOW = ((150, -10, 230), (0, -55, 0))
CAM_SEC = ((0, -35, 330), (0, -38, 0))

# 0. обзор ТНПА
def f0(t):
    return dict(xf=XO, comp=0, grp=ROV)
def cam0(t):
    a = math.radians(-35 + 70 * t)
    r = 620
    return ((r * math.sin(a), 230, r * math.cos(a) + 60), (0, -20, 40))
S(5.0, f0, "Модуль адаптивного захвата на ТНПА (рама и зоны ограничения)", base_keys + FR, cam0)
# 1. полный цикл: открыто -> закрыто -> открыто
def f1(t):
    if t < 0.15: x = XO
    elif t < 0.5: x = lerp(XO, XC, (t - 0.15) / 0.35)
    elif t < 0.6: x = XC
    else: x = lerp(XC, XO, (t - 0.6) / 0.35)
    return dict(xf=x, comp=0, grp=np.eye(4))
S(7.0, f1, "Рабочий цикл: раскрыто (56 мм) - смыкание - раскрытие. Винт М6/М6LH, z1/z2 = 16/30", base_keys, lambda t: CAM_CLOSE)
# 2. пластина
def f2(t):
    G = np.eye(4); x = XO; c = 0.0; lift = 0.0
    if t < 0.25: G = T(0, lerp(45, 0, t / 0.25))
    elif t < 0.55: x = lerp(XO, XP, (t - 0.25) / 0.3)
    elif t < 0.65: x = XP; c = lerp(0, 3.0, (t - 0.55) / 0.1)
    else: x = XP; c = 3.0; lift = lerp(0, 40, (t - 0.65) / 0.3)
    G = G @ T(0, lift)
    st = dict(xf=x, comp=c, grp=G)
    st['M_plate'] = T(0, lift) if t >= 0.65 else np.eye(4)
    return st
S(8.0, f2, "Пластина 40×40×(3...5) мм: носки губок подхватывают кромки снизу, пластина - в пазах 5,5 мм",
  base_keys + ['plate', 'stones', 'ground'], lambda t: CAM_LOW)
# 3. открыть, опустить пластину
def f3(t):
    lift = lerp(40, 0, t / 0.4)
    x = XP if t < 0.45 else lerp(XP, XO, (t - 0.45) / 0.35)
    c = 3.0 if t < 0.45 else lerp(3.0, 0, (t - 0.45) / 0.1)
    G = T(0, lift) if t < 0.85 else T(0, lerp(0, 45, (t - 0.85) / 0.15))
    st = dict(xf=x, comp=c, grp=G); st['M_plate'] = T(0, lift)
    return st
S(4.0, f3, "Освобождение: реверс мотора, гайки разгружают пружины и разводят губки", base_keys + ['plate', 'stones', 'ground'], lambda t: CAM_LOW)
# 4. цилиндр
def f4(t):
    G = np.eye(4); x = XO; c = 0.0; lift = 0.0
    if t < 0.2: G = T(0, lerp(45, 0, t / 0.2))
    elif t < 0.5: x = lerp(XO, XCY, (t - 0.2) / 0.3)
    elif t < 0.62: x = XCY; c = lerp(0, 3.1, (t - 0.5) / 0.12)
    else: x = XCY; c = 3.1; lift = lerp(0, 40, (t - 0.62) / 0.3)
    st = dict(xf=x, comp=c, grp=G @ T(0, lift)); st['M_cyl'] = T(0, lift)
    return st
S(8.0, f4, "Цилиндр ⌀40...50 мм: центрирование призмами 120°; при упоре пружины компенсатора сжимаются на 3,1 мм",
  base_keys + ['cyl', 'ground'], lambda t: CAM_LOW)
def f5(t):
    lift = lerp(40, 0, t / 0.4)
    x = XCY if t < 0.45 else lerp(XCY, XO, (t - 0.45) / 0.35)
    c = 3.1 if t < 0.45 else lerp(3.1, 0, (t - 0.45) / 0.1)
    G = T(0, lift) if t < 0.85 else T(0, lerp(0, 45, (t - 0.85) / 0.15))
    st = dict(xf=x, comp=c, grp=G); st['M_cyl'] = T(0, lift)
    return st
S(4.0, f5, "Освобождение цилиндра", base_keys + ['cyl', 'ground'], lambda t: CAM_LOW)
# 6. штекер: захват за корпус
DY0 = 60.0
def f6(t):
    x = XO if t < 0.2 else lerp(XO, XPL, (t - 0.2) / 0.5)
    c = 0.0 if t < 0.7 else lerp(0, 3.0, (t - 0.7) / 0.2)
    return dict(xf=x, comp=c, grp=T(2.5, DY0), M_conn=T(2.5, DY0), M_port=np.eye(4))
S(6.0, f6, "Штекер: губки фиксируют корпус ⌀15 мм, вставка ⌀12 - в гнезде ⌀20,4 (кабель выходит между губками)",
  base_keys + ['conn', 'port'], lambda t: ((170, 30, 250), (0, -30, 0)))
# 7. стыковка (разрез)
def dock_pos(t):
    dy = lerp(DY0, 0, t)
    if dy > 35.7: dx = 2.5
    elif dy > 33.4: dx = 2.5 * (dy - 33.4) / 2.3
    else: dx = 0.0
    return dx, dy
def f7(t):
    dx, dy = dock_pos(t)
    return dict(xf=XPL, comp=3.0, grp=T(dx, dy), M_conn=T(dx, dy))
S(9.0, f7, "Стыковка (разрез): фаска воронки садится на ⌀20 порта и снимает смещение 2,5 мм, затем вставка ⌀12 входит в порт",
  base_keys + ['conn', 'port'], lambda t: CAM_SEC, True)
def f8(t):
    x = XPL if t < 0.1 else lerp(XPL, XO, (t - 0.1) / 0.5)
    c = 3.0 if t < 0.1 else lerp(3.0, 0, (t - 0.1) / 0.1)
    G = T(0, 0) if t < 0.65 else T(0, lerp(0, 50, (t - 0.65) / 0.35))
    return dict(xf=x, comp=c, grp=G, M_conn=np.eye(4))
S(5.0, f8, "Губки раскрываются - штекер остаётся в порту донной станции", base_keys + ['conn', 'port'], lambda t: CAM_SEC, True)


def run(out=OUT, stills=False):
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
                           "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    sc.text("", (24, 22), 22, key='cap')
    sc.text("АЗ.01.00.000 - Захват адаптивный ТНПА", (24, H - 40), 20, color=(0.15, 0.15, 0.3), key='title')
    nfr = 0
    for (dur, f, cap, keys, cam, clipon) in segs:
        n = int(dur * FPS)
        vis(set(keys)); set_clip(clipon)
        sc.text(cap, key='cap')
        for i in range(n):
            t = i / (n - 1)
            apply_state(f(t))
            pos, foc = cam(t)
            sc.camera(pos, foc)
            img = sc.grab()
            ff.stdin.write(img.tobytes()); nfr += 1
    ff.stdin.close(); ff.wait()
    return nfr


def make_stills():
    sc.text("", key='cap') if 'cap' in sc.actors else None
    vis(set(GRIP + FR)); set_clip(False)
    apply_state(dict(xf=XO, comp=0, grp=ROV))
    sc.camera((480, 260, 560), (0, -20, 40)); sc.save(IMG + "rov_iso.png")
    vis(set(GRIP)); apply_state(dict(xf=XO, comp=0, grp=np.eye(4)))
    sc.camera((180, 90, 260), (0, -25, 0)); sc.save(IMG + "grip_iso.png")
