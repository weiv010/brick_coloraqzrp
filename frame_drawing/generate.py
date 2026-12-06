"""한글 겹침 키링용 슬라이드 프레임 - 도면/커팅 파일 생성기.

python3 generate.py  ->  index.html, cut_frame.svg, cut_color.svg, cut_frame.dxf, cut_color.dxf

좌표계 (mm): X = 가로(오른쪽 +), Y = 세로(위 +), Z = 깊이(앞면 0 -> 뒤 +)
"""
import math
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ 치수
T = 3.0            # 프레임/컬러 아크릴 두께 3T
W = H = 50.0       # 앞면 50 x 50 (고정)
SLOT, GAP = 3.0, 2.0
INNER_D = SLOT * 3 + GAP * 2          # 13  (3/2/3/2/3)
D = T + INNER_D + T                    # 19  전체 깊이
Z_SLOTS = [T, T + SLOT + GAP, T + 2 * (SLOT + GAP)]          # 3, 8, 13
Z_GAPS = [T + SLOT, T + 2 * SLOT + GAP]                       # 6, 11
WIN = 7.0          # 앞/뒷판 창 여백  -> 창 36 x 36
TAB = 2.5          # 창 모서리 전통 문양 사각 돌기
ENG = 4.0          # 앞판 십자 각인선 위치
HOLE_D = 2.0
HOLE_X = [W / 2 - 2.5, W / 2 + 2.5]                          # 22.5, 27.5  (구멍 사이 3mm)
HOLE_Z = [g + GAP / 2 for g in Z_GAPS]                        # 7, 12      (아크릴 사이 2mm 틈 중앙)
CLR = 0.3          # 컬러 아크릴 좌우 공차(한쪽)
G_W = (W - 2 * T) - 2 * CLR                                   # 43.4
G_Y0 = 2 * T                                                  # 6  (받침 위)
G_H = (H - T) - G_Y0 - 0.5                                    # 40.5


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def window(m=WIN, t=TAB, size=W):
    a, b = m, size - m
    return [(a + t, a), (b - t, a), (b - t, a + t), (b, a + t), (b, b - t), (b - t, b - t), (b - t, b),
            (a + t, b), (a + t, b - t), (a, b - t), (a, a + t), (a + t, a + t)]


COMB = [(T, T), (T + INNER_D, T), (T + INNER_D, 2 * T), (Z_GAPS[1] + GAP, 2 * T), (Z_GAPS[1] + GAP, H - T),
        (Z_GAPS[1], H - T), (Z_GAPS[1], 2 * T), (Z_GAPS[0] + GAP, 2 * T), (Z_GAPS[0] + GAP, H - T),
        (Z_GAPS[0], H - T), (Z_GAPS[0], 2 * T), (T, 2 * T)]          # (z, y)  E자 빗살

WHITE = "#f4f6f7"
COLORS = ["#2f5bd3", "#c6d43c", "#ff6a2a"]

# 부품: (id, 이름, 평면, 외곽, 구멍들, 법선방향 시작, 수량, 색, 각인선)
PARTS = [
    ("A", "앞판 (전통 문양 프레임)", "XY", rect(0, 0, W, H), [window()], 0, 1, WHITE),
    ("B", "뒷판", "XY", rect(0, 0, W, H), [window()], D - T, 1, WHITE),
    ("C", "밑판", "XZ", rect(0, T, W, D - T), [], 0, 1, WHITE),
    ("D", "윗판 (실 구멍 4개)", "XZ", rect(0, T, W, D - T),
     [circle(x, z, HOLE_D / 2) for z in HOLE_Z for x in HOLE_X], H - T, 1, WHITE),
    ("E", "옆판 (좌)", "YZ", rect(T, T, D - T, H - T), [], 0, 1, WHITE),
    ("E", "옆판 (우)", "YZ", rect(T, T, D - T, H - T), [], W - T, 1, WHITE),
    ("F", "빗살 가이드 (좌)", "YZ", COMB, [], T, 1, WHITE),
    ("F", "빗살 가이드 (우)", "YZ", COMB, [], W - 2 * T, 1, WHITE),
    ("G", "바닥 받침", "XZ", rect(2 * T, T, W - 2 * T, D - T), [], T, 1, WHITE),
]
COLOR_PARTS = [("K%d" % (i + 1), "컬러 아크릴 %d" % (i + 1), "XY",
                rect(T + CLR, G_Y0, T + CLR + G_W, G_Y0 + G_H), [], Z_SLOTS[i], 1, COLORS[i]) for i in range(3)]


def to3d(plane, a, b, n):
    if plane == "XY":
        return (a, b, n)
    if plane == "XZ":
        return (a, n, b)
    return (n, b, a)  # YZ: a=z, b=y


def extrude(part, explode=(0, 0, 0)):
    pid, name, plane, outline, holes, n0, _q, col = part
    ex = np.array(explode, float)
    faces = []
    loops = [outline] + holes
    for n in (n0, n0 + T):
        faces.append(("cap", [[np.array(to3d(plane, a, b, n)) + ex for a, b in lp] for lp in loops], col))
    for lp in loops:
        for i in range(len(lp)):
            (a1, b1), (a2, b2) = lp[i], lp[(i + 1) % len(lp)]
            q = [to3d(plane, a1, b1, n0), to3d(plane, a2, b2, n0), to3d(plane, a2, b2, n0 + T), to3d(plane, a1, b1, n0 + T)]
            faces.append(("side", [[np.array(p) + ex for p in q]], col))
    return faces


# ------------------------------------------------------------------ 투상
def camera(yaw=32, pitch=-26):
    y, p = math.radians(yaw), math.radians(pitch)
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    return Rx @ Ry


def iso_svg(parts, explode=None, scale=6.0, pad=24, hide_ids=()):
    R = camera()
    proj = []
    c0 = np.array([W / 2, H / 2, D / 2])
    for i, p in enumerate(parts):
        ex = explode[i] if explode else (0, 0, 0)
        fs = extrude(p, ex)
        allv = [v for _k, lps, _c in fs for lp in lps for v in lp]
        pdepth = np.mean([(R @ (v - c0))[2] for v in allv])
        for kind, loops, col in fs:
            pts = [[R @ (v - c0) for v in lp] for lp in loops]
            depth = np.mean([q[2] for q in pts[0]])
            # 분해도: 부품 단위로 정렬, 조립도: 면 단위로 정렬
            proj.append(((pdepth, depth) if explode else (depth, 0), kind, pts, col))
    proj.sort(key=lambda f: (-f[0][0], -f[0][1]))  # 먼 것 먼저
    xs = [q[0] for f in proj for lp in f[2] for q in lp]
    ys = [q[1] for f in proj for lp in f[2] for q in lp]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = (x1 - x0) * scale + 2 * pad, (y1 - y0) * scale + 2 * pad
    out = []
    for depth, kind, pts, col in proj:
        d = ""
        for lp in pts:
            d += "M" + "L".join("%.1f,%.1f" % ((q[0] - x0) * scale + pad, (y1 - q[1]) * scale + pad) for q in lp) + "Z"
        white = col == WHITE
        op = (0.55 if kind == "cap" else 0.7) if white else (0.62 if kind == "cap" else 0.85)
        stroke = "#8a9399" if white else "rgba(0,0,0,.35)"
        out.append('<path d="%s" fill="%s" fill-opacity="%.2f" fill-rule="evenodd" stroke="%s" stroke-width=".8" stroke-linejoin="round"/>'
                   % (d, col, op, stroke))
    return '<svg viewBox="0 0 %.0f %.0f" xmlns="http://www.w3.org/2000/svg" role="img">%s</svg>' % (w, h, "".join(out))


# ------------------------------------------------------------------ 2D 정투상 도면 도우미
class Sheet:
    def __init__(self, s=7.0):
        self.s, self.el = s, []

    def P(self, pts, ox, oy, cls="o", close=True):
        d = "M" + "L".join("%.2f,%.2f" % (ox + a * self.s, oy - b * self.s) for a, b in pts) + ("Z" if close else "")
        self.el.append('<path class="%s" d="%s"/>' % (cls, d))

    def R(self, x0, y0, x1, y1, ox, oy, cls="o"):
        self.P(rect(x0, y0, x1, y1), ox, oy, cls)

    def C(self, cx, cy, r, ox, oy, cls="o"):
        self.el.append('<circle class="%s" cx="%.2f" cy="%.2f" r="%.2f"/>' % (cls, ox + cx * self.s, oy - cy * self.s, r * self.s))

    def L(self, a, b, c, d, ox, oy, cls="o"):
        self.P([(a, b), (c, d)], ox, oy, cls, close=False)

    def T(self, x, y, txt, cls="lbl", anchor="middle", rot=0):
        tr = ' transform="rotate(%d %.1f %.1f)"' % (rot, x, y) if rot else ""
        self.el.append('<text class="%s" x="%.1f" y="%.1f" text-anchor="%s"%s>%s</text>' % (cls, x, y, anchor, tr, txt))

    def dimh(self, a, b, y, off, ox, oy, txt=None, tpos=None):
        """수평 치수: 모델 x=a..b, 모델 기준 y, 화면 오프셋 off(px, +는 아래)"""
        s = self.s
        X1, X2, Y = ox + a * s, ox + b * s, oy - y * s
        Yd = Y + off
        self.el.append('<path class="ext" d="M%.1f,%.1fV%.1fM%.1f,%.1fV%.1f"/>' % (X1, Y + (3 if off > 0 else -3), Yd + (4 if off > 0 else -4),
                                                                              X2, Y + (3 if off > 0 else -3), Yd + (4 if off > 0 else -4)))
        self.el.append('<path class="dim" d="M%.1f,%.1fH%.1f" marker-start="url(#ar)" marker-end="url(#ar)"/>' % (X1, Yd, X2))
        tx = (X1 + X2) / 2 if tpos is None else ox + tpos * s
        self.T(tx, Yd - 4, txt or fmt(b - a), "dt")

    def dimv(self, a, b, x, off, ox, oy, txt=None, tpos=None):
        s = self.s
        Y1, Y2, X = oy - a * s, oy - b * s, ox + x * s
        Xd = X + off
        sg = 1 if off > 0 else -1
        self.el.append('<path class="ext" d="M%.1f,%.1fH%.1fM%.1f,%.1fH%.1f"/>' % (X + 3 * sg, Y1, Xd + 4 * sg, X + 3 * sg, Y2, Xd + 4 * sg))
        self.el.append('<path class="dim" d="M%.1f,%.1fV%.1f" marker-start="url(#ar)" marker-end="url(#ar)"/>' % (Xd, Y1, Y2))
        ty = (Y1 + Y2) / 2 if tpos is None else oy - tpos * s
        self.T(Xd - 5, ty, txt or fmt(b - a), "dt", rot=-90)

    def chain_h(self, cuts, y, off, ox, oy):
        for a, b in zip(cuts, cuts[1:]):
            self.dimh(a, b, y, off, ox, oy)

    def svg(self, w, h):
        defs = ('<defs><marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                '<path d="M0,2L5,5L0,8" fill="none" stroke="currentColor" stroke-width="1.2"/></marker></defs>')
        return '<svg class="dwg" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">%s%s</svg>' % (w, h, defs, "".join(self.el))


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def front_view():
    s = Sheet(7)
    ox, oy = 70, 430
    s.R(T + CLR, G_Y0, T + CLR + G_W, G_Y0 + G_H, ox, oy, "hid")          # 컬러 아크릴(숨은선)
    s.P(window(), ox, oy, "glass")
    s.R(0, 0, W, H, ox, oy)
    s.P(window(), ox, oy)
    for v in (ENG, W - ENG):
        s.L(v, 0, v, H, ox, oy, "eng")
        s.L(0, v, W, v, ox, oy, "eng")
    s.dimh(0, W, 0, 58, ox, oy)
    s.dimh(WIN, W - WIN, 0, 30, ox, oy)
    s.dimh(0, WIN, H, -26, ox, oy)
    s.dimh(0, ENG, H, -52, ox, oy, tpos=-3)
    s.dimh(W - WIN, W - WIN + TAB, H, -26, ox, oy, tpos=W - WIN + TAB + 3)
    s.dimv(0, H, 0, -54, ox, oy)
    s.dimv(WIN, H - WIN, 0, -28, ox, oy)
    s.T(ox + W * s.s / 2, oy + 96, "앞면도 FRONT  (뒷판 동일)", "vt")
    return s.svg(490, 545)


def top_view():
    s = Sheet(7)
    ox, oy = 70, 200
    # 위에서 본 모습: 가로 X, 세로 Z (앞면 z=0 이 아래)
    for i, z0 in enumerate(Z_SLOTS):
        s.R(T + CLR, z0, T + CLR + G_W, z0 + SLOT, ox, oy, "hid")
    s.R(0, 0, W, D, ox, oy)
    s.L(0, T, W, T, ox, oy, "o thin")
    s.L(0, D - T, W, D - T, ox, oy, "o thin")
    s.L(T, T, T, D - T, ox, oy, "o thin")
    s.L(W - T, T, W - T, D - T, ox, oy, "o thin")
    for z in HOLE_Z:
        for x in HOLE_X:
            s.C(x, z, HOLE_D / 2, ox, oy)
            s.L(x - 1.6, z, x + 1.6, z, ox, oy, "ctr")
            s.L(x, z - 1.6, x, z + 1.6, ox, oy, "ctr")
    s.dimh(0, W, 0, 34, ox, oy)
    s.dimh(HOLE_X[0], HOLE_X[1], D, -22, ox, oy, txt="5")
    s.dimh(0, HOLE_X[0], D, -48, ox, oy)
    s.dimv(0, D, W, 54, ox, oy)
    cuts = [0, T] + [T + v for v in (3, 5, 8, 10, 13)] + [D]
    for a, b in zip(cuts, cuts[1:]):
        s.dimv(a, b, W, 26, ox, oy)
    s.dimv(HOLE_Z[0], HOLE_Z[1], 0, -26, ox, oy, txt="5")
    s.T(ox + HOLE_X[1] * s.s + 34, oy - HOLE_Z[1] * s.s - 30, "실 구멍 Ø2 × 4", "lbl", "start")
    s.el.append('<path class="lead" d="M%.1f,%.1fL%.1f,%.1f"/>' % (ox + HOLE_X[1] * s.s + 6, oy - HOLE_Z[1] * s.s - 6,
                                                                    ox + HOLE_X[1] * s.s + 32, oy - HOLE_Z[1] * s.s - 26))
    s.T(ox + W * s.s / 2, oy + 72, "윗면도 TOP  (점선 = 안쪽 컬러 아크릴)", "vt")
    return s.svg(530, 290)


def side_view():
    s = Sheet(7)
    ox, oy = 76, 430
    s.R(0, 0, D, H, ox, oy)
    s.L(T, 0, T, H, ox, oy, "o thin")
    s.L(D - T, 0, D - T, H, ox, oy, "o thin")
    s.L(T, T, D - T, T, ox, oy, "o thin")
    s.L(T, H - T, D - T, H - T, ox, oy, "o thin")
    s.dimh(0, D, 0, 34, ox, oy)
    s.dimh(0, T, H, -24, ox, oy)
    s.dimh(D - T, D, H, -24, ox, oy)
    s.dimv(0, H, D, 36, ox, oy)
    s.dimv(H - T, H, 0, -24, ox, oy)
    s.dimv(0, T, 0, -24, ox, oy)
    s.T(ox + D * s.s / 2, oy + 72, "옆면도 SIDE", "vt")
    return s.svg(250, 545)


def section_side():
    """단면 A-A : 옆판을 걷어낸 상태로 빗살 가이드가 보이는 측면"""
    s = Sheet(7)
    ox, oy = 76, 430
    for i, z0 in enumerate(Z_SLOTS):
        s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".55"/>' % (
            ox + z0 * s.s, oy - G_Y0 * s.s, SLOT * s.s, -G_H * s.s, -SLOT * s.s, COLORS[i]))
    s.R(0, 0, T, H, ox, oy, "o cutf")
    s.R(D - T, 0, D, H, ox, oy, "o cutf")
    s.R(T, 0, D - T, T, ox, oy, "o cutf")
    s.R(T, H - T, D - T, H, ox, oy, "o cutf")
    s.P(COMB, ox, oy, "o comb")
    s.chain_h([0, T] + [T + v for v in (3, 5, 8, 10, 13)] + [D], H, -26, ox, oy)
    s.dimv(G_Y0, H - T, D, 36, ox, oy, txt="41 (슬롯 길이)")
    s.dimv(T, 2 * T, 0, -24, ox, oy)
    s.T(ox + D * s.s / 2, oy + 40, "단면 A-A : 옆판 제거", "vt")
    s.T(ox + D * s.s / 2, oy + 60, "3 들어감 / 2 나옴 계단", "lbl")
    return s.svg(250, 510)


def section_plan():
    """단면 B-B : 높이 30mm에서 수평으로 자른 평면 - 계단 홈이 가장 잘 보임"""
    s = Sheet(7)
    ox, oy = 50, 205
    for i, z0 in enumerate(Z_SLOTS):
        s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".6" stroke="rgba(0,0,0,.4)" stroke-width=".8"/>' % (
            ox + (T + CLR) * s.s, oy - z0 * s.s, G_W * s.s, -SLOT * s.s, -G_W * s.s, COLORS[i]))
    s.R(0, 0, W, T, ox, oy, "o cutf")
    s.R(0, D - T, W, D, ox, oy, "o cutf")
    s.R(0, T, T, D - T, ox, oy, "o cutf")
    s.R(W - T, T, W, D - T, ox, oy, "o cutf")
    for x0 in (T, W - 2 * T):
        for z in Z_GAPS:
            s.R(x0, z, x0 + T, z + GAP, ox, oy, "o comb")
    s.dimh(0, T, D, -22, ox, oy)
    s.dimh(T, 2 * T, D, -22, ox, oy)
    s.dimh(T + CLR, T + CLR + G_W, 0, 30, ox, oy, txt="컬러 아크릴 43.4")
    cuts = [0, T] + [T + v for v in (3, 5, 8, 10, 13)] + [D]
    for a, b in zip(cuts, cuts[1:]):
        s.dimv(a, b, W, 26, ox, oy)
    s.T(ox + W * s.s / 2, oy + 72, "단면 B-B : 위에서 본 홈 구조", "vt")
    return s.svg(500, 290)


# ------------------------------------------------------------------ 레이저 커팅 파일
def layout(parts, gap=4.0, sheet_w=200.0):
    """부품을 평면 그대로 펼쳐 배치. 반환: [(part, dx, dy, w, h)]"""
    placed, x, y, rowh = [], gap, gap, 0
    for p in parts:
        pts = p[3]
        a0, b0 = min(q[0] for q in pts), min(q[1] for q in pts)
        w, h = max(q[0] for q in pts) - a0, max(q[1] for q in pts) - b0
        if x + w + gap > sheet_w:
            x, y, rowh = gap, y + rowh + gap + 6, 0
        placed.append((p, x - a0, y - b0, w, h, x, y))
        x += w + gap
        rowh = max(rowh, h)
    return placed, y + rowh + gap


def cut_files(parts, fname, title, engrave=True):
    placed, total_h = layout(parts)
    sw = 200
    total_h += 6
    els, dxf = [], []
    for p, dx, dy, w, h, x, y in placed:
        pid, name, plane, outline, holes, *_ = p
        for lp in [outline] + holes:
            pts = [(a + dx, total_h - (b + dy)) for a, b in lp]   # SVG y 아래로
            els.append('<path d="M%sZ" fill="none" stroke="#ff0000" stroke-width="0.01"/>'
                       % "L".join("%.3f,%.3f" % q for q in pts))
            dxf.append(("CUT", [(a + dx, b + dy) for a, b in lp]))
        if engrave and pid == "A":
            for v in (ENG, W - ENG):
                for seg in (((v, 0), (v, H)), ((0, v), (W, v))):
                    (a1, b1), (a2, b2) = seg
                    els.append('<path d="M%.3f,%.3fL%.3f,%.3f" fill="none" stroke="#0000ff" stroke-width="0.01"/>'
                               % (a1 + dx, total_h - (b1 + dy), a2 + dx, total_h - (b2 + dy)))
                    dxf.append(("ENGRAVE", [(a1 + dx, b1 + dy), (a2 + dx, b2 + dy)]))
        els.append('<text x="%.2f" y="%.2f" font-size="3" fill="#999" font-family="sans-serif">%s %s</text>'
                   % (x, total_h - (y + h) - 1.2, pid, ("(좌)" if "좌" in name else "(우)" if "우" in name else "")))
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%.1fmm" viewBox="0 0 %d %.3f">\n'
           '<!-- %s | 빨강 = 커팅(0.01) / 파랑 = 각인 / 회색 글자 = 참고용, 가공 전 삭제 -->\n%s\n</svg>\n'
           % (sw, total_h, sw, total_h, title, "\n".join(els)))
    with open(os.path.join(HERE, fname + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    write_dxf(os.path.join(HERE, fname + ".dxf"), dxf)
    return svg


def write_dxf(path, items):
    """R12 DXF: 폐곡선/선분을 LINE 으로 기록 (레이어 CUT / ENGRAVE)."""
    out = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
           "0", "SECTION", "2", "ENTITIES"]
    for layer, pts in items:
        segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if len(pts) > 2 else [])
        for (x1, y1), (x2, y2) in segs:
            out += ["0", "LINE", "8", layer, "62", "1" if layer == "CUT" else "5",
                    "10", "%.4f" % x1, "20", "%.4f" % y1, "30", "0", "11", "%.4f" % x2, "21", "%.4f" % y2, "31", "0"]
    out += ["0", "ENDSEC", "0", "EOF"]
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def flat_preview(svg):
    """커팅 svg 를 웹 미리보기용으로 (선 굵게)."""
    body = svg.split("-->", 1)[1].rsplit("</svg>", 1)[0]
    vb = svg.split('viewBox="')[1].split('"')[0]
    body = body.replace('stroke-width="0.01"', 'stroke-width="0.35"')
    return '<svg viewBox="%s" xmlns="http://www.w3.org/2000/svg" class="cutsvg">%s</svg>' % (vb, body)


# ------------------------------------------------------------------ 실행
def main():
    frame_svg = cut_files(PARTS, "cut_frame", "프레임: 백색 반투명 아크릴 3T")
    color_svg = cut_files(COLOR_PARTS, "cut_color", "컬러 아크릴 3T 블랭크 (디자인은 이 외곽 안에서)", engrave=False)

    all_parts = PARTS + COLOR_PARTS
    assembled = iso_svg(all_parts, scale=7.2)
    ex = {"A": (0, 0, -22), "B": (0, 0, 22), "C": (0, -16, 0), "D": (0, 26, 0), "F": (0, 0, 0), "G": (0, -9, 0)}
    expl = []
    for p in all_parts:
        pid, name = p[0], p[1]
        if pid == "E":
            expl.append((-22 if "좌" in name else 22, 0, 0))
        elif pid == "F":
            expl.append((-10 if "좌" in name else 10, 0, 0))
        elif pid.startswith("K"):
            expl.append((0, 88, 0))
        else:
            expl.append(ex.get(pid, (0, 0, 0)))
    exploded = iso_svg(all_parts, expl, scale=4.6)

    rows = [
        ("A", "앞판 (전통 문양 프레임)", "50 × 50", "1", "창 36×36, 모서리 2.5 사각 돌기, 십자 각인선 4mm"),
        ("B", "뒷판", "50 × 50", "1", "앞판과 같은 창 (뒤로도 빛이 통과)"),
        ("C", "밑판", "50 × 13", "1", ""),
        ("D", "윗판", "50 × 13", "1", "Ø2 구멍 4개, 2×2 단추 배열, 구멍 사이 3mm"),
        ("E", "옆판", "13 × 44", "2", "좌·우 동일"),
        ("F", "빗살 가이드", "13 × 44", "2", "E자 모양, 3/2/3/2/3 계단 홈"),
        ("G", "바닥 받침", "38 × 13", "1", "컬러 아크릴이 얹히는 바닥"),
        ("K", "컬러 아크릴", "43.4 × 40.5 이내", "3", "3T 컬러, 한글 디자인은 이 외곽 안에서"),
    ]
    table = "".join('<tr><td class="pid">%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td><td>%s</td></tr>' % r for r in rows)

    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    html = (tpl.replace("{{ASSEMBLED}}", assembled).replace("{{EXPLODED}}", exploded)
            .replace("{{FRONT}}", front_view()).replace("{{TOP}}", top_view()).replace("{{SIDE}}", side_view())
            .replace("{{SECA}}", section_side()).replace("{{SECB}}", section_plan())
            .replace("{{CUTFRAME}}", flat_preview(frame_svg)).replace("{{CUTCOLOR}}", flat_preview(color_svg))
            .replace("{{TABLE}}", table)
            .replace("{{RAWFRAME}}", esc(frame_svg)).replace("{{RAWCOLOR}}", esc(color_svg)))
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("ok")


if __name__ == "__main__":
    main()
