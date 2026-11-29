# -*- coding: utf-8 -*-
"""Движок вёрстки текстовых документов (ПЗ) на листах ЕСКД."""
import sys, math
sys.path.insert(0, '/home/semen_baki/NTO/ИЗ/construct/scripts')
import numpy as np
from matplotlib.textpath import TextPath
import matplotlib.pyplot as plt
import gost
from gost import Sheet, FP, CAP

X0, X1 = 25.0, 200.0


def tw(s, h):
    s = s.translate(gost._TR)
    if not s.strip():
        return 0.0
    return TextPath((0, 0), s, size=h / CAP, prop=FP).get_extents().width + 0.3 * h * s.count(" ") * 0


def wrap(text, h, width, indent=0.0):
    words = text.split(" ")
    lines, cur, first = [], "", True
    for w in words:
        t = (cur + " " + w) if cur else w
        lim = width - (indent if first else 0)
        if tw(t, h) > lim and cur:
            lines.append((cur, indent if first else 0)); first = False; cur = w
        else:
            cur = t
    lines.append((cur, indent if first else 0))
    return lines


class Doc:
    def __init__(self, pdf, desig, name, h=3.5, lead=6.6):
        self.pdf = pdf; self.desig = desig; self.name = name; self.h = h; self.lead = lead
        self.items = []
        self.toc_pages = {}

    # --- накопление содержимого ---
    def H1(self, t): self.items.append(("h1", t))
    def H2(self, t): self.items.append(("h2", t))
    def P(self, t, indent=True): self.items.append(("p", t, indent))
    def L(self, t): self.items.append(("li", t))
    def EQ(self, t, num=None): self.items.append(("eq", t, num))
    def FIG(self, fn, height, caption): self.items.append(("fig", fn, height, caption))
    def TAB(self, cols, rows, caption=None, h=3.0): self.items.append(("tab", cols, rows, caption, h))
    def BR(self): self.items.append(("br",))
    def TOC(self): self.items.append(("toc",))

    # --- вёрстка ---
    def _layout(self, draw, total=0):
        page = [0]
        sh = [None]
        y = [0.0]

        def new_page():
            if sh[0] is not None and draw:
                sh[0].save(self.pdf)
            page[0] += 1
            if draw:
                if page[0] == 1:
                    sh[0] = Sheet("A4", title_form=2, name=self.name, desig=self.desig, sheet=1, sheets=total, litera="О")
                else:
                    sh[0] = Sheet("A4", title_form=3, desig=self.desig, sheet=page[0])
            y[0] = 282.0
        def bottom():
            return 52.0 if page[0] == 1 else 27.0

        def need(hh):
            if y[0] - hh < bottom():
                new_page()

        def text(x, yy, s, h, ha="left"):
            if draw:
                sh[0].text(x, yy, s, h=h, ha=ha)

        new_page()
        fig_no = [0]; tab_no = [0]
        for it in self.items:
            kind = it[0]
            if kind == "h1":
                need(self.lead * 4)
                y[0] -= self.lead * 0.8
                hl = wrap(it[1], 5.0, X1 - X0 - 12, 0)
                for k, (ln, _) in enumerate(hl):
                    text(X0 + 12, y[0], ln, 5.0)
                    if k < len(hl) - 1:
                        y[0] -= self.lead * 1.1
                y[0] -= self.lead * 1.4
                self.toc_pages[("h1", it[1])] = page[0]
            elif kind == "h2":
                need(self.lead * 3)
                y[0] -= self.lead * 0.3
                text(X0 + 12, y[0], it[1], 4.0)
                y[0] -= self.lead * 1.2
                self.toc_pages[("h2", it[1])] = page[0]
            elif kind == "toc":
                y[0] -= self.lead * 0.8
                text((X0 + X1) / 2, y[0], "Содержание", 5.0, ha="center")
                y[0] -= self.lead * 1.6
                for jt in self.items:
                    if jt[0] not in ("h1", "h2"):
                        continue
                    ind = 0.0 if jt[0] == "h1" else 6.0
                    lines_ = wrap(jt[1], self.h, X1 - X0 - ind - 14, 0)
                    for k, (ln, _) in enumerate(lines_):
                        need(self.lead)
                        text(X0 + ind, y[0], ln, self.h)
                        if k == len(lines_) - 1:
                            pg = self.toc_prev.get((jt[0], jt[1]), "") if hasattr(self, "toc_prev") else ""
                            text(X1, y[0], str(pg), self.h, ha="right")
                        y[0] -= self.lead
            elif kind == "p":
                indent = 12.0 if it[2] else 0.0
                for ln, ind in wrap(it[1], self.h, X1 - X0, indent):
                    need(self.lead)
                    text(X0 + ind, y[0], ln, self.h)
                    y[0] -= self.lead
            elif kind == "li":
                for k, (ln, ind) in enumerate(wrap(it[1], self.h, X1 - X0 - 18, 0)):
                    need(self.lead)
                    if k == 0:
                        text(X0 + 12, y[0], "–", self.h)
                    text(X0 + 18, y[0], ln, self.h)
                    y[0] -= self.lead
            elif kind == "eq":
                need(self.lead * 1.6)
                y[0] -= self.lead * 0.3
                text((X0 + X1) / 2, y[0], it[1], self.h, ha="center")
                if it[2]:
                    text(X1, y[0], f"({it[2]})", self.h, ha="right")
                y[0] -= self.lead * 1.3
            elif kind == "fig":
                fn, hh, cap = it[1], it[2], it[3]
                need(hh + self.lead * 2)
                fig_no[0] += 1
                if draw:
                    fn(sh[0], X0, y[0] - hh, X1 - X0, hh)
                y[0] -= hh + self.lead * 0.9
                for ln, ind in wrap(f"Рисунок {fig_no[0]} – {cap}", self.h, X1 - X0 - 20, 0):
                    text((X0 + X1) / 2, y[0], ln, self.h, ha="center")
                    y[0] -= self.lead
                y[0] -= self.lead * 0.3
            elif kind == "tab":
                cols, rows, cap, hh = it[1], it[2], it[3], it[4]
                tab_no[0] += 1
                lead = hh * 1.75
                ws = [c[1] for c in cols]
                if cap:
                    need(self.lead * 4)
                    text(X0, y[0], f"Таблица {tab_no[0]} – {cap}", self.h)
                    y[0] -= self.lead * 0.6

                def row_lines(r):
                    return [wrap(str(c), hh, w - 2) for c, w in zip(r, ws)]

                def draw_row(r, header=False):
                    cells = row_lines(r)
                    n = max(len(c) for c in cells)
                    rh = n * lead + 2.0
                    if not header and y[0] - rh < bottom():
                        new_page()
                        text(X0, y[0], f"Продолжение таблицы {tab_no[0]}", self.h)
                        y[0] -= self.lead * 0.6
                        draw_row([c[0] for c in cols], header=True)
                    need(rh)
                    xx = X0
                    for c, w in zip(cells, ws):
                        if draw:
                            sh[0].rect(xx, y[0] - rh, xx + w, y[0], w=gost.S_THIN * (2 if header else 1))
                        for k, (ln, _) in enumerate(c):
                            if header:
                                text(xx + w / 2, y[0] - 1.0 - (k + 1) * lead + 1.2, ln, hh, ha="center")
                            else:
                                text(xx + 1.2, y[0] - 1.0 - (k + 1) * lead + 1.2, ln, hh)
                        xx += w
                    y[0] -= rh
                draw_row([c[0] for c in cols], header=True)
                for r in rows:
                    draw_row(r)
                y[0] -= self.lead * 1.3
            elif kind == "br":
                new_page()
        if draw and sh[0] is not None:
            sh[0].save(self.pdf)
        return page[0]

    def render(self):
        n = self._layout(False)
        self.toc_prev = dict(self.toc_pages)
        self._layout(True, n)
        return n
