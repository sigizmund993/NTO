# -*- coding: utf-8 -*-
"""Мини-САПР оформления чертежей по ЕСКД поверх FreeCAD TechDraw.projectEx + matplotlib.
Все координаты листа - в мм от левого нижнего угла листа."""
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, PathPatch
from matplotlib.path import Path
from matplotlib import font_manager as fm
from matplotlib.textpath import TextPath

FONT_DIR = "/home/semen_baki/opt/freecad/squashfs-root/usr/share/Mod/TechDraw/Resources/fonts/"
FONT_FILE = FONT_DIR + "osifont-italic.ttf"
fm.fontManager.addfont(FONT_FILE)
FP = fm.FontProperties(fname=FONT_FILE)
_tp = TextPath((0, 0), "Н", size=1, prop=FP)
CAP = _tp.get_extents().height          # высота прописной буквы при size=1
PT = 72 / 25.4

S_MAIN = 0.6     # толщина основной линии, мм
S_THIN = 0.25

FORMATS = {"A4": (210, 297), "A3": (420, 297), "A4L": (297, 210)}

# ---------------- Основная надпись ----------------
TB = dict(dev="Иванов И.И.", chk="", tcontr="", ncontr="", appr="", org="НТО 2026\nИнженерный тур", date="")


def fmtnum(v, nd=None):
    if nd is None:
        nd = 0 if abs(v - round(v)) < 0.01 else (1 if abs(v * 10 - round(v * 10)) < 0.05 else 2)
    s = f"{v:.{nd}f}"
    return s.replace(".", ",")


_TR = str.maketrans({"₀": "0", "₁": "1", "₂": "2", "₃": "3", "ё": "е", "Ё": "Е"})


class Sheet:
    def __init__(self, fmt="A4", title_form=1, name="", desig="", material="", mass="", scale="", sheet=1,
                 sheets=1, litera="", extra_left=True, landscape=None, g26=None):
        self.W, self.H = FORMATS[fmt]
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W); self.ax.set_ylim(0, self.H); self.ax.axis("off")
        self.ax.set_aspect("equal")
        self.fmt = fmt
        self.frame(extra_left)
        self.tx0 = self.W - 5 - 185   # левый край основной надписи
        if title_form == 1:
            self.title1(name, desig, material, mass, scale, sheet, sheets, litera)
        elif title_form == 2:
            self.title2(name, desig, sheet, sheets, litera)
        elif title_form == 3:
            self.title2a(desig, sheet)
        if g26 if g26 is not None else title_form == 1:
            self.graph26(desig)
        self.desig = desig

    # --- примитивы ---
    def line(self, pts, w=S_MAIN, style="-", color="k", z=3, dashes=None):
        pts = np.asarray(pts)
        l, = self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=w * PT, solid_capstyle="butt", zorder=z,
                          linestyle=style, solid_joinstyle="round")
        if dashes:
            l.set_dashes(dashes)
        return l

    def thin(self, pts, **k):
        return self.line(pts, w=S_THIN, **k)

    def hidden(self, pts):
        return self.line(pts, w=S_THIN * 1.2, dashes=(4 * PT / 0.35 * 0.35, 1.5 * PT))

    def center(self, pts):
        return self.line(pts, w=S_THIN, dashes=(14 * PT, 1.5 * PT, 1 * PT, 1.5 * PT), z=2)

    def rect(self, x0, y0, x1, y1, w=S_MAIN):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], w=w)

    def text(self, x, y, s, h=3.5, ha="left", va="baseline", rot=0, z=5, color="k", bold=False):
        s = s.translate(_TR)
        size = h / CAP * PT
        return self.ax.text(x, y, s, fontproperties=FP, fontsize=size, ha=ha, va=va, rotation=rot,
                            rotation_mode="anchor", zorder=z, color=color, linespacing=1.15)

    def text_fit(self, x0, y0, x1, y1, s, h=3.5, ha="center"):
        """Текст по центру клетки (с уменьшением при необходимости)."""
        if not s:
            return None
        w = x1 - x0
        tw = self.text_width(s, h)
        if tw > w - 1:
            h = h * (w - 1) / tw
        xm = (x0 + x1) / 2 if ha == "center" else x0 + 1
        return self.text(xm, (y0 + y1) / 2 - h / 2, s, h=h, ha=ha)

    def text_width(self, s, h):
        s = s.translate(_TR)
        if not s.strip():
            return 0.0
        tp = TextPath((0, 0), s, size=h / CAP, prop=FP)
        return tp.get_extents().width if len(s.strip()) else 0

    # --- рамка ---
    def frame(self, extra_left):
        W, H = self.W, self.H
        self.rect(20, 5, W - 5, H - 5)
        self.thin([(0, 0), (W, 0), (W, H), (0, H), (0, 0)], color="0.6")
        if extra_left:
            x0, x1, x2 = 8, 13, 20
            ys = [5, 30, 65, 90, 115, 150]
            labels = ["Инв. № подл.", "Подп. и дата", "Взам. инв. №", "Инв. № дубл.", "Подп. и дата"]
            for i in range(5):
                self.rect(x0, ys[i], x2, ys[i + 1])
                self.line([(x1, ys[i]), (x1, ys[i + 1])])
                self.text((x0 + x1) / 2 + 1.2, (ys[i] + ys[i + 1]) / 2, labels[i], h=2.5, ha="center", va="center", rot=90)
            if self.H >= 290:
                ys2 = [H - 5 - 120, H - 5 - 60, H - 5]
                for i, lab in enumerate(["Справ. №", "Перв. примен."]):
                    self.rect(x0, ys2[i], x2, ys2[i + 1])
                    self.line([(x1, ys2[i]), (x1, ys2[i + 1])])
                    self.text((x0 + x1) / 2 + 1.2, (ys2[i] + ys2[i + 1]) / 2, lab, h=2.5, ha="center", va="center", rot=90)

    def graph26(self, desig):
        # графа 26: обозначение, повёрнутое на 180, в левом верхнем углу
        x0, y1 = 20, self.H - 5
        self.rect(x0, y1 - 14, x0 + 70, y1)
        self.text(x0 + 35, y1 - 7, desig, h=5, ha="center", va="center", rot=180)

    def _left_block(self, rows_above, rows_names, y_header):
        x = self.tx0
        cols = [0, 7, 17, 40, 55, 65]
        return cols

    def title1(self, name, desig, material, mass, scale, sheet, sheets, litera):
        x = self.tx0; y = 5
        X = lambda d: x + d
        Y = lambda d: y + d
        self.rect(X(0), Y(0), X(185), Y(55))
        # левая часть
        for c in (17, 40, 55, 65):
            self.line([(X(c), Y(0)), (X(c), Y(55))])
        self.line([(X(7), Y(30)), (X(7), Y(55))])
        for r in range(1, 11):
            yy = Y(5 * r)
            w = S_MAIN if r in (6, 7) else S_THIN
            self.line([(X(0), yy), (X(65), yy)], w=w)
        hdr = [("Изм.", 0, 7), ("Лист", 7, 17), ("№ докум.", 17, 40), ("Подп.", 40, 55), ("Дата", 55, 65)]
        for s, a, b in hdr:
            self.text_fit(X(a), Y(30), X(b), Y(35), s, h=2.5)
        roles = [("Разраб.", TB['dev']), ("Пров.", TB['chk']), ("Т.контр.", TB['tcontr']), ("", ""),
                 ("Н.контр.", TB['ncontr']), ("Утв.", TB['appr'])]
        for i, (r, nm) in enumerate(roles):
            y0 = Y(25 - 5 * i)
            if r:
                self.text(X(1), y0 + 1.3, r, h=2.5)
            if nm:
                self.text(X(18), y0 + 1.3, nm, h=2.5)
            if TB['date'] and i == 0:
                self.text(X(55.5), y0 + 1.3, TB['date'], h=2.0)
        # правая часть
        self.line([(X(65), Y(40)), (X(185), Y(40))])
        self.line([(X(65), Y(15)), (X(185), Y(15))])
        self.line([(X(135), Y(0)), (X(135), Y(40))])
        self.line([(X(135), Y(35)), (X(185), Y(35))])
        self.line([(X(135), Y(20)), (X(185), Y(20))])
        for c in (150, 167):
            self.line([(X(c), Y(20)), (X(c), Y(40))])
        for c in (140, 145):
            self.line([(X(c), Y(20)), (X(c), Y(35))], w=S_THIN)
        self.line([(X(155), Y(15)), (X(155), Y(20))], w=S_THIN)
        self.text_fit(X(135), Y(35), X(150), Y(40), "Лит.", h=2.5)
        self.text_fit(X(150), Y(35), X(167), Y(40), "Масса", h=2.5)
        self.text_fit(X(167), Y(35), X(185), Y(40), "Масштаб", h=2.5)
        if litera:
            self.text_fit(X(140), Y(20), X(145), Y(35), litera, h=3.5)
        if mass:
            self.text_fit(X(150), Y(20), X(167), Y(35), mass, h=3.5)
        if scale:
            self.text_fit(X(167), Y(20), X(185), Y(35), scale, h=3.5)
        self.text(X(136), Y(16.3), f"Лист {sheet}", h=2.5)
        self.text(X(156), Y(16.3), f"Листов {sheets}", h=2.5)
        self.text_fit(X(65), Y(40), X(185), Y(55), desig, h=7)
        self._name(X(65), Y(15), X(135), Y(40), name)
        if material:
            self._name(X(65), Y(0), X(135), Y(15), material, h=3.5)
        self._name(X(135), Y(0), X(185), Y(15), TB['org'], h=3.5)

    def _name(self, x0, y0, x1, y1, s, h=5):
        lines = s.split("\n")
        n = len(lines)
        hh = h
        for ln in lines:
            tw = self.text_width(ln, hh)
            if tw > (x1 - x0) - 2:
                hh = min(hh, h * ((x1 - x0) - 2) / tw)
        step = hh * 1.6
        ytop = (y0 + y1) / 2 + (n - 1) * step / 2
        for i, ln in enumerate(lines):
            self.text((x0 + x1) / 2, ytop - i * step - hh / 2, ln, h=hh, ha="center")

    def title2(self, name, desig, sheet, sheets, litera):
        x = self.tx0; y = 5
        X = lambda d: x + d
        Y = lambda d: y + d
        self.rect(X(0), Y(0), X(185), Y(40))
        for c in (17, 40, 55, 65):
            self.line([(X(c), Y(0)), (X(c), Y(40))])
        self.line([(X(7), Y(25)), (X(7), Y(40))])
        for r in range(1, 8):
            w = S_MAIN if r in (5, 6) else S_THIN
            self.line([(X(0), Y(5 * r)), (X(65), Y(5 * r))], w=w)
        hdr = [("Изм.", 0, 7), ("Лист", 7, 17), ("№ докум.", 17, 40), ("Подп.", 40, 55), ("Дата", 55, 65)]
        for s, a, b in hdr:
            self.text_fit(X(a), Y(25), X(b), Y(30), s, h=2.5)
        roles = [("Разраб.", TB['dev']), ("Пров.", TB['chk']), ("", ""), ("Н.контр.", TB['ncontr']), ("Утв.", TB['appr'])]
        for i, (r, nm) in enumerate(roles):
            y0 = Y(20 - 5 * i)
            if r:
                self.text(X(1), y0 + 1.3, r, h=2.5)
            if nm:
                self.text(X(18), y0 + 1.3, nm, h=2.5)
        self.line([(X(65), Y(25)), (X(185), Y(25))])
        self.line([(X(135), Y(0)), (X(135), Y(25))])
        self.line([(X(135), Y(15)), (X(185), Y(15))])
        self.line([(X(135), Y(20)), (X(185), Y(20))])
        self.line([(X(150), Y(15)), (X(150), Y(25))])
        self.line([(X(165), Y(15)), (X(165), Y(25))])
        for c in (140, 145):
            self.line([(X(c), Y(15)), (X(c), Y(20))], w=S_THIN)
        self.text_fit(X(135), Y(20), X(150), Y(25), "Лит.", h=2.5)
        self.text_fit(X(150), Y(20), X(165), Y(25), "Лист", h=2.5)
        self.text_fit(X(165), Y(20), X(185), Y(25), "Листов", h=2.5)
        if litera:
            self.text_fit(X(140), Y(15), X(145), Y(20), litera, h=3.5)
        self.text_fit(X(150), Y(15), X(165), Y(20), str(sheet), h=3.5)
        self.text_fit(X(165), Y(15), X(185), Y(20), str(sheets), h=3.5)
        self.text_fit(X(65), Y(25), X(185), Y(40), desig, h=7)
        self._name(X(65), Y(0), X(135), Y(25), name)
        self._name(X(135), Y(0), X(185), Y(15), TB['org'], h=3.5)

    def title2a(self, desig, sheet):
        x = self.tx0; y = 5
        X = lambda d: x + d
        Y = lambda d: y + d
        self.rect(X(0), Y(0), X(185), Y(15))
        for c in (7, 17, 40, 55, 65, 175):
            self.line([(X(c), Y(0)), (X(c), Y(15))])
        for r in (1, 2):
            self.line([(X(0), Y(5 * r)), (X(65), Y(5 * r))], w=S_THIN if r == 2 else S_MAIN)
        self.line([(X(175), Y(8)), (X(185), Y(8))])
        hdr = [("Изм.", 0, 7), ("Лист", 7, 17), ("№ докум.", 17, 40), ("Подп.", 40, 55), ("Дата", 55, 65)]
        for s, a, b in hdr:
            self.text_fit(X(a), Y(0), X(b), Y(5), s, h=2.5)
        self.text_fit(X(175), Y(8), X(185), Y(15), "Лист", h=2.5)
        self.text_fit(X(175), Y(0), X(185), Y(8), str(sheet), h=3.5)
        self.text_fit(X(65), Y(0), X(175), Y(15), desig, h=7)

    # --- размеры ---
    def arrow(self, tip, direction, L=3.0, Wd=0.9):
        d = np.asarray(direction, float); d = d / np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        tip = np.asarray(tip, float)
        p1 = tip - d * L + n * Wd / 2; p2 = tip - d * L - n * Wd / 2
        self.ax.add_patch(Polygon([tip, p1, p2], closed=True, color="k", lw=0, zorder=4))

    def dim(self, p1, p2, off, text, ang=None, h=3.5, tpos=0.5, flip_arrows=None, tshift=0.0):
        """Линейный размер. ang='h': off>0 - размерная линия выше max(y), off<0 - ниже min(y);
        ang='v': off>0 - правее max(x), off<0 - левее min(x); ang=None - параллельный, off по левой нормали."""
        p1 = np.asarray(p1, float); p2 = np.asarray(p2, float)
        if ang == 'h':
            yl = (max(p1[1], p2[1]) + off) if off >= 0 else (min(p1[1], p2[1]) + off)
            q1 = np.array([p1[0], yl]); q2 = np.array([p2[0], yl])
            if q1[0] > q2[0]: p1, p2, q1, q2 = p2, p1, q2, q1
        elif ang == 'v':
            xl = (max(p1[0], p2[0]) + off) if off >= 0 else (min(p1[0], p2[0]) + off)
            q1 = np.array([xl, p1[1]]); q2 = np.array([xl, p2[1]])
            if q1[1] > q2[1]: p1, p2, q1, q2 = p2, p1, q2, q1
        else:
            d = (p2 - p1) / np.linalg.norm(p2 - p1); n = np.array([-d[1], d[0]])
            q1 = p1 + n * off; q2 = p2 + n * off
        for p, q in ((p1, q1), (p2, q2)):
            L0 = np.linalg.norm(q - p)
            if L0 > 0.3:
                u = (q - p) / L0
                self.thin([p + u * 0.8, q + u * 2.0])
        L = np.linalg.norm(q2 - q1)
        dd = (q2 - q1) / L
        tw = self.text_width(text, h)
        inside = (L > 10 and tw < L - 6) if flip_arrows is None else not flip_arrows
        if L > 10 and flip_arrows is None:
            inside = True
        if inside:
            self.thin([q1, q2]); self.arrow(q1, -dd); self.arrow(q2, dd)
        else:
            self.thin([q1 - dd * 6, q2 + dd * 6]); self.arrow(q1, dd); self.arrow(q2, -dd)
        ang_deg = math.degrees(math.atan2(dd[1], dd[0]))
        if ang_deg > 91 or ang_deg < -89:
            ang_deg += 180; dd = -dd
        nt = np.array([-dd[1], dd[0]])
        mid = (q1 + q2) / 2 + dd * tshift
        if tw > L - 2 and not inside:
            mid = (q2 if np.dot(q2 - q1, dd) > 0 else q1) + dd * (5 + tw / 2) + dd * tshift
        elif tw > L - 2:
            mid = (q1 + q2) / 2 + dd * tshift
        pos = mid + nt * 0.9
        self.text(pos[0], pos[1], text, h=h, ha="center", va="baseline", rot=ang_deg)

    def radius(self, center, r_sheet, ang_deg, text, L=12, h=3.5, diam=False):
        """Радиус/диаметр выноской: стрелка на окружности под углом ang."""
        c = np.asarray(center, float); a = math.radians(ang_deg)
        u = np.array([math.cos(a), math.sin(a)])
        p = c + u * r_sheet
        q = p + u * L
        tw = self.text_width(text, h)
        right = u[0] >= 0
        q2 = q + np.array([tw + 2 if right else -(tw + 2), 0])
        if diam:
            self.thin([c - u * r_sheet, q]); self.arrow(p, u); self.arrow(c - u * r_sheet, -u)
        else:
            self.thin([c + u * (r_sheet * 0.0 if False else r_sheet), q]); self.arrow(p, u)
        self.thin([q, q2])
        self.text(min(q[0], q2[0]) + 1, q[1] + 0.8, text, h=h)

    def secmark(self, p1, p2, letter, look):
        """Обозначение секущей плоскости: штрихи у p1, p2, стрелки направления взгляда look."""
        p1 = np.asarray(p1, float); p2 = np.asarray(p2, float); lk = np.asarray(look, float); lk = lk / np.linalg.norm(lk)
        d = (p2 - p1) / np.linalg.norm(p2 - p1)
        for p, sg in ((p1, 1), (p2, -1)):
            self.line([p, p + d * sg * 8], w=0.9)
            a0 = p + d * sg * 2
            self.thin([a0, a0 + lk * 7]); self.arrow(a0 + lk * 7, lk)
            t = a0 + lk * 4 - d * sg * 4
            self.text(t[0], t[1] - 2.5, letter, h=5, ha="center")

    def leader(self, p, q, text, h=3.5, shelf=True, arrow=True, dot=False):
        """Выноска: от точки p (стрелка/точка) к q, полка с текстом."""
        p = np.asarray(p, float); q = np.asarray(q, float)
        tw = self.text_width(text, h)
        right = q[0] >= p[0]
        q2 = q + np.array([tw + 2 if right else -(tw + 2), 0])
        self.thin([p, q])
        if shelf:
            self.thin([q, q2])
        if arrow:
            self.arrow(p, p - q)
        if dot:
            self.ax.add_patch(plt.Circle(p, 0.6, color="k", zorder=4))
        self.text(min(q[0], q2[0]) + 1, q[1] + 0.8, text, h=h)

    def posnum(self, p, q, num, h=5):
        p = np.asarray(p, float); q = np.asarray(q, float)
        tw = self.text_width(str(num), h)
        right = q[0] >= p[0]
        q2 = q + np.array([tw + 3 if right else -(tw + 3), 0])
        self.ax.add_patch(plt.Circle(p, 0.6, color="k", zorder=6))
        self.thin([p, q]); self.line([q, q2], w=S_THIN)
        self.text(min(q[0], q2[0]) + 1.5, q[1] + 1.0, str(num), h=h)

    def roughness(self, x, y, txt="Ra 3,2", general=True):
        """Знак шероховатости в правом верхнем углу: Ra 3,2 (знак)."""
        h = 5
        def sign(x0, y0, s=1.0):
            self.thin([(x0, y0 + 3 * s), (x0 + 1.73 * s, y0), (x0 + 3.46 * s * 1.6, y0 + 6 * s)])
        sign(x, y)
        self.thin([(x + 3.46 * 1.6, y + 6), (x + 3.46 * 1.6 + 2 + self.text_width(txt, 3.5), y + 6)])
        self.text(x + 6.5, y + 7.2, txt, h=3.5)
        if general:
            self.text(x + 25, y + 1, "(", h=5)
            sign(x + 27.5, y + 0.5, 0.8)
            self.text(x + 34, y + 1, ")", h=5)

    def hatch_poly(self, polys, spacing=1.8, angle=45, w=S_THIN):
        """polys: список колец (Nx2), первое - внешнее; штриховка 45 градусов с обрезкой."""
        verts, codes = [], []
        for ring in polys:
            r = np.asarray(ring)
            verts += list(r) + [r[0]]
            codes += [Path.MOVETO] + [Path.LINETO] * (len(r) - 1) + [Path.CLOSEPOLY]
        path = Path(np.asarray(verts, float), np.asarray(codes, dtype=Path.code_type))
        patch = PathPatch(path, facecolor="none", edgecolor="none")
        self.ax.add_patch(patch)
        allp = np.vstack(polys)
        x0, y0 = allp.min(axis=0); x1, y1 = allp.max(axis=0)
        a = math.radians(angle)
        dvec = np.array([math.cos(a), math.sin(a)]); nvec = np.array([-dvec[1], dvec[0]])
        corners = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
        ps = corners @ nvec; ts = corners @ dvec
        k = math.floor(ps.min() / spacing)
        while k * spacing <= ps.max():
            c = nvec * k * spacing
            l, = self.ax.plot(*np.array([c + dvec * (ts.min() - 1), c + dvec * (ts.max() + 1)]).T, color="k",
                              lw=w * PT, zorder=2)
            l.set_clip_path(patch)
            k += 1

    def save(self, pdf, png=None):
        pdf.savefig(self.fig)
        if PREVIEW_DIR:
            global _PCOUNT
            _PCOUNT += 1
            self.fig.savefig(f"{PREVIEW_DIR}/p{_PCOUNT:02d}.png", dpi=110)
        plt.close(self.fig)


PREVIEW_DIR = None
_PCOUNT = 0


# ---------------- Виды ----------------
import FreeCAD as App
import Part
import TechDraw

# матрицы поворота модель -> вид (строки: u, v, w; w - к наблюдателю)
VIEWS = {
    "front": [(1, 0, 0), (0, 1, 0), (0, 0, 1)],     # спереди (смотрим против z)
    "top": [(1, 0, 0), (0, 0, -1), (0, 1, 0)],      # сверху
    "left": [(0, 0, 1), (0, 1, 0), (-1, 0, 0)],     # слева (наблюдатель со стороны -x)
    "right": [(0, 0, -1), (0, 1, 0), (1, 0, 0)],
    "bottom": [(1, 0, 0), (0, 0, 1), (0, -1, 0)],
    "back": [(-1, 0, 0), (0, 1, 0), (0, 0, -1)],
}


def rotmat(R):
    R = np.asarray(R, float)
    m = App.Matrix()
    for i in range(3):
        for j in range(3):
            m.setRow if False else None
    m = App.Matrix(R[0][0], R[0][1], R[0][2], 0, R[1][0], R[1][1], R[1][2], 0, R[2][0], R[2][1], R[2][2], 0)
    return m


def iso_R():
    """Прямоугольная изометрия ГОСТ 2.317."""
    w = np.array([1, 1, 1.0]) / math.sqrt(3)          # к наблюдателю: (+x,+y,+z)
    up = np.array([0, 1.0, 0])
    u = np.cross(up, w); u /= np.linalg.norm(u)
    v = np.cross(w, u)
    return [tuple(u), tuple(v), tuple(w)]


def edge_pts(e, defl=0.02):
    try:
        pts = e.discretize(Deflection=defl)
    except Exception:
        pts = [e.Vertexes[0].Point, e.Vertexes[-1].Point]
    return np.array([(p.x, p.y) for p in pts])


class View:
    def __init__(self, sheet, shapes, R, scale, center, pivot=None, hidden=True, section=None, smooth=False,
                 thin_shapes=None, hatch_spacing=None, hide_hidden_of=None):
        """shapes: Shape или список; R - строки (u,v,w); center - точка листа, куда попадает pivot (точка модели).
        section: (w0) - разрез плоскостью w=w0 в СК вида, сохраняется часть w<w0 (дальняя)."""
        self.s = sheet; self.R = np.asarray(R, float); self.k = scale
        if not isinstance(shapes, (list, tuple)):
            shapes = [shapes]
        self.m = rotmat(R)
        rs = []
        for sh in shapes:
            c = sh.copy(); c.transformShape(self.m, False, False); rs.append(c)
        comp = Part.makeCompound(rs)
        bb = comp.BoundBox
        if pivot is None:
            self.pv = np.array([(bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2])
        else:
            pw = self.R @ np.asarray(pivot, float)
            self.pv = pw[:2]
        self.c = np.asarray(center, float)
        self.bb = bb
        self.cut_polys = []
        if section is not None:
            w0 = section
            big = 2000
            keep = Part.makeBox(2 * big, 2 * big, big, App.Vector(-big, -big, w0 - big))
            cut = []
            for c in rs:
                for so in c.Solids:
                    cc = so.common(keep)
                    if cc.Volume > 1e-6:
                        cut.append(cc)
                        for f in cc.Faces:
                            if f.Surface.__class__.__name__ == "Plane" and abs(f.BoundBox.ZMin - w0) < 1e-4 and abs(f.BoundBox.ZMax - w0) < 1e-4:
                                rings = []
                                ow = f.OuterWire
                                for wi in [ow] + [w for w in f.Wires if not w.isSame(ow)]:
                                    pts = []
                                    for ed in Part.__sortEdges__(wi.Edges) if False else wi.OrderedEdges:
                                        p = edge_pts(ed)
                                        if len(pts) and np.linalg.norm(pts[-1][-1] - p[0]) > np.linalg.norm(pts[-1][-1] - p[-1]):
                                            p = p[::-1]
                                        pts.append(p)
                                    rings.append(np.vstack(pts))
                                self.cut_polys.append(rings)
            rs = cut
            hidden = False
        self.rs = rs
        self.draw(rs, hidden, smooth)
        if thin_shapes:
            for t in thin_shapes:
                c = t.copy(); c.transformShape(self.m, False, False)
                r = TechDraw.projectEx(c, App.Vector(0, 0, 1))
                for idx in (0, 3):
                    if r[idx] and not r[idx].isNull():
                        for e in r[idx].Edges:
                            self.s.thin(self.tr(edge_pts(e)))
        for rings in self.cut_polys:
            self.s.hatch_poly([self.tr(r) for r in rings], spacing=hatch_spacing or max(1.2, min(3.0, 2.0)))

    def tr(self, pts2):
        return self.c + (np.asarray(pts2) - self.pv) * self.k

    def p(self, x, y, z):
        """Точка модели -> лист."""
        q = self.R @ np.array([x, y, z], float)
        return self.c + (q[:2] - self.pv) * self.k

    def draw(self, rs, hidden, smooth):
        for c in rs:
            r = TechDraw.projectEx(c, App.Vector(0, 0, 1))
            vis = [0, 3] + ([1] if smooth else [])
            for idx in vis:
                if r[idx] and not r[idx].isNull():
                    for e in r[idx].Edges:
                        self.s.line(self.tr(edge_pts(e)))
            if hidden:
                for idx in (5, 8):
                    if r[idx] and not r[idx].isNull():
                        for e in r[idx].Edges:
                            self.s.hidden(self.tr(edge_pts(e)))

    def extent(self):
        """Габарит вида на листе."""
        bb = self.bb
        a = self.tr([(bb.XMin, bb.YMin)])[0]; b = self.tr([(bb.XMax, bb.YMax)])[0]
        return a, b

    def axis_h(self, y, x0, x1):
        """Осевая (горизонтальная) по модельным координатам вида (u,v)."""
        self.s.center(self.tr([(x0, y), (x1, y)]))

    def cl(self, p1, p2, ext=3):
        p1 = np.asarray(p1); p2 = np.asarray(p2); d = (p2 - p1) / np.linalg.norm(p2 - p1)
        self.s.center([p1 - d * ext, p2 + d * ext])

    def cross(self, p, r, ext=2):
        p = np.asarray(p)
        self.s.center([p + (-r - ext, 0), p + (r + ext, 0)])
        self.s.center([p + (0, -r - ext), p + (0, r + ext)])
