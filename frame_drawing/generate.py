"""빛담 — 자모 판 3장을 담는 무접착 조립 큐브 (90mm) : 도면/커팅 파일 생성기.

python3 generate.py  ->  index.html, cut_*.svg/.dxf, guide_5x5.svg

좌표계 (mm): X = 가로(오른쪽 +), Y = 세로(위 +), Z = 깊이(앞판 앞 2mm 턱 끝 0 -> 뒤 +)

접착제 없이 고정되는 원리
  * 모든 부품이 위아래(Y) 방향으로만 꽂힌다: 밑판(C) 구멍에 꽂고, 윗판(D) 구멍으로 덮는다.
  * 윗판은 앞판·뒷판보다 2mm 앞뒤로 나와(턱) 꼭지 구멍이 사방으로 막혀 있다 -> 앞뒤로 빠지지 않음.
    밑판은 앞뒤로 10mm 더 나와 넘어짐 방지 받침이 된다.
  * 빗살 가이드(F)는 옆면에서 3mm 안쪽에 있어 구멍이 사방으로 막혀 있다 -> 옆으로 빠지지 않음.
  * 마지막으로 생쪽매듭 꽂이(K)를 앞쪽 틈에 꽂는다: 다리 2개가 윗판 -> 틈 -> 밑판 네모 구멍을 꿰어
    윗판과 밑판을 한 줄로 묶는다 (포크처럼).
"""
import math
import os
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
import jamo

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ 치수
T = 3.0                  # 3T
W = H = 90.0             # 앞면 90 x 90
SC = W / 50.0            # 50mm 시안 대비 배율 (1.8)
LIP = 2.0                # 윗판 앞뒤 턱
SLOT, GAP = 3.0, 3.0     # 3/3/3/3/3
ZA = LIP                                   # 앞판 z 2..5
Z_SLOTS = [ZA + T + i * (SLOT + GAP) for i in range(3)]      # 5, 11, 17
Z_GAPS = [z + SLOT for z in Z_SLOTS[:2]]                      # 8, 14
ZB = Z_SLOTS[2] + SLOT                     # 뒷판 z 20..23
D = ZB + T + LIP                           # 25 전체 깊이
BASE_EXT = 10.0                            # 밑판 앞뒤로 더 나온 받침 (넘어짐 방지)
FX = [T, W - 2 * T]                        # 빗살 가이드 x 3..6 / 84..87 (옆면에서 3mm 안쪽)
BASE = 8.0                                 # 빗살 받침 높이 (y 3..11)
TABS_X = [(16, 31), (59, 74)]              # 앞/뒷판 위아래 꼭지
WIN, TAB = 8.0 * SC, 2.5 * SC              # 창 61.2 x 61.2, 모서리 사각 돌기 4.5
PRONG = 3.0                                # 꽂이 다리 폭
PRONG_X = [9.0, W - 9.0 - PRONG]           # 9..12 / 78..81 (앞판 테두리 뒤에 숨음)
FORK_Z = Z_GAPS[0]                         # 앞쪽 틈 z 8..11
BAR = 5.0                                  # 꽂이 위 가로대 높이 (y 90..95)
CLR = 0.3
KERF = 0.0   # 끼움이 헐거우면 0.05~0.1 : 꼭지는 커지고 구멍은 작아짐

G_X0, G_X1 = T + CLR, W - T - CLR          # 3.3 .. 86.7  (83.4)
G_Y0, G_Y1 = T + 0.25, H - T - 0.25        # 3.25 .. 86.75 (83.5, 위아래 대칭)
NOTCH_X, NOTCH_Y = FX[0] + T + CLR, T + BASE + CLR   # 6.3, 11.3  (위 모서리도 같은 크기로 따냄)

jamo.configure(SC, W / 2)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def hole(x0, y0, x1, y1):
    k = KERF
    return rect(x0 + k, y0 + k, x1 - k, y1 - k)


def circle(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def window(m=WIN, t=TAB, size=W):
    a, b = m, size - m
    return [(a + t, a), (b - t, a), (b - t, a + t), (b, a + t), (b, b - t), (b - t, b - t), (b - t, b),
            (a + t, b), (a + t, b - t), (a, b - t), (a, a + t), (a + t, a + t)]


def plate_ab():
    """앞/뒷판: 본체 y 3..47, 위아래 꼭지 2개씩 (y 0..3, 47..50)."""
    k = KERF
    pts = [(0, T)]
    for x0, x1 in TABS_X:
        pts += [(x0 - k, T), (x0 - k, 0), (x1 + k, 0), (x1 + k, T)]
    pts += [(W, T), (W, H - T)]
    for x0, x1 in reversed(TABS_X):
        pts += [(x1 + k, H - T), (x1 + k, H), (x0 - k, H), (x0 - k, H - T)]
    pts += [(0, H - T)]
    return pts


def comb():
    """빗살 가이드 (z, y): 받침 + 빗살 2개, 아래 꼭지 1개, 빗살 끝이 윗판 구멍에 꽂힘."""
    k = KERF
    z0, z1 = Z_SLOTS[0], ZB
    g1, g2 = Z_GAPS
    return [(z0, T), (Z_SLOTS[1] - k, T), (Z_SLOTS[1] - k, 0), (Z_SLOTS[1] + SLOT + k, 0), (Z_SLOTS[1] + SLOT + k, T),
            (z1, T), (z1, T + BASE), (g2 + GAP + k, T + BASE), (g2 + GAP + k, H), (g2 - k, H), (g2 - k, T + BASE),
            (g1 + GAP + k, T + BASE), (g1 + GAP + k, H), (g1 - k, H), (g1 - k, T + BASE), (z0, T + BASE)]


def cap_holes(top):
    hs = []
    for z in (ZA, ZB):
        for x0, x1 in TABS_X:
            hs.append(hole(x0, z, x1, z + T))
    for fx in FX:
        if top:
            for g in Z_GAPS:
                hs.append(hole(fx, g, fx + T, g + GAP))
        else:
            hs.append(hole(fx, Z_SLOTS[1], fx + T, Z_SLOTS[1] + SLOT))
    for px in PRONG_X:                                       # 꽂이 다리 네모 구멍 3 x 3
        hs.append(hole(px, FORK_Z, px + PRONG, FORK_Z + GAP))
    return hs


KNOT_C = (W / 2, H + BAR + 12.0)   # 생쪽매듭 가운데


def knot_geom(c=KNOT_C):
    """생쪽매듭: 가운데 마름모(매듭) + 좌·우·위 고리 3개 + 아래 목. 고리 살 3mm."""
    cx, cy = c
    r_dia, ro, ri = 8.0, 6.0, 3.0
    dia = Polygon([(cx, cy - r_dia), (cx + r_dia, cy), (cx, cy + r_dia), (cx - r_dia, cy)])
    loops = []
    for dx, dy in ((-1, 0), (1, 0), (0, 1)):
        c = (cx + dx * (r_dia + 3), cy + dy * (r_dia + 3))
        loops.append(Point(c).buffer(ro, 64))
    neck = box(cx - 3, H + BAR - 1, cx + 3, cy - r_dia + 2)
    g = unary_union([dia, neck] + loops).buffer(1.0, join_style=1).buffer(-1.0, join_style=1)
    inner = [Point(cx + dx * (r_dia + 3), cy + dy * (r_dia + 3)).buffer(ri, 48) for dx, dy in ((-1, 0), (1, 0), (0, 1))]
    s3 = 3.0
    inner.append(Polygon([(cx, cy - s3), (cx + s3, cy), (cx, cy + s3), (cx - s3, cy)]))
    return g, unary_union(inner)


def fork(prong_x=PRONG_X, width=W):
    """생쪽매듭 꽂이 (XY 평면, 앞쪽 틈에 앞을 보고 꽂힘): 다리 2개 y 0..90 + 가로대 + 매듭."""
    k = KERF
    legs = [box(px - k, 0, px + PRONG + k, H + 0.5) for px in prong_x]
    bar = box(prong_x[0] - k, H, prong_x[-1] + PRONG + k, H + BAR)
    kg, kh = knot_geom((width / 2, KNOT_C[1]))
    g = unary_union(legs + [bar, kg])
    # 다리와 가로대가 만나는 안쪽 모서리만 둥글게 (R1)
    g = g.buffer(1.0, join_style=1).buffer(-1.0, join_style=1)
    g = g.intersection(box(-1, 0, width + 1, 999)).difference(kh).simplify(0.02)
    outer = [tuple(p) for p in list(g.exterior.coords)[:-1]]
    holes = [[tuple(p) for p in list(h.coords)[:-1]] for h in g.interiors]
    return outer, holes


FORK_OUT, FORK_HOLES = fork()
KNOT_TOP = max(y for _x, y in FORK_OUT)


def color_blank():
    """네 모서리를 모두 따내 상하·좌우 대칭: 뒤집어 끼워도 같은 자리에 들어감."""
    ty = H - NOTCH_Y
    return [(NOTCH_X, G_Y0), (W - NOTCH_X, G_Y0), (W - NOTCH_X, NOTCH_Y), (G_X1, NOTCH_Y), (G_X1, ty),
            (W - NOTCH_X, ty), (W - NOTCH_X, G_Y1), (NOTCH_X, G_Y1), (NOTCH_X, ty), (G_X0, ty),
            (G_X0, NOTCH_Y), (NOTCH_X, NOTCH_Y)]


ENGRAVE = []   # 각인 없음: 커팅은 외부(빨강) / 내부(파랑) 두 가지 색만 사용

WHITE = "#f4f6f7"
COLORS = ["#2f5bd3", "#c6d43c", "#ff6a2a"]

PARTS = [
    ("A", "앞판", "XY", plate_ab(), [window()], ZA, 1, WHITE),
    ("B", "뒷판", "XY", plate_ab(), [window()], ZB, 1, WHITE),
    ("C", "밑판 (받침)", "XZ", rect(0, -BASE_EXT, W, D + BASE_EXT), cap_holes(False), 0, 1, WHITE),
    ("D", "윗판", "XZ", rect(0, 0, W, D), cap_holes(True), H - T, 1, WHITE),
    ("F", "빗살 가이드 좌", "YZ", comb(), [], FX[0], 1, WHITE),
    ("F", "빗살 가이드 우", "YZ", comb(), [], FX[1], 1, WHITE),
    ("K", "생쪽매듭 꽂이", "XY", FORK_OUT, FORK_HOLES, FORK_Z, 1, WHITE),
]
COLOR_NAMES = ["초성 (파랑)", "중성 (노랑)", "종성 (빨강)"]


def rot180(pts):
    return [(W - x, H - y) for x, y in pts]


def mirror(pts):
    return [(W - x, y) for x, y in reversed(pts)]


def jamo_plate(ch, xf=None):
    o, hs, br = jamo.plate(color_blank(), ch)
    if xf:
        o, hs = xf(o), [xf(h) for h in hs]
    return o, hs, br


def sample(word):
    """예: (('ㅎ',None), ('ㅏ',None), ('ㄱ',rot180)) -> 3장 부품 리스트"""
    out = []
    for i, (ch, xf) in enumerate(word):
        o, hs, _ = jamo_plate(ch, xf)
        out.append(("K%d" % (i + 1), COLOR_NAMES[i], "XY", o, hs, Z_SLOTS[i], 1, COLORS[i]))
    return out


SAMPLES = {
    "빛": (("ㅂ", None), ("ㅣ", None), ("ㅊ", None)),
    "담": (("ㄷ", None), ("ㅏ", None), ("ㅁ", None)),
    "한": (("ㅎ", None), ("ㅏ", None), ("ㄱ", rot180)),
    "글": (("ㄱ", None), ("ㅡ", None), ("ㄹ", None)),
    "닭": (("ㄷ", None), ("ㅏ", None), ("ㄺ", None)),
    "원": (("ㅇ", None), ("ㅝ", None), ("ㄱ", rot180)),
}
COLOR_PARTS = sample(SAMPLES["한"])
TEST = ("T", "끼움 테스트", "XY", rect(0, 0, 30, 12),
        [rect(3 + i * 9, 3, 3 + i * 9 + 6, 3 + w) for i, w in enumerate((2.9, 3.0, 3.1))], 0, 1, WHITE)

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


def iso_svg(parts, explode=None, scale=6.0, pad=24, thread=None):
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
    if thread:
        pts = [R @ (np.array(p, float) - c0) for p in thread]
        d = "M" + "L".join("%.1f,%.1f" % ((q[0] - x0) * scale + pad, (y1 - q[1]) * scale + pad) for q in pts)
        out.append('<path d="%s" fill="none" stroke="#b3122e" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" opacity=".9"/>' % d)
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



# ------------------------------------------------------------------ 레이저 커팅 파일
def layout(parts, gap=4.0, sheet_w=200.0):
    """부품을 평면 그대로 펼쳐 배치. 반환: [(part, dx, dy, w, h)]"""
    placed, x, y, rowh = [], gap, gap, 0
    for p in parts:
        pts = p[3]
        a0, b0 = min(q[0] for q in pts), min(q[1] for q in pts)
        w, h = max(q[0] for q in pts) - a0, max(q[1] for q in pts) - b0
        if x + w + gap > sheet_w:
            x, y, rowh = gap, y + rowh + gap, 0
        placed.append((p, x - a0, y - b0, w, h, x, y))
        x += w + gap
        rowh = max(rowh, h)
    return placed, y + rowh + gap


CUT_STATS = {}


def cut_files(parts, fname, title, engrave=True, sw=200):
    placed, total_h = layout(parts, sheet_w=sw)
    sheet_w = max(x + w for _p, _dx, _dy, w, _h, x, _y in placed) + 4
    peri = lambda lp: sum(math.dist(lp[i], lp[(i + 1) % len(lp)]) for i in range(len(lp)))
    CUT_STATS[fname] = dict(n=len(parts), w=sheet_w, h=total_h,
                            outer=sum(peri(p[3]) for p in parts) / 1000, inner=sum(peri(h) for p in parts for h in p[4]) / 1000,
                            holes=sum(len(p[4]) for p in parts))
    els, dxf = [], []
    for p, dx, dy, w, h, x, y in placed:
        pid, name, plane, outline, holes, *_ = p
        for i, lp in enumerate([outline] + holes):
            pts = [(a + dx, total_h - (b + dy)) for a, b in lp]   # SVG y 아래로
            els.append('<path d="M%sZ" fill="none" stroke="%s" stroke-width="0.01"/>'
                       % ("L".join("%.3f,%.3f" % q for q in pts), "#ff0000" if i == 0 else "#0000ff"))
            dxf.append(("OUTER" if i == 0 else "INNER", [(a + dx, b + dy) for a, b in lp]))
        if engrave and pid == "A":
            for (a1, b1), (a2, b2) in ENGRAVE:
                els.append('<path d="M%.3f,%.3fL%.3f,%.3f" fill="none" stroke="#0000ff" stroke-width="0.01"/>'
                           % (a1 + dx, total_h - (b1 + dy), a2 + dx, total_h - (b2 + dy)))
                dxf.append(("ENGRAVE", [(a1 + dx, b1 + dy), (a2 + dx, b2 + dy)]))
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<svg xmlns="http://www.w3.org/2000/svg" width="%.1fmm" height="%.1fmm" viewBox="0 0 %.3f %.3f">\n'
           '<!-- %s | 빨강 = 외부 커팅 / 파랑 = 내부 커팅 (선 0.01, 단위 mm) -->\n%s\n</svg>\n'
           % (sheet_w, total_h, sheet_w, total_h, title, "\n".join(els)))
    with open(os.path.join(HERE, fname + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    write_dxf(os.path.join(HERE, fname + ".dxf"), dxf)
    return svg


def write_dxf(path, items):
    """R12 DXF: 폐곡선을 LINE 으로 기록 (레이어 OUTER=빨강 외부 / INNER=파랑 내부)."""
    out = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
           "0", "SECTION", "2", "ENTITIES"]
    for layer, pts in items:
        segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if len(pts) > 2 else [])
        for (x1, y1), (x2, y2) in segs:
            out += ["0", "LINE", "8", layer, "62", "1" if layer == "OUTER" else "5",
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




CHAIN = [0, ZA, Z_SLOTS[0], Z_GAPS[0], Z_SLOTS[1], Z_GAPS[1], Z_SLOTS[2], ZB, ZB + T, D]   # 2/3/3/3/3/3/3/3/2
PX = 350.0 / W          # 화면 px / mm (도면 크기는 50mm 시안과 같게)
FORK_POLY = Polygon(FORK_OUT, FORK_HOLES)


def _rings(g):
    out = []
    for p in (list(g.geoms) if hasattr(g, "geoms") else [g]):
        if p.is_empty:
            continue
        out.append([tuple(q) for q in list(p.exterior.coords)[:-1]])
        out += [[tuple(q) for q in list(h.coords)[:-1]] for h in p.interiors]
    return out


def front_view():
    s = Sheet(PX)
    ox, oy = 104, 540
    s.P(color_blank(), ox, oy, "hid")
    s.P(window(), ox, oy, "glass")
    for x0, x1 in TABS_X:
        s.R(x0, 0, x1, T, ox, oy, "hid")
        s.R(x0, H - T, x1, H, ox, oy, "hid")
    for px in PRONG_X:
        s.R(px, 0, px + PRONG, H, ox, oy, "hid")
    s.R(0, 0, W, H, ox, oy)
    s.L(0, T, W, T, ox, oy, "o thin")
    s.L(0, H - T, W, H - T, ox, oy, "o thin")
    s.P(window(), ox, oy)
    for r in _rings(FORK_POLY.intersection(box(-1, H, W + 1, 999))):
        s.P(r, ox, oy, "o comb")
    kx0 = min(x for x, y in FORK_OUT if y > H + BAR + 1)
    kx1 = max(x for x, y in FORK_OUT if y > H + BAR + 1)
    s.dimh(kx0, kx1, KNOT_TOP, -18, ox, oy)
    s.dimh(WIN, W - WIN, 0, 30, ox, oy)
    s.dimh(0, W, 0, 58, ox, oy)
    s.chain_h([0, PRONG_X[0], PRONG_X[0] + PRONG], 0, 86, ox, oy)
    s.chain_h([PRONG_X[1], PRONG_X[1] + PRONG, W], 0, 86, ox, oy)
    s.dimv(WIN, H - WIN, 0, -28, ox, oy)
    s.dimv(0, H, 0, -54, ox, oy)
    s.dimv(0, KNOT_TOP, 0, -80, ox, oy)
    s.dimv(0, T, W, 26, ox, oy)
    s.dimv(H - T, H, W, 26, ox, oy)
    s.dimv(0, WIN, W, 52, ox, oy)
    s.dimv(H, H + BAR, PRONG_X[1] + PRONG, 22, ox, oy)
    s.T(ox + W * s.s / 2, oy + 126, "앞면도 FRONT (뒷면 동일, 점선 = 숨은 꽂이 다리·자모 판)", "vt")
    return s.svg(540, 680)


def top_view():
    s = Sheet(PX)
    ox, oy = 104, 230
    # 위에서 본 모습: 가로 X, 세로 Z (앞 z=0 이 아래)
    s.R(0, -BASE_EXT, W, D + BASE_EXT, ox, oy)
    s.R(0, 0, W, D, ox, oy, "o cutf")
    for hl in cap_holes(True):
        s.P(hl, ox, oy, "o tabend")
    s.R(PRONG_X[0], FORK_Z, PRONG_X[1] + PRONG, FORK_Z + T, ox, oy, "o comb")
    s.dimh(0, W, -BASE_EXT, 34, ox, oy)
    s.dimh(0, PRONG_X[0], D + BASE_EXT, -22, ox, oy)
    s.dimh(PRONG_X[0], PRONG_X[1] + PRONG, D + BASE_EXT, -22, ox, oy, txt="꽂이 " + fmt(PRONG_X[1] + PRONG - PRONG_X[0]))
    s.dimv(-BASE_EXT, D + BASE_EXT, W, 62, ox, oy, txt="받침 " + fmt(D + 2 * BASE_EXT))
    for a, b in zip([-BASE_EXT, 0, D], [0, D, D + BASE_EXT]):
        s.dimv(a, b, W, 32, ox, oy)
    s.dimv(FORK_Z, FORK_Z + T, 0, -24, ox, oy, txt="3")
    s.T(ox + W * s.s / 2, oy + BASE_EXT * s.s + 76, "윗면도 TOP (회색 띠 = 꽂이 가로대, 바깥 = 받침 밑판)", "vt")
    return s.svg(540, 360)


def side_view():
    """오른쪽에서 본 모습: 가로 Z (앞 z=0 왼쪽), 세로 Y. 빗살 가이드가 3mm 안쪽에서 보인다."""
    s = Sheet(PX)
    ox, oy = 104, 540
    for i, z0 in enumerate(Z_SLOTS):
        s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".55"/>' % (
            ox + z0 * s.s, oy - NOTCH_Y * s.s, SLOT * s.s, -(G_Y1 - NOTCH_Y) * s.s, -SLOT * s.s, COLORS[i]))
    s.P(comb(), ox, oy, "o comb")
    s.R(FORK_Z, 0, FORK_Z + T, H, ox, oy, "hid")
    s.R(-BASE_EXT, 0, D + BASE_EXT, T, ox, oy, "o cutf")
    s.R(0, H - T, D, H, ox, oy, "o cutf")
    s.R(ZA, T, ZA + T, H - T, ox, oy, "o cutf")
    s.R(ZB, T, ZB + T, H - T, ox, oy, "o cutf")
    s.R(FORK_Z, H, FORK_Z + T, KNOT_TOP, ox, oy, "o comb")
    s.chain_h(CHAIN, 0, 26, ox, oy)
    s.dimh(-BASE_EXT, D + BASE_EXT, 0, 56, ox, oy)
    s.dimv(0, H, D + BASE_EXT, 30, ox, oy)
    s.dimv(0, KNOT_TOP, D + BASE_EXT, 58, ox, oy)
    s.dimv(T, T + BASE, -BASE_EXT, -22, ox, oy)
    s.T(ox + 12.5 * s.s, oy + 96, "옆면도 SIDE", "vt")
    s.T(ox + 12.5 * s.s, oy + 116, "3 들어감 / 3 나옴 · 꽂이는 앞쪽 틈", "lbl")
    return s.svg(330, 680)


def section_plan():
    """단면 B-B : 높이 45mm 수평 단면 - 계단 홈과 꽂이 다리."""
    s = Sheet(PX * 1.05)
    ox, oy = 50, 236
    s.R(0, -BASE_EXT, W, D + BASE_EXT, ox, oy, "hid")
    for i, z0 in enumerate(Z_SLOTS):
        s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".6" stroke="rgba(0,0,0,.4)" stroke-width=".8"/>' % (
            ox + G_X0 * s.s, oy - z0 * s.s, (G_X1 - G_X0) * s.s, -SLOT * s.s, -(G_X1 - G_X0) * s.s, COLORS[i]))
    s.R(0, ZA, W, ZA + T, ox, oy, "o cutf")
    s.R(0, ZB, W, ZB + T, ox, oy, "o cutf")
    for fx in FX:
        for g in Z_GAPS:
            s.R(fx, g, fx + T, g + GAP, ox, oy, "o comb")
    for px in PRONG_X:
        s.R(px, FORK_Z, px + PRONG, FORK_Z + T, ox, oy, "o comb")
    s.dimh(0, FX[0], D, -26, ox, oy)
    s.dimh(FX[0], FX[0] + T, D, -26, ox, oy)
    s.dimh(PRONG_X[0], PRONG_X[0] + PRONG, D, -26, ox, oy)
    s.dimh(G_X0, G_X1, 0, 34, ox, oy, txt="자모 판 " + fmt(G_X1 - G_X0))
    for a, b in zip(CHAIN, CHAIN[1:]):
        s.dimv(a, b, W, 26, ox, oy)
    s.T(ox + W * s.s / 2, oy + BASE_EXT * s.s + 70, "단면 B-B : 높이 45 수평 단면 (점선 = 받침 밑판)", "vt")
    return s.svg(500, 360)


def fork_view():
    """생쪽매듭 꽂이 상세."""
    s = Sheet(PX * 0.98)
    ox, oy = 70, 560
    s.P(FORK_OUT, ox, oy, "o cutout")
    for h in FORK_HOLES:
        s.P(h, ox, oy, "o cutin")
    s.L(0, H, W, H, ox, oy, "ctr")
    s.T(ox + W * s.s + 6, oy - H * s.s + 4, "윗판 윗면", "lbl", "start")
    s.L(0, T, W, T, ox, oy, "ctr")
    s.T(ox + W * s.s + 6, oy - T * s.s + 4, "밑판 윗면", "lbl", "start")
    kx0 = min(x for x, y in FORK_OUT if y > H + BAR + 1)
    kx1 = max(x for x, y in FORK_OUT if y > H + BAR + 1)
    s.dimh(PRONG_X[0], PRONG_X[1] + PRONG, 0, 30, ox, oy)
    s.dimh(PRONG_X[0], PRONG_X[0] + PRONG, 0, 58, ox, oy)
    s.dimh(PRONG_X[1], PRONG_X[1] + PRONG, 0, 58, ox, oy)
    s.dimh(kx0, kx1, KNOT_TOP, -18, ox, oy)
    s.dimv(0, H, PRONG_X[0], -26, ox, oy)
    s.dimv(H, H + BAR, PRONG_X[0], -26, ox, oy)
    s.dimv(0, KNOT_TOP, PRONG_X[0], -54, ox, oy)
    s.T(ox + (PRONG_X[0] + PRONG_X[1]) / 2 * s.s, oy + 100, "생쪽매듭 꽂이 K (3T, 다리 폭 3)", "vt")
    return s.svg(500, 680)


def blank_view():
    """자모 판 상세 (ㅂ 예시): 외곽, 5x5 칸, 가운데 다리."""
    s = Sheet(7.4 / SC)
    ox, oy = 70, 430
    o, hs, _ = jamo_plate("ㅂ")
    d = "M" + "L".join("%.1f,%.1f" % (ox + (x - G_X0) * s.s, oy - (y - G_Y0) * s.s) for x, y in o) + "Z"
    for h in hs:
        d += "M" + "L".join("%.1f,%.1f" % (ox + (x - G_X0) * s.s, oy - (y - G_Y0) * s.s) for x, y in h) + "Z"
    s.el.append('<path d="%s" fill="#2f5bd3" fill-opacity=".28" fill-rule="evenodd"/>' % d)
    sh = lambda pts: [(x - G_X0, y - G_Y0) for x, y in pts]
    g0x, g0y = jamo.GX0 - G_X0, jamo.GY0 - G_Y0
    for k in range(6):
        s.L(g0x + k * jamo.CELL, g0y, g0x + k * jamo.CELL, g0y + jamo.GRID, ox, oy, "ctr")
        s.L(g0x, g0y + k * jamo.CELL, g0x + jamo.GRID, g0y + k * jamo.CELL, ox, oy, "ctr")
    s.P(sh(window()), ox, oy, "hid")
    s.P(sh(o), ox, oy, "o cutout")
    for h in hs:
        s.P(sh(h), ox, oy, "o cutin")
    w, h = G_X1 - G_X0, G_Y1 - G_Y0
    nx, ny = NOTCH_X - G_X0, NOTCH_Y - G_Y0
    s.dimh(0, w, 0, 50, ox, oy)
    s.dimh(g0x, g0x + jamo.GRID, 0, 26, ox, oy)
    s.dimh(g0x, g0x + jamo.CELL, h, -24, ox, oy)
    bx = jamo.CX - G_X0
    s.dimh(bx - jamo.BRIDGE / 2, bx + jamo.BRIDGE / 2, h, -48, ox, oy, txt="다리 2", tpos=bx + 6)
    s.dimh(0, nx, h, -24, ox, oy)
    s.dimv(0, h, 0, -50, ox, oy)
    s.dimv(g0y, g0y + jamo.GRID, 0, -26, ox, oy)
    s.dimv(0, ny, w, 26, ox, oy, txt=fmt(ny))
    s.T(ox + w * s.s / 2, oy + 92, "자모 판 상세 (ㅂ 예시) · 5×5 칸 %smm" % fmt(jamo.CELL), "vt")
    return s.svg(470, 545)


def plate_svg(o, hs, color, view=(G_X0 - 1, G_Y0 - 1, G_X1 + 1, G_Y1 + 1), win=True):
    x0, y0, x1, y1 = view
    f = lambda pts: "M" + "L".join("%.2f,%.2f" % (x - x0, y1 - y) for x, y in pts) + "Z"
    d = f(o) + "".join(f(h) for h in hs)
    out = '<path d="%s" fill="%s" fill-opacity=".85" fill-rule="evenodd" stroke="#e0261b" stroke-width=".35"/>' % (d, color)
    out += "".join('<path d="%s" fill="none" stroke="#1f4fd6" stroke-width=".35"/>' % f(h) for h in hs)
    if win:
        out += '<path d="%s" fill="none" stroke="currentColor" stroke-width=".3" stroke-dasharray="1.2 .8" opacity=".6"/>' % f(window())
    return '<svg viewBox="0 0 %.2f %.2f" xmlns="http://www.w3.org/2000/svg">%s</svg>' % (x1 - x0, y1 - y0, out)


def jamo_cards(group, color, ch_note_map):
    cards = []
    for ch, label, note in group:
        o, hs, br = jamo_plate(ch)
        extra = "가운데 다리" if br else ""
        sub = " · ".join(t for t in (note, extra) if t)
        cards.append('<figure class="jc">%s<figcaption><b>%s</b><span>%s</span></figcaption></figure>'
                     % (plate_svg(o, hs, color), label, sub or "&nbsp;"))
    return "".join(cards)


def composite(word):
    """앞에서 본 모습: 3장을 겹쳐 빛에 비춘 색 (multiply)."""
    parts = sample(SAMPLES[word])
    x0, y0, x1, y1 = 0, 0, W, H
    f = lambda pts: "M" + "L".join("%.2f,%.2f" % (x - x0, y1 - y) for x, y in pts) + "Z"
    layers = ""
    for pid, name, plane, o, hs, z, q, col in reversed(parts):
        layers += '<path d="%s" fill="%s" fill-opacity=".78" fill-rule="evenodd" style="mix-blend-mode:multiply"/>' % (
            f(o) + "".join(f(h) for h in hs), col)
    frame = '<path d="%s%s" fill="#f4f6f7" fill-rule="evenodd" stroke="#8a9399" stroke-width=".4"/>' % (f(rect(0, 0, W, H)), f(window()))
    seams = '<path d="M0,%.1fH%gM0,%.1fH%g" stroke="#8a9399" stroke-width=".5"/>' % (H - T, W, T, W)
    return ('<figure class="cmp"><svg viewBox="0 0 %g %g" xmlns="http://www.w3.org/2000/svg"><rect width="%g" height="%g" fill="#fff"/>'
            '<g style="isolation:isolate">%s</g>%s%s</svg><figcaption><b>%s</b> = %s</figcaption></figure>'
            % (W, H, W, H, layers, frame, seams, word, " + ".join("ㄴ" if xf else c for c, xf in SAMPLES[word])))


def guide_view():
    """5x5 기본 가이드: 판 외곽 + 창 + 칸 번호 + 치수."""
    s = Sheet(7.4 / SC)
    ox, oy = 70, 440
    sh = lambda pts: [(x - G_X0, y - G_Y0) for x, y in pts]
    g0x, g0y = jamo.GX0 - G_X0, jamo.GY0 - G_Y0
    C = jamo.CELL
    s.P(sh(color_blank()), ox, oy, "o cutout")
    s.P(sh(window()), ox, oy, "hid")
    for k in range(6):
        s.L(g0x + k * C, g0y, g0x + k * C, g0y + jamo.GRID, ox, oy, "o thin")
        s.L(g0x, g0y + k * C, g0x + jamo.GRID, g0y + k * C, ox, oy, "o thin")
    s.L(jamo.CX - G_X0, g0y - 2, jamo.CX - G_X0, g0y + jamo.GRID + 2, ox, oy, "ctr")
    for k in range(5):
        s.T(ox + (g0x + (k + .5) * C) * s.s, oy - (g0y + jamo.GRID) * s.s - 8, str(k + 1), "lbl")
        s.T(ox + (g0x - 2.2) * s.s, oy - (g0y + jamo.GRID - (k + .5) * C) * s.s + 5, str(k + 1), "lbl")
    w, h = G_X1 - G_X0, G_Y1 - G_Y0
    s.dimh(0, w, 0, 50, ox, oy)
    s.dimh(g0x, g0x + jamo.GRID, 0, 26, ox, oy)
    s.dimh(0, g0x, h, -24, ox, oy)
    s.dimh(g0x, g0x + C, h, -48, ox, oy)
    s.dimv(0, h, 0, -50, ox, oy)
    s.dimv(0, g0y, w, 26, ox, oy)
    s.dimv(g0y, g0y + jamo.GRID, w, 52, ox, oy)
    s.T(ox + w * s.s / 2, oy + 92, "5×5 기본 가이드 · 한 칸 %smm" % fmt(jamo.CELL), "vt")
    return s.svg(500, 555)


def guide_file():
    """1:1 인쇄/디자인용 가이드 SVG (mm). 빨강 = 외부 커팅선, 회색 = 칸(가공 안 함)."""
    pad = 6
    W0, H0 = G_X1 - G_X0 + 2 * pad, G_Y1 - G_Y0 + 2 * pad + 8
    f = lambda pts: "M" + "L".join("%.3f,%.3f" % (x - G_X0 + pad, G_Y1 - y + pad + 8) for x, y in pts) + "Z"
    C, gx, gy = jamo.CELL, jamo.GX0, jamo.GY0
    lines = []
    for k in range(6):
        lines.append(f([(gx + k * C, gy), (gx + k * C, gy + jamo.GRID)])[:-1])
        lines.append(f([(gx, gy + k * C), (gx + jamo.GRID, gy + k * C)])[:-1])
    half = f([(jamo.CX, gy - 1.5), (jamo.CX, gy + jamo.GRID + 1.5)])[:-1]
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" viewBox="0 0 %.3f %.3f">\n'
           '<!-- 5x5 자모 가이드 (1:1). 빨강 = 판 외곽(외부 커팅) / 회색 = 칸 안내선(가공 안 함) / 점선 = 앞판 창. '
           '글자 획은 칸을 채워 그리고 파랑(#0000ff)으로 바꾸면 내부 커팅. 갇혀서 떨어질 부분은 2mm 이상 다리를 남길 것. -->\n'
           '<text x="%.1f" y="5" font-size="3.2" fill="#666" font-family="sans-serif">5x5 가이드 · 칸 '+fmt(jamo.CELL)+'mm · 판 '+fmt(G_X1-G_X0)+' x '+fmt(G_Y1-G_Y0)+' · 3T</text>\n'
           '<path d="%s" fill="none" stroke="#ff0000" stroke-width="0.01"/>\n'
           '<path d="%s" fill="none" stroke="#999" stroke-width="0.2" stroke-dasharray="1 0.7"/>\n'
           '<path d="%s" fill="none" stroke="#bbb" stroke-width="0.15"/>\n'
           '<path d="%s" fill="none" stroke="#ddd" stroke-width="0.15" stroke-dasharray="0.6 0.6"/>\n'
           '</svg>\n') % (W0, H0, W0, H0, pad, f(color_blank()), f(window()), "".join(lines), half)
    with open(os.path.join(HERE, "guide_5x5.svg"), "w", encoding="utf-8") as fh:
        fh.write(svg)
    return svg


def editor_bg():
    """편집기 배경: 판 + 창 (가이드 좌표 = 판 중심 기준 50x50)."""
    f = lambda pts: "M" + "L".join("%.2f,%.2f" % (x, H - y) for x, y in pts) + "Z"
    return ('<path d="%s" fill="#2f5bd3" fill-opacity=".85"/><path d="%s" fill="none" stroke="#fff" stroke-width=".3" stroke-dasharray="1 .7" opacity=".7"/>'
            % (f(color_blank()), f(window())))


# ------------------------------------------------------------------ 2음절 연결형 (가로 2칸)
PITCH = 84.0                               # 두 칸 간격: 판 83.4 + 0.6 (자모 판은 1음절과 같은 판)
W2 = PITCH + W                             # 174
FX2 = [FX[0], FX[1], PITCH + FX[0], PITCH + FX[1]]   # 3, 84, 87, 168 (가운데 2개는 등을 맞댐)
TABS2 = TABS_X + [(a + PITCH, b + PITCH) for a, b in TABS_X]
PRONG2 = [PRONG_X[0], PITCH + PRONG_X[1]]  # 9..12 / 162..165


def shift(pts, dx):
    return [(x + dx, y) for x, y in pts]


def plate_ab2():
    k = KERF
    pts = [(0, T)]
    for x0, x1 in TABS2:
        pts += [(x0 - k, T), (x0 - k, 0), (x1 + k, 0), (x1 + k, T)]
    pts += [(W2, T), (W2, H - T)]
    for x0, x1 in reversed(TABS2):
        pts += [(x1 + k, H - T), (x1 + k, H), (x0 - k, H), (x0 - k, H - T)]
    pts += [(0, H - T)]
    return pts


def comb_holes2(z0, z1):
    """빗살 구멍: 가운데 두 장은 붙어 있어 한 구멍(6 x 3)으로."""
    return [hole(FX2[0], z0, FX2[0] + T, z1), hole(FX2[1], z0, FX2[2] + T, z1), hole(FX2[3], z0, FX2[3] + T, z1)]


def cap_holes2(top):
    hs = [hole(x0, z, x1, z + T) for z in (ZA, ZB) for x0, x1 in TABS2]
    if top:
        for g in Z_GAPS:
            hs += comb_holes2(g, g + GAP)
    else:
        hs += comb_holes2(Z_SLOTS[1], Z_SLOTS[1] + SLOT)
    hs += [hole(px, FORK_Z, px + PRONG, FORK_Z + GAP) for px in PRONG2]
    return hs


FORK2_OUT, FORK2_HOLES = fork(PRONG2, W2)
WIN2 = [window(), shift(window(), PITCH)]
PARTS2 = [
    ("A", "앞판 2칸", "XY", plate_ab2(), WIN2, ZA, 1, WHITE),
    ("B", "뒷판 2칸", "XY", plate_ab2(), WIN2, ZB, 1, WHITE),
    ("C", "밑판 2칸 (받침)", "XZ", rect(0, -BASE_EXT, W2, D + BASE_EXT), cap_holes2(False), 0, 1, WHITE),
    ("D", "윗판 2칸", "XZ", rect(0, 0, W2, D), cap_holes2(True), H - T, 1, WHITE),
] + [("F", "빗살 가이드 %d" % (i + 1), "YZ", comb(), [], fx, 1, WHITE) for i, fx in enumerate(FX2)] + [
    ("K", "생쪽매듭 꽂이 2칸", "XY", FORK2_OUT, FORK2_HOLES, FORK_Z, 1, WHITE)]


def sample2(w1, w2):
    out = sample(SAMPLES[w1])
    for pid, name, plane, o, hs, z, q, col in sample(SAMPLES[w2]):
        out.append((pid, name, plane, shift(o, PITCH), [shift(h, PITCH) for h in hs], z, q, col))
    return out


def duo_front():
    s = Sheet(PX)
    ox, oy = 104, 540
    for dx in (0, PITCH):
        s.P(shift(color_blank(), dx), ox, oy, "hid")
        s.P(shift(window(), dx), ox, oy, "glass")
    for x0, x1 in TABS2:
        s.R(x0, 0, x1, T, ox, oy, "hid")
        s.R(x0, H - T, x1, H, ox, oy, "hid")
    for px in PRONG2:
        s.R(px, 0, px + PRONG, H, ox, oy, "hid")
    s.R(0, 0, W2, H, ox, oy)
    s.L(0, T, W2, T, ox, oy, "o thin")
    s.L(0, H - T, W2, H - T, ox, oy, "o thin")
    for wpts in WIN2:
        s.P(wpts, ox, oy)
    poly = Polygon(FORK2_OUT, FORK2_HOLES)
    for r in _rings(poly.intersection(box(-1, H, W2 + 1, 999))):
        s.P(r, ox, oy, "o comb")
    s.dimh(0, W2, 0, 58, ox, oy)
    s.dimh(WIN, W - WIN, 0, 30, ox, oy)
    s.dimh(W - WIN, PITCH + WIN, 0, 30, ox, oy)
    s.dimh(PITCH + WIN, W2 - WIN, 0, 30, ox, oy)
    s.chain_h([0, PRONG2[0], PRONG2[0] + PRONG], 0, 86, ox, oy)
    s.chain_h([PRONG2[1], PRONG2[1] + PRONG, W2], 0, 86, ox, oy)
    s.dimv(WIN, H - WIN, 0, -28, ox, oy)
    s.dimv(0, H, 0, -54, ox, oy)
    s.dimv(0, KNOT_TOP, 0, -80, ox, oy)
    s.dimv(0, T, W2, 26, ox, oy)
    s.dimv(H - T, H, W2, 26, ox, oy)
    s.T(ox + W2 * s.s / 2, oy + 126, "앞면도 FRONT — 2음절 연결형 (뒷면 동일)", "vt")
    return s.svg(int(104 + W2 * PX + 70), 680)


def duo_top():
    s = Sheet(PX)
    ox, oy = 104, 230
    s.R(0, -BASE_EXT, W2, D + BASE_EXT, ox, oy)
    s.R(0, 0, W2, D, ox, oy, "o cutf")
    for hl in cap_holes2(True):
        s.P(hl, ox, oy, "o tabend")
    s.R(PRONG2[0], FORK_Z, PRONG2[1] + PRONG, FORK_Z + T, ox, oy, "o comb")
    s.dimh(0, W2, -BASE_EXT, 34, ox, oy)
    s.dimh(FX2[1], FX2[2] + T, D + BASE_EXT, -22, ox, oy, txt="가운데 빗살 2장 6", tpos=FX2[1] + 20)
    for a, b in zip([-BASE_EXT, 0, D], [0, D, D + BASE_EXT]):
        s.dimv(a, b, W2, 32, ox, oy)
    s.dimv(-BASE_EXT, D + BASE_EXT, W2, 62, ox, oy, txt="받침 " + fmt(D + 2 * BASE_EXT))
    s.T(ox + W2 * s.s / 2, oy + BASE_EXT * s.s + 76, "윗면도 TOP — 2음절 연결형", "vt")
    return s.svg(int(104 + W2 * PX + 110), 360)


def duo_section():
    s = Sheet(PX)
    ox, oy = 60, 220
    s.R(0, -BASE_EXT, W2, D + BASE_EXT, ox, oy, "hid")
    for dx in (0, PITCH):
        for i, z0 in enumerate(Z_SLOTS):
            s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".6" stroke="rgba(0,0,0,.4)" stroke-width=".8"/>' % (
                ox + (G_X0 + dx) * s.s, oy - z0 * s.s, (G_X1 - G_X0) * s.s, -SLOT * s.s, -(G_X1 - G_X0) * s.s, COLORS[i]))
    s.R(0, ZA, W2, ZA + T, ox, oy, "o cutf")
    s.R(0, ZB, W2, ZB + T, ox, oy, "o cutf")
    for fx in FX2:
        for g in Z_GAPS:
            s.R(fx, g, fx + T, g + GAP, ox, oy, "o comb")
    for px in PRONG2:
        s.R(px, FORK_Z, px + PRONG, FORK_Z + T, ox, oy, "o comb")
    s.dimh(G_X0, G_X1, 0, 30, ox, oy, txt="판 " + fmt(G_X1 - G_X0))
    s.dimh(G_X1, G_X0 + PITCH, D, -24, ox, oy, txt="판 사이 " + fmt(G_X0 + PITCH - G_X1), tpos=G_X1 + 16)
    s.dimh(G_X0 + PITCH, G_X1 + PITCH, 0, 30, ox, oy, txt="판 " + fmt(G_X1 - G_X0))
    s.T(ox + W2 * s.s / 2, oy + BASE_EXT * s.s + 66, "단면 B-B : 높이 45 — 가운데 빗살 2장이 두 칸을 나눔", "vt")
    return s.svg(int(60 + W2 * PX + 40), 330)


def duo_composite(w1, w2):
    parts = sample2(w1, w2)
    x0, y0, x1, y1 = 0, 0, W2, H
    f = lambda pts: "M" + "L".join("%.2f,%.2f" % (x - x0, y1 - y) for x, y in pts) + "Z"
    layers = "".join('<path d="%s" fill="%s" fill-opacity=".78" fill-rule="evenodd" style="mix-blend-mode:multiply"/>'
                     % (f(o) + "".join(f(h) for h in hs), col) for _p, _n, _pl, o, hs, _z, _q, col in reversed(parts))
    frame = '<path d="%s%s%s" fill="#f4f6f7" fill-rule="evenodd" stroke="#8a9399" stroke-width=".4"/>' % (f(rect(0, 0, W2, H)), f(WIN2[0]), f(WIN2[1]))
    return ('<figure class="cmp" style="grid-column:span 2"><svg viewBox="0 0 %g %g" xmlns="http://www.w3.org/2000/svg"><rect width="%g" height="%g" fill="#fff"/>'
            '<g style="isolation:isolate">%s</g>%s</svg><figcaption><b>%s%s</b> — 2음절 연결형 앞모습</figcaption></figure>'
            % (W2, H, W2, H, layers, frame, w1, w2))


def duo_build():
    """2음절 연결형: (html 조각 dict, 커팅 svg)."""
    svg = cut_files(PARTS2, "cut_frame_duo", "빛담 2음절 연결형 프레임: 백색 반투명 스리(무광) 아크릴 3T", sw=380)
    allp = PARTS2 + sample2("빛", "담")
    assembled = iso_svg(allp, scale=3.2)
    expl = []
    for p in allp:
        pid = p[0]
        if pid == "F":
            i = int(p[1].split()[-1]) - 1
            expl.append(((-30, 0, 0), (0, 0, 0), (0, 0, 0), (30, 0, 0))[i])
        else:
            expl.append({"A": (0, 0, -38), "B": (0, 0, 38), "C": (0, -26, 0), "D": (0, 44, 0), "K": (0, 96, 0)}.get(pid, (0, 0, 0)))
    exploded = iso_svg(allp, expl, scale=2.2)
    return dict(assembled=assembled, exploded=exploded, front=duo_front(), top=duo_top(), sec=duo_section(),
                cmp=duo_composite("빛", "담")), svg


def main():
    guide_file()
    frame_svg = cut_files(PARTS + [TEST], "cut_frame", "빛담 프레임: 백색 반투명 스리(무광) 아크릴 3T", sw=300)
    sets = [("cut_choseong_blue", "초성 자음 - 파랑 컬러 아크릴 3T", jamo.CHOSEONG, COLORS[0]),
            ("cut_jungseong_yellow", "중성 모음 - 노랑 컬러 아크릴 3T", jamo.JUNGSEONG, COLORS[1]),
            ("cut_jongseong_red", "종성 자음·겹받침 - 빨강 컬러 아크릴 3T", jamo.CHOSEONG + jamo.GYEOPBATCHIM, COLORS[2])]
    previews = []
    for fname, title, group, col in sets:
        parts = []
        for ch, label, note in group:
            o, hs, _ = jamo_plate(ch)
            parts.append((label.replace(" ", ""), label, "XY", o, hs, 0, 1, col))
        svg = cut_files(parts, fname, title, sw=540)
        previews.append((fname, title, svg))

    all_parts = PARTS + COLOR_PARTS
    assembled = iso_svg(all_parts, scale=3.9)
    expl = []
    for p in all_parts:
        pid, name = p[0], p[1]
        expl.append({"A": (0, 0, -38), "B": (0, 0, 38), "C": (0, -26, 0), "D": (0, 44, 0), "K": (0, 96, 0)}.get(pid)
                    or ((-28 if "좌" in name else 28, 0, 0) if pid == "F" else (0, 0, 0)))
    exploded = iso_svg(all_parts, expl, scale=2.5)

    duo, duo_svg = duo_build()
    all_svg = cut_files(PARTS + [TEST] + PARTS2, "cut_frame_all",
                        "빛담 프레임 전체 (큐브 + 2음절 연결형): 백색 반투명 스리(무광) 아크릴 3T", sw=420)
    peri = lambda lp: sum(math.dist(lp[i], lp[(i + 1) % len(lp)]) for i in range(len(lp)))
    cut_len = lambda parts: sum(peri(p[3]) + sum(peri(h) for h in p[4]) for p in parts) / 1000
    area = lambda parts: sum(Polygon(p[3]).area for p in parts) / 100
    cmp_rows = [("1음절 큐브 × 2", len(PARTS) * 2, cut_len(PARTS) * 2, area(PARTS) * 2),
                ("2음절 연결형 × 1", len(PARTS2), cut_len(PARTS2), area(PARTS2))]
    duo_cmp = "".join('<tr><td>%s</td><td class="num">%d개</td><td class="num">%.2f m</td><td class="num">%.0f cm²</td></tr>' % r for r in cmp_rows)
    print("duo 비교", cmp_rows)
    kw2 = fmt(max(x for x, y in FORK2_OUT) - min(x for x, y in FORK2_OUT))
    duo_rows = [
        ("A", "앞판 2칸", "%s × 90" % fmt(W2), "1", "창 61.2 × 2, 위아래 꼭지 4개씩"),
        ("B", "뒷판 2칸", "%s × 90" % fmt(W2), "1", "앞판과 같음"),
        ("C", "밑판 2칸 (받침)", "%s × %s" % (fmt(W2), fmt(D + 2 * BASE_EXT)), "1", "꼭지 구멍 8 + 빗살 구멍 3 + 꽂이 구멍 2"),
        ("D", "윗판 2칸", "%s × %s" % (fmt(W2), fmt(D)), "1", "꼭지 구멍 8 + 빗살 구멍 6 + 꽂이 구멍 2"),
        ("F", "빗살 가이드", "15 × 90", "4", "1음절과 같은 부품. 가운데 2장은 등을 맞대고 섬"),
        ("K", "생쪽매듭 꽂이 2칸", "%s × %s" % (kw2, fmt(KNOT_TOP)), "1", "다리 2개(폭 3) + 가로대 %s" % fmt(PRONG2[1] + PRONG - PRONG2[0])),
        ("판", "자모 판", "83.4 × 83.5", "6", "1음절 큐브와 같은 판 (칸마다 파랑·노랑·빨강 3장)"),
    ]
    duo_table = "".join('<tr><td class="pid">%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td><td>%s</td></tr>' % r for r in duo_rows)

    pw, ph = fmt(G_X1 - G_X0), fmt(G_Y1 - G_Y0)
    kw = fmt(max(x for x, y in FORK_OUT) - min(x for x, y in FORK_OUT))
    rows = [
        ("A", "앞판 (전통 문양 창)", "90 × 90", "1", "창 %s × %s + 모서리 사각 돌기, 위아래 꼭지 2개씩" % (fmt(W - 2 * WIN), fmt(W - 2 * WIN))),
        ("B", "뒷판", "90 × 90", "1", "앞판과 같음"),
        ("C", "밑판 (넘어짐 방지 받침)", "90 × %s" % fmt(D + 2 * BASE_EXT), "1", "앞뒤 10mm 더 나옴, 꼭지 구멍 6 + 꽂이 구멍 2"),
        ("D", "윗판", "90 × %s" % fmt(D), "1", "꼭지 구멍 8 + 꽂이 구멍 2 (3 × 3 네모)"),
        ("F", "빗살 가이드", "15 × 90", "2", "받침 + 빗살 2개, 3/3/3/3/3 계단"),
        ("K", "생쪽매듭 꽂이", "%s × %s" % (kw, fmt(KNOT_TOP)), "1", "다리 2개(폭 3) + 가로대 + 생쪽매듭, 앞쪽 틈에 꽂음"),
        ("T", "끼움 테스트", "30 × 12", "1", "구멍 2.9 / 3.0 / 3.1, 먼저 잘라 끼움 확인"),
        ("초성", "파랑 자모 판", "%s × %s" % (pw, ph), "13", "ㄱ(ㄴ) ㄷ ㄹ ㅁ ㅂ ㅅ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ"),
        ("중성", "노랑 자모 판", "%s × %s" % (pw, ph), "17", "ㅏ(ㅓ) ㅑ(ㅕ) ㅗ(ㅜ) ㅛ(ㅠ) ㅡ ㅣ ㅐ ㅒ ㅔ ㅖ ㅘ ㅙ ㅚ ㅝ ㅞ ㅟ ㅢ"),
        ("종성", "빨강 자모 판", "%s × %s" % (pw, ph), "26", "초성 13 + 겹받침 ㄲ ㄳ ㄵ ㄶ ㄺ ㄻ ㄼ ㄽ ㄾ ㄿ ㅀ ㅄ ㅆ"),
    ]
    table = "".join('<tr><td class="pid">%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td><td>%s</td></tr>' % r for r in rows)

    names = {"cut_frame_all": "프레임 전체 (큐브 + 연결형) — 백색 스리 3T", "cut_frame": "프레임 — 백색 반투명 스리 3T", "cut_frame_duo": "2음절 연결형 프레임 — 백색 반투명 스리 3T", "cut_choseong_blue": "초성 — 파랑 3T",
             "cut_jungseong_yellow": "중성 — 노랑 3T", "cut_jongseong_red": "종성 — 빨강 3T"}
    stat_rows = "".join('<tr><td>%s</td><td class="num">%d</td><td class="num">%s × %s</td><td class="num">%.1f m</td><td class="num">%.1f m (%d개)</td></tr>'
                        % (names[k], v["n"], fmt(v["w"]), fmt(v["h"]), v["outer"], v["inner"], v["holes"]) for k, v in CUT_STATS.items())
    for k, v in CUT_STATS.items():
        print("%-22s 부품 %2d  시트 %s x %s  외부 %.2fm  내부 %.2fm (%d)" % (k, v["n"], fmt(v["w"]), fmt(v["h"]), v["outer"], v["inner"], v["holes"]))

    st = {k: CUT_STATS[k] for k in ("cut_frame_all", "cut_choseong_blue", "cut_jungseong_yellow", "cut_jongseong_red")}
    tot_o = sum(v["outer"] for v in st.values())
    tot_i = sum(v["inner"] for v in st.values())
    line = lambda k, label: "- %s : %d개 (배치 약 %s × %smm)" % (label, st[k]["n"], fmt(round(st[k]["w"])), fmt(round(st[k]["h"])))
    sms = "\n".join([
        "안녕하세요. 아크릴 레이저 커팅 견적 문의드립니다.",
        "원판 구매와 커팅을 함께 맡기고 싶습니다.",
        "",
        "[수량]",
        "시제품 (부품마다 1개씩 커팅)",
        "",
        "[소재 · 모두 3T]",
        line("cut_frame_all", "백색 반투명 스리(무광) 아크릴"),
        "  (큐브형 프레임 1세트 + 2음절 연결형 프레임 1세트 + 끼움 테스트 조각)",
        line("cut_choseong_blue", "파랑 컬러 아크릴"),
        line("cut_jungseong_yellow", "노랑 컬러 아크릴"),
        line("cut_jongseong_red", "빨강 컬러 아크릴"),
        "총 %d개 부품" % sum(v["n"] for v in st.values()),
        "",
        "[커팅]",
        "- 외부 약 %.0fm / 내부 약 %.0fm (내부 구멍 %d개)" % (tot_o, tot_i, sum(v["holes"] for v in st.values())),
        "- 각인 없음, 커팅만",
        "- 파일: SVG, DXF (1:1, mm)",
        "  빨강(OUTER) = 외부 커팅 / 파랑(INNER) = 내부 커팅",
        "",
        "[확인 부탁드립니다]",
        "1. 원판 + 커팅 견적 (소재별로 나눠서)",
        "2. 제작 기간",
        "3. 레이저 커팅 공차(커프)와 3T 원판의 실제 두께",
        "   (3mm 홈에 3T 판을 끼우는 조립 구조입니다)",
        "4. 파랑·노랑·빨강 컬러 아크릴 색상 선택지 (색상표나 품번)",
        "5. 최소 주문 금액과 택배비",
        "6. 보호필름을 붙인 채로 받을 수 있는지",
        "",
        "파일은 회신 주시는 곳으로 보내드리겠습니다.",
        "감사합니다.",
    ])
    with open(os.path.join(HERE, "quote_sms.txt"), "w", encoding="utf-8") as f:
        f.write(sms + "\n")

    cuts = "".join('<div class="card"><div class="row"><b>%s</b><button type="button" data-copy="%s">SVG 복사</button></div>'
                   '<div style="margin-top:10px">%s</div><script type="text/plain" id="%s">%s</script></div>'
                   % (t, n, flat_preview(sv), n, esc(sv)) for n, t, sv in [("cut_frame", "프레임 — 백색 반투명 스리 3T", frame_svg)] + previews
                   + [("cut_frame_duo", "2음절 연결형 프레임 — 백색 반투명 스리 3T", duo_svg)])

    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    html = (tpl.replace("{{ASSEMBLED}}", assembled).replace("{{EXPLODED}}", exploded)
            .replace("{{FRONT}}", front_view()).replace("{{TOP}}", top_view()).replace("{{SIDE}}", side_view())
            .replace("{{BLANK}}", blank_view()).replace("{{SECB}}", section_plan()).replace("{{FORK}}", fork_view())
            .replace("{{CHO}}", jamo_cards(jamo.CHOSEONG, COLORS[0], None))
            .replace("{{JUNG}}", jamo_cards(jamo.JUNGSEONG, COLORS[1], None))
            .replace("{{GYEOP}}", jamo_cards(jamo.GYEOPBATCHIM, COLORS[2], None))
            .replace("{{GUIDE}}", guide_view()).replace("{{EDBG}}", editor_bg()).replace("{{W}}", fmt(W))
            .replace("{{GRIDX}}", fmt(jamo.GX0)).replace("{{GRIDY}}", fmt(H - jamo.GY0 - jamo.GRID)).replace("{{CELL}}", fmt(jamo.CELL))
            .replace("{{COMPOSITES}}", "".join(composite(w) for w in SAMPLES))
            .replace("{{CUTS}}", cuts).replace("{{TABLE}}", table).replace("{{STATS}}", stat_rows)
            .replace("{{DUO_ASSEMBLED}}", duo["assembled"]).replace("{{DUO_EXPLODED}}", duo["exploded"])
            .replace("{{DUO_FRONT}}", duo["front"]).replace("{{DUO_TOP}}", duo["top"]).replace("{{DUO_SEC}}", duo["sec"])
            .replace("{{DUO_CMP}}", duo["cmp"]).replace("{{DUO_TABLE}}", duo_table).replace("{{DUO_COMPARE}}", duo_cmp).replace("{{SMS}}", esc(sms)))
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("ok")


if __name__ == "__main__":
    main()
