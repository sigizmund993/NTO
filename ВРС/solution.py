import math
import time

import cv2
import numpy as np
import pymurapi as mur

auv = mur.mur_init()
T0 = time.time()

FLOOR = 3.95
CAM_UP = 0.0285
CAM_FWD = 0.048
GRAB_FWD = 0.13
OBJ_H = 0.06
TABLE = (0.007, 2.386)
GRID = (0.0, 5.377)
ROWS = {'OO': 6.127, 'OI': 5.377, 'IO': 4.627}
COLS = {'OO': -0.75, 'OI': 0.0, 'IO': 0.75}


def log(*a):
    print('%6.1f' % elapsed(), *a, flush=True)


def elapsed():
    return time.time() - T0


def clamp(v, lim=100.0):
    return max(-lim, min(lim, v))


def wrap(a):
    return (a + 180) % 360 - 180


def blobs(mask, min_area):
    res = []
    for c in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        a = cv2.contourArea(c)
        m = cv2.moments(c)
        if a >= min_area and m['m00'] != 0:
            res.append((m['m10'] / m['m00'], m['m01'] / m['m00'], a, c))
    return res


def touches_border(c):
    x, y, w, h = cv2.boundingRect(c)
    return x <= 2 or y <= 2 or x + w >= 318 or y + h >= 238


def hsv(img):
    return cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2HSV)


def find_green_circle(img):
    bs = [b for b in blobs(cv2.inRange(hsv(img), (45, 90, 60), (85, 255, 255)), 150) if not touches_border(b[3])]
    if not bs:
        return None
    u, v, a, c = max(bs, key=lambda b: b[2])
    x, y, w, h = cv2.boundingRect(c)
    return u, v, (w + h) / 2.0


def find_green_square(img):
    bs = blobs(cv2.inRange(hsv(img), (45, 90, 60), (85, 255, 255)), 1500)
    if not bs:
        return None
    b = max(bs, key=lambda b: b[2])
    return None if touches_border(b[3]) else b


def find_canvas(img):
    white = cv2.inRange(hsv(img), (0, 0, 185), (180, 135, 255))
    white = cv2.morphologyEx(white, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    bs = blobs(white, 2500)
    return max(bs, key=lambda b: b[2]) if bs else None


def mask_objects(img):
    b, g, r = cv2.split(cv2.GaussianBlur(img, (3, 3), 0).astype(np.int16))
    m = ((r - g > -38) & (r > 50) & (r < 200) & (b < 200)).astype(np.uint8) * 255
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def detect_objects(img):
    return [b for b in blobs(mask_objects(img), 6) if not touches_border(b[3])]


def classify_top(c):
    area = cv2.contourArea(c)
    w, h = cv2.minAreaRect(c)[1]
    if w < 1 or h < 1:
        return None
    fill = area / (w * h)
    tri = cv2.minEnclosingTriangle(cv2.convexHull(c).astype(np.float32))[0]
    peri = cv2.arcLength(c, True)
    if max(w, h) / min(w, h) > 1.55:
        return 'rect'
    if area / max(tri, 1.0) > 0.82 and fill < 0.72:
        return 'triangle'
    if fill > 0.86:
        return 'square'
    if peri > 0 and 4 * math.pi * area / peri ** 2 > 0.8:
        return 'circle'
    return 'square' if fill > 0.8 else 'circle'


def read_table(img):
    h = cv2.cvtColor(cv2.GaussianBlur(img, (3, 3), 0), cv2.COLOR_BGR2HSV)
    white = cv2.inRange(h, (0, 0, 185), (180, 135, 255))
    white = cv2.morphologyEx(white, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    bs = blobs(white, 3000)
    if not bs:
        return None
    canvas = max(bs, key=lambda b: b[2])[3]
    if touches_border(canvas):
        return None
    inside = np.zeros(white.shape, np.uint8)
    cv2.drawContours(inside, [canvas], -1, 255, -1)
    inside = cv2.erode(inside, np.ones((7, 7), np.uint8))
    blue = cv2.inRange(h, (100, 110, 60), (135, 255, 255)) & inside
    blue = cv2.morphologyEx(blue, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    vref = float(np.median(h[..., 2][inside > 0]))
    dark = cv2.inRange(h[..., 2], 0, int(vref * 0.68)) & inside & ~cv2.dilate(blue, np.ones((3, 3), np.uint8))
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    figures = blobs(blue, 12)
    if len(figures) != 4:
        return None
    amed = float(np.median([b[2] for b in figures]))
    marks = [d for d in blobs(dark, 8) if d[2] > 0.2 * amed]
    res = {}
    for bx, by, ba, bc in figures:
        x, y, w, hh = cv2.boundingRect(bc)
        row = [d for d in marks if abs(d[1] - by) < max(6, hh * 0.6) and d[0] > bx + w * 0.5]
        row = sorted(row, key=lambda d: d[0])[:4]
        if len(row) != 4:
            return None
        code = ''
        for d in row:
            dw, dh = cv2.boundingRect(d[3])[2:]
            code += 'I' if dw < 0.72 * dh else 'O'
        fill = ba / float(w * hh)
        if w / float(hh) > 1.45:
            shape = 'rect'
        elif fill < 0.65:
            shape = 'triangle'
        elif fill > 0.8:
            shape = 'square'
        else:
            shape = 'circle'
        res[shape] = (code[:2], code[2:])
    if len(res) != 4 or any(r not in ROWS or c not in COLS for r, c in res.values()):
        return None
    return res


class Nav:
    def __init__(self):
        self.x = self.z = self.vx = self.vz = 0.0
        self.tx = self.tz = 0.0
        self.f = 210.0
        self.yaw0 = auv.get_yaw()
        self.t_depth = 1.0
        self.hold = False
        self.max_v = 60.0
        self.vz_max = 0.6
        self.d_int = 0.0
        self.ddepth = 0.0
        self.prev_depth = auv.get_depth()
        self.prev_t = self.vt = time.time()
        self.img = None
        self.win = cv2.createHanningWindow((100, 80), cv2.CV_32F)
        self.win_c = cv2.createHanningWindow((120, 64), cv2.CV_32F)
        self.key = None
        self.ps = (0.0, 0.0)
        self.carrying = False

    def yaw(self):
        return wrap(auv.get_yaw() - self.yaw0)

    def alt(self):
        return max(0.15, FLOOR - auv.get_depth() + CAM_UP)

    def mpp(self, height=0.0):
        return max(0.05, self.alt() - height) / self.f

    def body_to_world(self, right, fwd):
        y = math.radians(self.yaw())
        return right * math.cos(y) + fwd * math.sin(y), -right * math.sin(y) + fwd * math.cos(y)

    def world_to_body(self, dx, dz):
        y = math.radians(self.yaw())
        return dx * math.cos(y) - dz * math.sin(y), dx * math.sin(y) + dz * math.cos(y)

    def px_to_world(self, u, v, height=0.0):
        m = self.mpp(height)
        dx, dz = self.body_to_world((u - 160.0) * m, (120.0 - v) * m + CAM_FWD)
        return self.x + dx, self.z + dz

    def world_to_px(self, x, z, height=0.0):
        m = self.mpp(height)
        r, f = self.world_to_body(x - self.x, z - self.z)
        return 160.0 + r / m, 120.0 - (f - CAM_FWD) / m

    def fix(self, lx, lz, u, v, height, alpha):
        px, pz = self.px_to_world(u, v, height)
        dx, dz = alpha * (lx - px), alpha * (lz - pz)
        self.x += dx
        self.z += dz
        if self.key:
            g, kx, kz, km, kyaw = self.key
            self.key = (g, kx + dx, kz + dz, km, kyaw)

    def new_key(self, g):
        self.key = (g, self.x, self.z, self.mpp(), self.yaw())
        self.ps = (0.0, 0.0)

    def odometry(self, img):
        g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (7, 7), 0)
        g = cv2.resize(g, (160, 120), interpolation=cv2.INTER_AREA).astype(np.float32)
        g = g[54:118, 20:140] if self.carrying else g[20:100, 30:130]
        if self.key is None or self.key[0].shape != g.shape:
            self.new_key(g)
            return
        kg, kx, kz, km, kyaw = self.key
        (sx, sy), resp = cv2.phaseCorrelate(kg, g, self.win_c if self.carrying else self.win)
        if resp < 0.08 or math.hypot(sx - self.ps[0], sy - self.ps[1]) > 5.0:
            self.new_key(g)
            return
        self.ps = (sx, sy)
        m = self.mpp()
        right, fwd = -2.0 * sx * m, 2.0 * sy * m
        if self.carrying:
            right *= 1.03
            fwd = (fwd + 52.0 * (m - km)) * 1.17
        y = math.radians(kyaw)
        self.x = kx + right * math.cos(y) + fwd * math.sin(y)
        self.z = kz - right * math.sin(y) + fwd * math.cos(y)
        if abs(sx) > 8 or abs(sy) > 8 or abs(wrap(self.yaw() - kyaw)) > 3 or abs(m / km - 1) > 0.03:
            self.new_key(g)

    def landmarks(self, img):
        if math.hypot(self.x - GRID[0], self.z - GRID[1]) < 1.6:
            mark, pos, size, height, alpha = find_green_square(img), GRID, 0.8, 0.01, 0.3
        elif math.hypot(self.x, self.z) < 1.0 and self.alt() > 0.9:
            mark, pos, size, height, alpha = find_green_circle(img), (0.0, 0.0), 0.7, 0.01, 0.3
            if mark and mark[2] <= 0.3 * self.f / self.alt():
                mark = None
        elif math.hypot(self.x - TABLE[0], self.z - TABLE[1]) < 1.4 and self.alt() > 1.3:
            mark, pos, size, height, alpha = find_canvas(img), TABLE, 0.8, 0.02, 0.2
            if mark and (mark[2] <= 8000 or touches_border(mark[3])):
                mark = None
        else:
            return
        if mark:
            px, pz = self.px_to_world(mark[0], mark[1], height)
            if math.hypot(px - pos[0], pz - pos[1]) < size:
                self.fix(pos[0], pos[1], mark[0], mark[1], height, alpha)

    def step(self):
        img = auv.get_image_bottom()
        t = time.time()
        new = img is not None and img is not self.img and img.size > 0
        if new:
            self.img = img
            ox, oz = self.x, self.z
            self.odometry(img)
            self.landmarks(img)
            dt = max(1e-3, t - self.vt)
            self.vt = t
            if dt < 0.3:
                self.vx = 0.75 * self.vx + 0.25 * (self.x - ox) / dt
                self.vz = 0.75 * self.vz + 0.25 * (self.z - oz) / dt

        d = auv.get_depth()
        dt = max(1e-3, t - self.prev_t)
        self.ddepth = 0.7 * self.ddepth + 0.3 * (d - self.prev_depth) / dt
        self.prev_depth, self.prev_t = d, t
        e = self.t_depth - d
        if abs(e) < 0.3:
            self.d_int = clamp(self.d_int + e * dt, 1.5)
        up = clamp(-((clamp(e, self.vz_max) - self.ddepth) * 160.0 + e * 40.0 + self.d_int * 20.0))
        auv.set_motor_power(2, up)
        auv.set_motor_power(3, up)

        fwd = right = 0.0
        if self.hold:
            r, f = self.world_to_body(self.tx - self.x, self.tz - self.z)
            vr, vf = self.world_to_body(self.vx, self.vz)
            fwd = clamp(f * 120.0 - vf * 80.0, self.max_v)
            right = clamp(r * 120.0 - vr * 80.0, self.max_v)
        turn = clamp(-self.yaw() * 1.2, 40)
        auv.set_motor_power(0, clamp(fwd + turn))
        auv.set_motor_power(1, clamp(fwd - turn))
        auv.set_motor_power(4, clamp(-right))
        return new

    def wait(self, sec):
        t_end = time.time() + sec
        while time.time() < t_end:
            self.step()
            time.sleep(0.01)

    def goto(self, x, z, depth, tol, timeout, max_v):
        self.tx, self.tz, self.t_depth, self.max_v = x, z, depth, max_v
        self.hold = True
        t_end = time.time() + timeout
        while time.time() < t_end:
            self.step()
            if math.hypot(self.tx - self.x, self.tz - self.z) < tol and abs(auv.get_depth() - depth) < 0.1 \
                    and math.hypot(self.vx, self.vz) < max(0.05, tol * 2):
                return
            time.sleep(0.01)

    def stop(self):
        for i in range(5):
            auv.set_motor_power(i, 0)


nav = Nav()


def servo(get_uv, target=(160, 120), height=0.0, tol=4, timeout=10.0):
    t_end = time.time() + timeout
    good = 0
    while time.time() < t_end:
        if not nav.step():
            time.sleep(0.005)
            continue
        uv = get_uv(nav.img)
        if uv is None:
            continue
        m = nav.mpp(height)
        dx, dz = nav.body_to_world((uv[0] - target[0]) * m, (target[1] - uv[1]) * m)
        nav.tx, nav.tz = nav.x + dx, nav.z + dz
        nav.hold = True
        if abs(uv[0] - target[0]) < tol and abs(uv[1] - target[1]) < tol:
            good += 1
            if good > 10:
                return True
        else:
            good = 0
    return False


def at_start(depth=2.8):
    nav.goto(0.0, -CAM_FWD, depth, 0.1, 25, 95)
    servo(find_green_circle, tol=6, timeout=4)
    c = find_green_circle(nav.img)
    if c:
        f = c[2] * (nav.alt() - 0.01) / 0.5
        if 40 < c[2] < 250 and 120 < f < 320:
            nav.f = (nav.f + f) / 2
        nav.fix(0.0, 0.0, c[0], c[1], 0.01, 1.0)


def read_table_mission():
    nav.goto(TABLE[0], TABLE[1] - CAM_FWD, 2.5, 0.1, 20, 95)
    votes = {}
    t_end = time.time() + 20
    while time.time() < t_end:
        servo(find_canvas, tol=6, timeout=1.0)
        c = find_canvas(nav.img)
        if c:
            nav.fix(TABLE[0], TABLE[1], c[0], c[1], 0.02, 0.5)
        r = read_table(nav.img)
        if r:
            key = tuple(sorted(r.items()))
            votes[key] = votes.get(key, 0) + 1
            if votes[key] >= 3:
                break
    return dict(max(votes, key=votes.get)) if votes else {}


def objects_in_frame():
    res = []
    for u, v, a, c in detect_objects(nav.img):
        x, z = nav.px_to_world(u, v, OBJ_H)
        if abs(x) < 0.8 and abs(z) < 0.8:
            res.append((x, z))
    return res


def grab(ox, oz, remaining):
    auv.open_grabber()
    nav.goto(ox, oz - GRAB_FWD, 3.3, 0.05, 10, 50)
    votes = {}
    for depth, tol, timeout in ((3.3, 4, 6), (3.55, 3, 7)):
        nav.t_depth = depth
        last = [nav.world_to_px(ox, oz, OBJ_H), None]

        def track(img):
            p = last[0]
            obs = detect_objects(img)
            if not obs:
                return None
            o = min(obs, key=lambda o: (o[0] - p[0]) ** 2 + (o[1] - p[1]) ** 2)
            if (o[0] - p[0]) ** 2 + (o[1] - p[1]) ** 2 > 3600:
                return None
            last[0], last[1] = o[:2], o
            return o

        tv = 120.0 - (GRAB_FWD - CAM_FWD) * nav.f / max(0.1, FLOOR - OBJ_H - depth + CAM_UP)
        servo(track, (160, tv), OBJ_H, tol, timeout)
        if last[1] is not None:
            if depth == 3.3:
                for _ in range(8):
                    nav.wait(0.05)
                    o = track(nav.img)
                    if o is not None:
                        s = classify_top(o[3])
                        votes[s] = votes.get(s, 0) + 1
            ox, oz = nav.px_to_world(last[1][0], last[1][1], OBJ_H)
    known = [s for s in sorted(votes, key=votes.get, reverse=True) if s in remaining]
    shape = known[0] if known else remaining[0]

    nav.tx, nav.tz = ox, oz - GRAB_FWD
    nav.vz_max = 0.15
    nav.t_depth = 3.74
    nav.wait(2.5)
    auv.close_grabber()
    nav.wait(1.3)
    nav.vz_max = 0.6
    nav.t_depth = 3.2
    nav.carrying = True
    nav.key = None
    nav.wait(1.5)
    ok = any(cv2.boundingRect(b[3])[1] <= 3 for b in blobs(mask_objects(nav.img)[:150], 700))
    if not ok:
        nav.carrying = False
        nav.key = None
        auv.open_grabber()
    return ok, shape


def deliver(cx, cz):
    nav.hold = True
    nav.t_depth = 2.3
    t_end = time.time() + 5
    while time.time() < t_end and auv.get_depth() > 2.45:
        nav.step()
        time.sleep(0.01)

    nav.goto(GRID[0], GRID[1] + 0.25 - CAM_FWD, 2.3, 0.15, 25, 95)
    t_end = time.time() + 3
    fixed = 0
    while time.time() < t_end:
        nav.wait(0.1)
        g = find_green_square(nav.img)
        if g:
            nav.fix(GRID[0], GRID[1], g[0], g[1], 0.01, 0.5)
            fixed += 1
            if fixed >= 6 and math.hypot(nav.vx, nav.vz) < 0.1:
                break

    nav.goto(cx, cz - GRAB_FWD, 2.3, 0.05, 15, 50)
    nav.vz_max = 0.4
    nav.goto(cx, cz - GRAB_FWD, 3.45, 0.05, 8, 40)
    auv.open_grabber()
    nav.wait(1.3)
    nav.carrying = False
    nav.key = None
    nav.vz_max = 0.6
    nav.t_depth = 2.8
    nav.wait(1.0)


def surface():
    at_start(2.5)
    nav.vz_max = 1.0
    nav.t_depth = -1.0
    nav.tx, nav.tz = 0.0, -CAM_FWD
    nav.hold = True
    t_end = time.time() + 20
    while time.time() < t_end:
        nav.step()
        if auv.get_depth() < 1.5:
            nav.hold = False
        time.sleep(0.01)
    nav.stop()


def mission():
    auv.open_grabber()
    nav.t_depth = 2.8
    nav.wait(0.5)
    at_start()
    table = read_table_mission()
    log('table', table)
    remaining = ['circle', 'square', 'rect', 'triangle']
    fails = 0
    cycle = 55.0
    while remaining and fails < 4 and elapsed() + cycle + 22 < 297:
        t_cycle = elapsed()
        lost = 0.0
        at_start()
        objs = objects_in_frame()
        if not objs:
            nav.t_depth = 2.4
            nav.wait(1.5)
            objs = objects_in_frame()
            if not objs:
                break
        ox, oz = min(objs, key=lambda p: math.hypot(p[0] - nav.x, p[1] - nav.z - GRAB_FWD))
        ok, shape = grab(ox, oz, remaining)
        if not ok:
            lost = elapsed() - t_cycle
            nav.t_depth = 3.0
            nav.wait(1.2)
            near = [p for p in objects_in_frame() if math.hypot(p[0] - ox, p[1] - oz) < 0.35]
            if near:
                ox, oz = min(near, key=lambda p: math.hypot(p[0] - ox, p[1] - oz))
                ok, shape = grab(ox, oz, remaining)
        log('grab', shape, ok)
        if not ok:
            fails += 1
            continue
        if shape not in table:
            table[shape] = next((r, c) for r in ROWS for c in COLS if (r, c) not in table.values())
        r, c = table[shape]
        deliver(COLS[c], ROWS[r])
        remaining.remove(shape)
        dur = max(30.0, elapsed() - t_cycle - lost)
        cycle = max((cycle + dur) / 2, dur)
        log('delivered', shape)
    surface()
    log('done')


try:
    mission()
finally:
    nav.stop()
