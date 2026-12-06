"""한글 겹침 키링용 슬라이드 프레임 (무접착 끼움식) - 도면/커팅 파일 생성기.

python3 generate.py  ->  index.html, cut_frame.svg/.dxf, cut_color.svg/.dxf

좌표계 (mm): X = 가로(오른쪽 +), Y = 세로(위 +), Z = 깊이(윗판 앞 모서리 0 -> 뒤 +)

접착제 없이 고정되는 원리
  * 모든 부품이 위아래(Y) 방향으로만 꽂힌다: 밑판(C) 구멍에 꽂고, 윗판(D) 구멍으로 덮는다.
  * 윗판/밑판은 앞판·뒷판보다 2mm 앞뒤로 나와(턱) 꼭지 구멍이 사방으로 막혀 있다 -> 앞뒤로 빠지지 않음.
  * 빗살 가이드(F)는 옆면에서 3mm 안쪽에 있어 구멍이 사방으로 막혀 있다 -> 옆으로 빠지지 않음.
  * 위아래로 벌어지는 것만 남는데, 실이 윗판 -> 아크릴 사이 틈 -> 밑판을 돌아 다시 올라오므로
    매달면 실이 밑판을 끌어올려 전체를 조인다.
"""
import math
import os
import numpy as np
import jamo

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ 치수
T = 3.0                  # 3T
W = H = 50.0             # 앞면 50 x 50 (고정)
LIP = 2.0                # 윗판/밑판 앞뒤 턱
SLOT, GAP = 3.0, 2.0     # 3/2/3/2/3
ZA = LIP                                   # 앞판 z 2..5
Z_SLOTS = [ZA + T + i * (SLOT + GAP) for i in range(3)]      # 5, 10, 15
Z_GAPS = [z + SLOT for z in Z_SLOTS[:2]]                      # 8, 13
ZB = Z_SLOTS[2] + SLOT                     # 뒷판 z 18..21
D = ZB + T + LIP                           # 23 전체 깊이
FX = [T, W - 2 * T]                        # 빗살 가이드 x 3..6 / 44..47 (옆면에서 3mm 안쪽)
BASE = 5.0                                 # 빗살 받침 높이 (y 3..8)
TABS_X = [(9, 17), (33, 41)]               # 앞/뒷판 위아래 꼭지
WIN, TAB = 8.0, 2.5                        # 창 34 x 34, 모서리 사각 돌기
HOLE_D = 2.0
HOLE_X = [W / 2 - 2.5, W / 2 + 2.5]        # 22.5, 27.5 (구멍 사이 3mm)
HOLE_Z = [g + GAP / 2 for g in Z_GAPS]     # 9, 14
CLR = 0.3
KERF = 0.0   # 끼움이 헐거우면 0.05~0.1 : 꼭지는 커지고 구멍은 작아짐

G_X0, G_X1 = T + CLR, W - T - CLR          # 3.3 .. 46.7  (43.4)
G_Y0, G_Y1 = T + 0.25, H - T - 0.25        # 3.25 .. 46.75 (43.5, 위아래 대칭)
NOTCH_X, NOTCH_Y = FX[0] + T + CLR, T + BASE + CLR   # 6.3, 8.3  (위 모서리도 같은 크기로 따냄)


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
    hs += [circle(x, z, HOLE_D / 2) for z in HOLE_Z for x in HOLE_X]
    return hs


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
    ("C", "밑판", "XZ", rect(0, 0, W, D), cap_holes(False), 0, 1, WHITE),
    ("D", "윗판", "XZ", rect(0, 0, W, D), cap_holes(True), H - T, 1, WHITE),
    ("F", "빗살 가이드 좌", "YZ", comb(), [], FX[0], 1, WHITE),
    ("F", "빗살 가이드 우", "YZ", comb(), [], FX[1], 1, WHITE),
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
    "한": (("ㅎ", None), ("ㅏ", None), ("ㄱ", rot180)),
    "글": (("ㄱ", None), ("ㅡ", None), ("ㄹ", None)),
    "닭": (("ㄷ", None), ("ㅏ", None), ("ㄺ", None)),
    "원": (("ㅇ", None), ("ㅝ", None), ("ㄱ", rot180)),
}
COLOR_PARTS = sample(SAMPLES["한"])
TEST = ("T", "끼움 테스트", "XY", rect(0, 0, 30, 12),
        [rect(3 + i * 9, 3, 3 + i * 9 + 6, 3 + w) for i, w in enumerate((2.9, 3.0, 3.1))], 0, 1, WHITE)
LABEL = {"빗살 가이드 좌": "(좌)", "빗살 가이드 우": "(우)", "끼움 테스트": "끼움 테스트 2.9/3.0/3.1"}

# 실 경로: 윗판 위 -> 아래로 -> 밑판 밑 -> 옆 구멍으로 올라옴 (틈마다 한 번씩)
_x1, _x2 = HOLE_X
_z1, _z2 = HOLE_Z
THREAD = [(_x1, H + 9, _z1), (_x1, H, _z1), (_x1, 0, _z1), (_x1, -0.6, _z1), (_x2, -0.6, _z1), (_x2, 0, _z1),
          (_x2, H, _z1), (_x2, H + 0.6, _z1), (_x2, H + 0.6, _z2), (_x2, H, _z2), (_x2, 0, _z2), (_x2, -0.6, _z2),
          (_x1, -0.6, _z2), (_x1, 0, _z2), (_x1, H, _z2), (_x1, H + 9, _z2)]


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
            x, y, rowh = gap, y + rowh + gap + 6, 0
        placed.append((p, x - a0, y - b0, w, h, x, y))
        x += w + gap
        rowh = max(rowh, h)
    return placed, y + rowh + gap


def cut_files(parts, fname, title, engrave=True, sw=200):
    placed, total_h = layout(parts, sheet_w=sw)
    total_h += 6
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
        els.append('<text x="%.2f" y="%.2f" font-size="3" fill="#999" font-family="sans-serif">%s %s</text>'
                   % (x, total_h - (y + h) - 1.2, pid, LABEL.get(name, "")))
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%.1fmm" viewBox="0 0 %d %.3f">\n'
           '<!-- %s | 빨강 = 외부 커팅 / 파랑 = 내부 커팅 (선 0.01) / 회색 글자 = 참고용, 가공 전 삭제 -->\n%s\n</svg>\n'
           % (sw, total_h, sw, total_h, title, "\n".join(els)))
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




CHAIN = [0, ZA, Z_SLOTS[0], Z_GAPS[0], Z_SLOTS[1], Z_GAPS[1], Z_SLOTS[2], ZB, ZB + T, D]   # 2/3/3/2/3/2/3/3/2


def front_view():
    s = Sheet(7)
    ox, oy = 70, 430
    s.P(color_blank(), ox, oy, "hid")
    s.P(window(), ox, oy, "glass")
    for x0, x1 in TABS_X:
        s.R(x0, 0, x1, T, ox, oy, "hid")
        s.R(x0, H - T, x1, H, ox, oy, "hid")
    s.R(0, 0, W, H, ox, oy)
    s.L(0, T, W, T, ox, oy, "o thin")
    s.L(0, H - T, W, H - T, ox, oy, "o thin")
    s.P(window(), ox, oy)
    for a, b in ENGRAVE:
        s.L(a[0], a[1], b[0], b[1], ox, oy, "eng")
    s.dimh(0, W, 0, 58, ox, oy)
    s.dimh(WIN, W - WIN, 0, 30, ox, oy)
    s.dimh(0, WIN, H, -26, ox, oy)
    s.dimh(0, T, H, -52, ox, oy)
    s.dimh(W - WIN - TAB, W - WIN, H, -26, ox, oy, tpos=W - WIN - TAB - 3)
    s.dimv(0, H, 0, -54, ox, oy)
    s.dimv(WIN, H - WIN, 0, -28, ox, oy)
    s.dimv(H - T, H, W, 26, ox, oy)
    s.dimv(0, T, W, 26, ox, oy)
    s.T(ox + W * s.s / 2, oy + 96, "앞면도 FRONT (뒷면 동일)", "vt")
    return s.svg(490, 545)


def top_view():
    s = Sheet(7)
    ox, oy = 70, 236
    # 위에서 본 모습: 가로 X, 세로 Z (앞 z=0 이 아래)
    s.R(0, 0, W, D, ox, oy)
    for hl in cap_holes(True):
        if len(hl) == 4:
            s.P(hl, ox, oy, "o tabend")
    for z in HOLE_Z:
        for x in HOLE_X:
            s.C(x, z, HOLE_D / 2, ox, oy)
    s.dimh(0, W, 0, 34, ox, oy)
    s.dimh(HOLE_X[0], HOLE_X[1], D, -22, ox, oy, txt="5")
    s.dimh(0, HOLE_X[0], D, -48, ox, oy)
    s.dimh(TABS_X[0][0], TABS_X[0][1], 0, 16, ox, oy)
    s.dimh(0, TABS_X[0][0], 0, 16, ox, oy)
    s.dimv(0, D, W, 56, ox, oy)
    for a, b in zip(CHAIN, CHAIN[1:]):
        s.dimv(a, b, W, 26, ox, oy)
    s.dimv(HOLE_Z[0], HOLE_Z[1], 0, -24, ox, oy, txt="5")
    s.T(ox + HOLE_X[1] * s.s + 30, oy - D * s.s - 38, "실 구멍 Ø2 × 4", "lbl", "start")
    s.el.append('<path class="lead" d="M%.1f,%.1fL%.1f,%.1f"/>' % (ox + HOLE_X[1] * s.s + 6, oy - HOLE_Z[1] * s.s - 6,
                                                                    ox + HOLE_X[1] * s.s + 28, oy - D * s.s - 42))
    s.T(ox + W * s.s / 2, oy + 76, "윗면도 TOP (네모 = 꼭지 끝, 밑면은 빗살 구멍만 다름)", "vt")
    return s.svg(540, 330)


def side_view():
    """오른쪽에서 본 모습: 가로 Z (앞 z=0 왼쪽), 세로 Y. 빗살 가이드가 3mm 안쪽에서 보인다."""
    s = Sheet(7)
    ox, oy = 76, 430
    for i, z0 in enumerate(Z_SLOTS):
        s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".55"/>' % (
            ox + z0 * s.s, oy - NOTCH_Y * s.s, SLOT * s.s, -(G_Y1 - NOTCH_Y) * s.s, -SLOT * s.s, COLORS[i]))
    s.P([(z, y) for z, y in comb() if True], ox, oy, "o comb")
    s.R(0, 0, D, T, ox, oy, "o cutf")
    s.R(0, H - T, D, H, ox, oy, "o cutf")
    s.R(ZA, T, ZA + T, H - T, ox, oy, "o cutf")
    s.R(ZB, T, ZB + T, H - T, ox, oy, "o cutf")
    s.chain_h(CHAIN, H, -26, ox, oy)
    s.dimh(0, D, 0, 34, ox, oy)
    s.dimv(0, H, D, 36, ox, oy)
    s.dimv(T, T + BASE, 0, -24, ox, oy)
    s.T(ox + D * s.s / 2, oy + 72, "옆면도 SIDE", "vt")
    s.T(ox + D * s.s / 2, oy + 92, "빗살 3mm 안쪽, 3 들어감 / 2 나옴", "lbl")
    return s.svg(290, 545)


def section_plan():
    """단면 B-B : 높이 30mm 수평 단면 - 계단 홈."""
    s = Sheet(7)
    ox, oy = 50, 226
    s.R(0, 0, W, D, ox, oy, "hid")
    for i, z0 in enumerate(Z_SLOTS):
        s.el.append('<path d="M%.1f,%.1fh%.1fv%.1fh%.1fZ" fill="%s" fill-opacity=".6" stroke="rgba(0,0,0,.4)" stroke-width=".8"/>' % (
            ox + G_X0 * s.s, oy - z0 * s.s, (G_X1 - G_X0) * s.s, -SLOT * s.s, -(G_X1 - G_X0) * s.s, COLORS[i]))
    s.R(0, ZA, W, ZA + T, ox, oy, "o cutf")
    s.R(0, ZB, W, ZB + T, ox, oy, "o cutf")
    for fx in FX:
        for g in Z_GAPS:
            s.R(fx, g, fx + T, g + GAP, ox, oy, "o comb")
    s.dimh(0, FX[0], D, -22, ox, oy)
    s.dimh(FX[0], FX[0] + T, D, -22, ox, oy)
    s.dimh(G_X0, G_X1, 0, 30, ox, oy, txt="컬러 아크릴 43.4")
    for a, b in zip(CHAIN, CHAIN[1:]):
        s.dimv(a, b, W, 26, ox, oy)
    s.T(ox + W * s.s / 2, oy + 72, "단면 B-B : 위에서 본 홈 (점선 = 윗판 외곽)", "vt")
    return s.svg(500, 310)


def blank_view():
    """자모 판 상세 (ㅂ 예시): 외곽, 5x5 칸, 가운데 다리."""
    s = Sheet(7.4)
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
    s.T(ox + w * s.s / 2, oy + 92, "자모 판 상세 (ㅂ 예시) · 5×5 칸 5.8mm", "vt")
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
    seams = '<path d="M0,%.1fH50M0,%.1fH50" stroke="#8a9399" stroke-width=".3"/>' % (H - T, T)
    return ('<figure class="cmp"><svg viewBox="0 0 50 50" xmlns="http://www.w3.org/2000/svg"><rect width="50" height="50" fill="#fff"/>'
            '<g style="isolation:isolate">%s</g>%s%s</svg><figcaption><b>%s</b> = %s</figcaption></figure>'
            % (layers, frame, seams, word, " + ".join("ㄴ" if xf else c for c, xf in SAMPLES[word])))


def guide_view():
    """5x5 기본 가이드: 판 외곽 + 창 + 칸 번호 + 치수."""
    s = Sheet(7.4)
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
    s.T(ox + w * s.s / 2, oy + 92, "5×5 기본 가이드 · 한 칸 5.8mm", "vt")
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
           '<text x="%.1f" y="5" font-size="3.2" fill="#666" font-family="sans-serif">5x5 가이드 · 칸 5.8mm · 판 43.4 x 43.5 · 3T</text>\n'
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


def main():
    guide_file()
    test = TEST
    frame_svg = cut_files(PARTS + [test], "cut_frame", "프레임: 백색 반투명 스리(무광) 아크릴 3T")
    sets = [("cut_choseong_blue", "초성 자음 - 파랑 컬러 아크릴 3T", jamo.CHOSEONG, COLORS[0]),
            ("cut_jungseong_yellow", "중성 모음 - 노랑 컬러 아크릴 3T", jamo.JUNGSEONG, COLORS[1]),
            ("cut_jongseong_red", "종성 자음·겹받침 - 빨강 컬러 아크릴 3T", jamo.CHOSEONG + jamo.GYEOPBATCHIM, COLORS[2])]
    previews = []
    for fname, title, group, col in sets:
        parts = []
        for ch, label, note in group:
            o, hs, _ = jamo_plate(ch)
            parts.append((label.replace(" ", ""), label, "XY", o, hs, 0, 1, col))
        svg = cut_files(parts, fname, title, sw=300)
        previews.append((fname, title, svg))

    all_parts = PARTS + COLOR_PARTS
    assembled = iso_svg(all_parts, scale=7.0, thread=THREAD)
    expl = []
    for p in all_parts:
        pid, name = p[0], p[1]
        expl.append({"A": (0, 0, -22), "B": (0, 0, 22), "C": (0, -14, 0), "D": (0, 24, 0)}.get(pid)
                    or ((-16 if "좌" in name else 16, 0, 0) if pid == "F" else (0, 92, 0)))
    exploded = iso_svg(all_parts, expl, scale=4.4)

    rows = [
        ("A", "앞판 (전통 문양)", "50 × 50", "1", "창 34×34 + 모서리 사각 돌기, 위아래 꼭지 2개씩"),
        ("B", "뒷판", "50 × 50", "1", "앞판과 같음"),
        ("C", "밑판", "50 × 23", "1", "꼭지 구멍 6, 실 구멍 Ø2 × 4"),
        ("D", "윗판", "50 × 23", "1", "꼭지 구멍 8, 실 구멍 Ø2 × 4"),
        ("F", "빗살 가이드", "13 × 50", "2", "받침 + 빗살 2개, 3/2/3/2/3 계단"),
        ("T", "끼움 테스트", "30 × 12", "1", "구멍 2.9 / 3.0 / 3.1, 먼저 잘라 끼움 확인"),
        ("초성", "파랑 자모 판", "43.4 × 43.5", "13", "ㄱ(ㄴ) ㄷ ㄹ ㅁ ㅂ ㅅ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ"),
        ("중성", "노랑 자모 판", "43.4 × 43.5", "17", "ㅏ(ㅓ) ㅑ(ㅕ) ㅗ(ㅜ) ㅛ(ㅠ) ㅡ ㅣ ㅐ ㅒ ㅔ ㅖ ㅘ ㅙ ㅚ ㅝ ㅞ ㅟ ㅢ"),
        ("종성", "빨강 자모 판", "43.4 × 43.5", "26", "초성 13 + 겹받침 ㄲ ㄳ ㄵ ㄶ ㄺ ㄻ ㄼ ㄽ ㄾ ㄿ ㅀ ㅄ ㅆ"),
    ]
    table = "".join('<tr><td class="pid">%s</td><td>%s</td><td class="num">%s</td><td class="num">%s</td><td>%s</td></tr>' % r for r in rows)

    cuts = "".join('<div class="card"><div class="row"><b>%s</b><button type="button" data-copy="%s">SVG 복사</button></div>'
                   '<div style="margin-top:10px">%s</div><script type="text/plain" id="%s">%s</script></div>'
                   % (t, n, flat_preview(sv), n, esc(sv)) for n, t, sv in [("cut_frame", "프레임 — 백색 반투명 스리 3T", frame_svg)] + previews)

    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    html = (tpl.replace("{{ASSEMBLED}}", assembled).replace("{{EXPLODED}}", exploded)
            .replace("{{FRONT}}", front_view()).replace("{{TOP}}", top_view()).replace("{{SIDE}}", side_view())
            .replace("{{BLANK}}", blank_view()).replace("{{SECB}}", section_plan())
            .replace("{{CHO}}", jamo_cards(jamo.CHOSEONG, COLORS[0], None))
            .replace("{{JUNG}}", jamo_cards(jamo.JUNGSEONG, COLORS[1], None))
            .replace("{{GYEOP}}", jamo_cards(jamo.GYEOPBATCHIM, COLORS[2], None))
            .replace("{{GUIDE}}", guide_view()).replace("{{EDBG}}", editor_bg())
            .replace("{{GRIDX}}", fmt(jamo.GX0)).replace("{{GRIDY}}", fmt(H - jamo.GY0 - jamo.GRID)).replace("{{CELL}}", fmt(jamo.CELL))
            .replace("{{COMPOSITES}}", "".join(composite(w) for w in SAMPLES))
            .replace("{{CUTS}}", cuts).replace("{{TABLE}}", table))
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("ok")


if __name__ == "__main__":
    main()
