# -*- coding: utf-8 -*-
"""Рисунки пояснительной записки (рисуются прямо на листе в мм)."""
import sys, math
sys.path.insert(0, '/home/semen_baki/NTO/ИЗ/construct/scripts')
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle, FancyArrowPatch, Arc
import FreeCAD as App
import Part
import model, gost, balance
from gost import VIEWS
from asmdraw import AsmView

V = App.Vector
IMG = "/home/semen_baki/NTO/ИЗ/construct/out/img/"


def img(path):
    def f(sh, x, y, w, h):
        im = plt.imread(path)
        ih, iw = im.shape[:2]
        sc = min(w / iw, h / ih)
        ww, hh = iw * sc, ih * sc
        x0 = x + (w - ww) / 2; y0 = y + (h - hh) / 2
        sh.ax.imshow(im, extent=(x0, x0 + ww, y0, y0 + hh), zorder=1, interpolation="lanczos")
        sh.ax.set_xlim(0, sh.W); sh.ax.set_ylim(0, sh.H)
    return f


def arrow(sh, p, q, w=0.35, head=2.5, color="k"):
    p = np.asarray(p, float); q = np.asarray(q, float)
    sh.line([p, q], w=w, color=color)
    d = (q - p) / np.linalg.norm(q - p); n = np.array([-d[1], d[0]])
    sh.ax.add_patch(Polygon([q, q - d * head + n * head * 0.3, q - d * head - n * head * 0.3], closed=True, color=color, lw=0, zorder=6))


# ---------- 1. Состояния захвата ----------
def fig_states(sh, x, y, w, h):
    conn = model.place_connector(model.connector())
    st = [("а) пластина 40×40×4", model.XF_PLATE, model.plate_obj(), 3.0),
          ("б) цилиндр ⌀50", model.xf_for_cyl(50), model.cyl_obj(50), 3.1),
          ("в) цилиндр ⌀40", model.xf_for_cyl(40), model.cyl_obj(40), 3.1),
          ("г) штекер за корпус ⌀15", model.XF_PLUG, conn, 3.0)]
    k = 0.5
    clip = Part.makeBox(200, 80, 100, V(-100, -100, -50))
    for i, (cap, xf, obj, comp) in enumerate(st):
        cx = x + w * (i + 0.5) / 4
        parts = [(kk, s.common(clip)) for kk, s in model.build(xf=xf, comp=comp) if kk.startswith('jaw')]
        parts.append(('nut_x', obj))
        AsmView(sh, parts, VIEWS["front"], k, (cx, y + h / 2 + 3), (0, -51, 0), section=0.0)
        sh.text(cx, y + 1, cap, h=3.0, ha="center")


# ---------- 2. Стыковка ----------
def fig_dock(sh, x, y, w, h):
    conn0 = model.connector()
    port = model.port_station()
    k = 0.7
    panels = [("а) подход со смещением 2,5 мм", 12.0, 2.5), ("б) воронка садится на ⌀20", 4.0, 0.0), ("в) штекер вставлен", 0.0, 0.0)]
    for i, (cap, dy, dx) in enumerate(panels):
        cx = x + w * (i + 0.5) / 3
        clip = Part.makeBox(200, 80, 100, V(-100, -100, -50))
        parts = [(kk, s.common(clip)) for kk, s in model.build(xf=model.XF_PLUG, comp=3.0) if kk.startswith('jaw')]
        c = model.place_connector(conn0)
        mv = App.Matrix(); mv.move(V(0, dy, 0))
        for j in range(len(parts)):
            s2 = parts[j][1].copy(); s2.translate(V(0, dy, 0)); parts[j] = (parts[j][0], s2)
        c.translate(V(0, dy, 0))
        p2 = port.copy(); p2.translate(V(dx, 0, 0))
        parts += [('nut_c', c), ('gear_p', p2)]
        AsmView(sh, parts, VIEWS["front"], k, (cx, y + h / 2 + 4), (0, -50, 0), section=0.0)
        sh.text(cx, y + 1, cap, h=3.0, ha="center")


# ---------- 3. Кинематическая схема ----------
def fig_kin(sh, x0, y0, w, h):
    X = lambda u: x0 + u
    Y = lambda v: y0 + v
    L = lambda pts, wd=0.5, **kw: sh.line([(X(a), Y(b)) for a, b in pts], w=wd, **kw)
    T = lambda u, v, s, hh=3.0, ha="left": sh.text(X(u), Y(v), s, h=hh, ha=ha)
    ys = 52.0           # ось винта
    ym = ys + 23.0      # ось мотора (a = 23 мм)
    # стойки (опоры винта) - втулки
    for u in (14, 150):
        L([(u - 3, ys - 4), (u + 3, ys - 4)], 0.5); L([(u - 3, ys + 4), (u + 3, ys + 4)], 0.5)
        L([(u, ys + 4), (u, ys + 10)], 0.5)
        for kk in range(5):
            L([(u - 4 + kk * 2, ys + 10), (u - 2 + kk * 2, ys + 12)], 0.25)
        L([(u - 5, ys + 10), (u + 5, ys + 10)], 0.5)
    # винт
    L([(8, ys), (160, ys)], 0.7)
    L([(16, ys), (80, ys)], 0.25, dashes=(1, 1)) if False else None
    T(30, ys + 3, "М6LH, P=1", 2.8); T(95, ys + 3, "М6, P=1", 2.8)
    # колесо z2 на винте (u=158)
    uz2 = 158
    L([(uz2, ys - 15), (uz2, ys + 15)], 0.7)
    for v in (ys - 15, ys + 15):
        L([(uz2 - 2, v), (uz2 + 2, v)], 0.7)
    # шестерня z1 на валу мотора
    L([(uz2, ym - 8), (uz2, ym + 8)], 0.7)
    for v in (ym - 8, ym + 8):
        L([(uz2 - 2, v), (uz2 + 2, v)], 0.7)
    L([(100, ym), (162, ym)], 0.7)
    # мотор
    sh.rect(X(100), Y(ym - 7), X(132), Y(ym + 7), w=0.5)
    sh.ax.add_patch(Circle((X(116), Y(ym)), 5, fill=False, lw=0.5 * gost.PT, zorder=5))
    T(116, ym - 1.3, "M", 3.5, ha="center")
    T(100, ym + 9, "MUR Motor: Mдв, nдв", 2.8)
    # момент
    sh.ax.add_patch(Arc((X(140), Y(ym)), 10, 10, theta1=-60, theta2=200, lw=0.35 * gost.PT, zorder=5))
    arrow(sh, (X(140 + 5 * math.cos(math.radians(200))), Y(ym + 5 * math.sin(math.radians(200)))),
          (X(140 + 5 * math.cos(math.radians(215))), Y(ym + 5 * math.sin(math.radians(215)))), head=2)
    T(136, ym + 7, "ω1", 2.8)
    T(uz2 + 3, ym + 3, "z1=16 (r1=8)", 2.8)
    T(uz2 + 3, ys - 10, "z2=30 (r2=15)", 2.8)
    T(uz2 + 3, ys + 2, "ω2", 2.8)
    # направляющая (условно - линия с опорами)
    yg = ys - 12
    L([(14, yg), (150, yg)], 0.5)
    # гайки, пружины, каретки
    for sgn, un in ((-1, 52), (1, 108)):
        # гайка
        sh.rect(X(un - 4), Y(ys - 4), X(un + 4), Y(ys + 4), w=0.5)
        L([(un - 4, ys - 4), (un + 4, ys + 4)], 0.25)
        # пружина между гайкой и стенкой каретки (со стороны центра)
        uw = un - sgn * 14           # внутренняя стенка каретки
        u_a, u_b = (un - sgn * 4), uw
        n = 8
        pts = [(u_a + (u_b - u_a) * i / n, ys + (3 if i % 2 else -3) * (0 if i in (0, n) else 1)) for i in range(n + 1)]
        L(pts, 0.35)
        T((u_a + u_b) / 2, ys + 6, "c", 2.8, ha="center")
        # каретка (ползун) - прямоугольник, охватывающий гайку и пружину
        uo = un + sgn * 6
        ua, ub = min(uw, uo), max(uw, uo)
        sh.rect(X(ua), Y(yg - 3), X(ub), Y(ys + 9), w=0.6)
        # губка
        uf = uw                        # рабочая грань
        L([(uf, yg - 3), (uf, 6)], 0.7)
        L([(uf + sgn * 8, yg - 3), (uf + sgn * 8, 6), (uf, 6)], 0.7)
        # сила Fсж
        arrow(sh, (X(uf - sgn * 0.5 + sgn * 14), Y(16)), (X(uf + sgn * 0.3), Y(16)), head=2.5) if False else None
        arrow(sh, (X(uf + sgn * 0.0 - sgn * (-12)), Y(18)), (X(uf), Y(18)), head=2.5)
        T(uf + sgn * 4 - (10 if sgn < 0 else -1), 20, "Fсж", 3.0)
        # осевая сила на гайке
        arrow(sh, (X(un + sgn * 10), Y(ys + 13)), (X(un), Y(ys + 13)), head=2.0)
        T(un - 3, ys + 15, "Fa", 2.8)
    # объект
    sh.ax.add_patch(Circle((X(80), Y(18)), 9, fill=False, lw=0.35 * gost.PT, ls="--", zorder=5))
    T(80, 6, "объект", 2.8, ha="center")
    # оси
    T(2, ys - 1, "I", 3.0); T(2, ym - 1, "II", 3.0)
    T(4, yg - 1.0, "", 3.0)
    T(15, yg + 1.5, "направляющие (оси поз. 8)", 2.5)


# ---------- 4. Гидростатика ----------
def fig_hydro(sh, x0, y0, w, h, bal):
    import frame
    fr = frame.load_frame()
    shapes = [('f', s) for k, (kind, nm, s) in fr.items() if kind in ('sheet', 'foam')]
    grip = [('g', model.to_rov(s)) for kk, s in model.build(xf=model.XF_MAX)]
    k = 0.29
    R = [(0, 0, 1), (0, 1, 0), (-1, 0, 0)]       # Z вправо, Y вверх
    c = (x0 + w * 0.45, y0 + h * 0.50)
    piv = (0, -12, 10)
    AsmView(sh, shapes, R, k, c, piv, thin=True)
    AsmView(sh, grip, R, k, c, piv, thin=True)
    H1, H2 = round(bal['H1']), round(bal['H2'])
    for H in (H1,):
        b = Part.makeBox(balance.FOAM_W, H, balance.FOAM_L, V(balance.FOAM_X - 30, balance.FOAM_Y0, bal['Zf'] - 35))
        AsmView(sh, [('b', b)], R, k, c, piv)
    P = lambda Yv, Zv: np.array(c) + (np.array([Zv, Yv]) - np.array([10, -12])) * k
    B = P(40, 0)
    sh.ax.add_patch(Circle(B, 1.6, fill=False, lw=0.5 * gost.PT, zorder=7)); sh.text(B[0] - 6, B[1] + 2, "B", h=4)
    # оси координат
    O = P(-175, -150)
    arrow(sh, O, O + (12, 0), head=2); arrow(sh, O, O + (0, 12), head=2)
    sh.text(O[0] + 13, O[1] - 1, "Z (нос)", h=2.8); sh.text(O[0] - 2, O[1] + 13, "Y", h=2.8)
    # вертикаль через B
    sh.center([P(150, 0), P(-200, 0)])
    # силы захвата
    G = P(bal['cg'][1], bal['cg'][2]); C = P(bal['cb'][1], bal['cb'][2])
    s = 3.0
    arrow(sh, G, G + (0, -bal['Ft'] * s), head=2.2, w=0.45); sh.text(G[0] + 2, G[1] - bal['Ft'] * s, "Fт.з=5,23 Н", h=2.8)
    arrow(sh, C, C + (0, bal['Fa'] * s), head=2.2, w=0.45); sh.text(C[0] + 2, C[1] + bal['Fa'] * s - 2, "Fа.з=2,02 Н", h=2.8)
    sh.ax.add_patch(Circle(G, 0.9, color="k", zorder=7)); sh.ax.add_patch(Circle(C, 0.9, fill=False, lw=0.4 * gost.PT, zorder=7))
    sh.text(G[0] - 10, G[1] + 2, "Gз", h=2.8); sh.text(C[0] - 10, C[1] - 5, "Cз", h=2.8)
    F = P(balance.FOAM_Y0 + H1 / 2, bal['Zf'])
    arrow(sh, F, F + (0, bal['W'] * s), head=2.2, w=0.45); sh.text(F[0] + 2, F[1] + bal['W'] * s, "Fп=3,21 Н", h=2.8)
    sh.ax.add_patch(Circle(F, 0.9, color="k", zorder=7))
    # плечи
    yl = P(-150, 0)[1]
    sh.dim(P(-150, 0) + (0, 0), (G[0], yl), -6, "Lз=60,4", ang='h', h=2.8)
    yl2 = P(160, 0)[1]
    sh.dim(P(160, 0), (F[0], yl2), 4, "Lп=" + gost.fmtnum(bal['Zf'], 1), ang='h', h=2.8)
