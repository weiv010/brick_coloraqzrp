"""컬러 아크릴 자모 판: 5x5 칸 글자를 판에 뚫는다(스텐실).

- 글자 획 = 내부 커팅(구멍). 빛이 글자 모양으로 통과한다.
- 가운데가 떨어져 나갈 글자(ㅁ ㅂ ㅇ ㅍ 등)는 갇힌 부분 가운데에 세로 다리(BRIDGE mm)를 남긴다.
  ㅎ의 동그라미는 가운데를 일부러 떨어뜨려 꽉 찬 타원 구멍으로 만든다.
- ㅅ ㅈ ㅊ 은 대각선 획.
- 이중모음·겹받침은 빈 칸 없이 붙이고, 획이 맞닿는 곳에 세로 칸막이(BRIDGE mm 재료선)를 남겨 나눈다.
- 판 외곽은 위아래·좌우 대칭이라 앞뒤로 돌리거나 위아래로 뒤집어 끼울 수 있다.
"""
from shapely.geometry import Polygon, LineString, Point, box
from shapely.affinity import scale as sscale
from shapely.ops import unary_union

CELL = 5.8                 # 한 칸 (5칸 = 29mm, 창 34mm 안)
GRID = 5 * CELL
CX = CY = 25.0             # 판(=창) 중심
GX0, GY0 = CX - GRID / 2, CY - GRID / 2
BRIDGE = 2.0               # 세로 다리 폭 (2mm 이상)
HGAP = 1.5                 # ㅎ 가로획과 타원 사이 재료
MINI_LW = 3.0              # 겹받침용 좁은 ㅍ 기둥 폭


def configure(scale, center):
    """프레임 크기에 맞춰 칸 크기를 바꾼다 (기준: 50mm 프레임에서 칸 5.8mm). 다리 폭은 2mm 그대로."""
    global CELL, GRID, CX, CY, GX0, GY0, HGAP, MINI_LW
    CELL = round(5.8 * scale, 2)
    GRID = 5 * CELL
    CX = CY = center
    GX0, GY0 = CX - GRID / 2, CY - GRID / 2
    HGAP = 1.5 * scale
    MINI_LW = 3.0 * scale

# 위 행부터. '#' = 획(구멍). 칸 수는 행 길이로 정해진다.
PIX = {
    "ㄱ": ["#####", "....#", "....#", "....#", "....#"],
    "ㄴ": ["#....", "#....", "#....", "#....", "#####"],
    "ㄷ": ["#####", "#....", "#....", "#....", "#####"],
    "ㄹ": ["#####", "....#", "#####", "#....", "#####"],
    "ㅁ": ["#####", "#...#", "#...#", "#...#", "#####"],
    "ㅂ": ["#...#", "#...#", "#####", "#...#", "#####"],
    "ㅋ": ["#####", "....#", "#####", "....#", "....#"],
    "ㅌ": ["#####", "#....", "#####", "#....", "#####"],
    "ㅍ": ["#####", ".#.#.", ".#.#.", ".#.#.", "#####"],
    # 모음
    "ㅏ": [".#...", ".#...", ".###.", ".#...", ".#..."],
    "ㅑ": [".#...", ".###.", ".#...", ".###.", ".#..."],
    "ㅗ": [".....", "..#..", "..#..", "#####", "....."],
    "ㅛ": [".....", ".#.#.", ".#.#.", "#####", "....."],
    "ㅡ": [".....", ".....", "#####", ".....", "....."],
    "ㅣ": ["..#..", "..#..", "..#..", "..#..", "..#.."],
    "ㅐ": [".#.#.", ".#.#.", ".###.", ".#.#.", ".#.#."],
    "ㅒ": [".#.#.", ".###.", ".#.#.", ".###.", ".#.#."],
    "ㅔ": ["..#.#", "..#.#", ".##.#", "..#.#", "..#.#"],
    "ㅖ": ["..#.#", ".##.#", "..#.#", ".##.#", "..#.#"],
    "ㅘ": ["...#.", ".#.#.", ".#.##", "####.", "...#."],
    "ㅙ": ["..#.#", "..#.#", "#.###", "###.#", "..#.#"],
    "ㅚ": ["....#", "..#.#", "..#.#", "#####", "....#"],
    "ㅝ": ["....#", "###.#", ".#.##", ".#..#", "....#"],
    "ㅞ": ["...##", "#####", ".#.##", ".####", ".#.##"],
    "ㅟ": ["....#", "#####", "..#.#", "..#.#", "....#"],
    "ㅢ": ["....#", "....#", "....#", "#####", "....#"],
}
# 칸막이: 빈 칸을 두지 않고 붙인 획 사이에 남기는 세로 재료선 (몇 번째 칸 경계, 0=왼쪽 끝)
DIV = {}   # 모음은 칸막이 없이 붙임 (겹받침만 가운데 칸막이)
GYEOP_JOIN = {"ㄲ", "ㄶ", "ㄺ"}
# 직접 지정한 칸막이 (방향, 칸 경계, 시작 행, 끝 행). 폭은 BRIDGE.
# 세로획을 깎지 않도록 가로획/짧은 획 쪽(L = 경계 왼쪽, R = 경계 오른쪽)에 붙인다.
SLITS = {
    "ㅞ": [("L", 3, 1, 2),     # 2행: ㅜ 가로획과 오른쪽 세로획 사이
           ("R", 2, 3, 4)],    # 4행: ㅜ 기둥과 ㅓ 짧은 획 사이
}   # 칸막이 없이 그냥 잇는 겹받침
# 겹받침용 좁은 자음 (3칸 폭)
MINI = {
    "ㄱ": ["###", "..#", "..#", "..#", "..#"],
    "ㄴ": ["#..", "#..", "#..", "#..", "###"],
    "ㄹ": ["###", "..#", "###", "#..", "###"],
    "ㅁ": ["###", "#.#", "#.#", "#.#", "###"],
    "ㅂ": ["#.#", "#.#", "###", "#.#", "###"],
    "ㅌ": ["###", "#..", "###", "#..", "###"],
}
GYEOP = {"ㄲ": "ㄱㄱ", "ㄳ": "ㄱㅅ", "ㄵ": "ㄴㅈ", "ㄶ": "ㄴㅎ", "ㄺ": "ㄹㄱ", "ㄻ": "ㄹㅁ", "ㄼ": "ㄹㅂ",
         "ㄽ": "ㄹㅅ", "ㄾ": "ㄹㅌ", "ㄿ": "ㄹㅍ", "ㅀ": "ㄹㅎ", "ㅄ": "ㅂㅅ", "ㅆ": "ㅅㅅ"}


def clean(g):
    """칸 사이 미세한 틈을 없애 한 덩어리로."""
    return g.buffer(0.01, join_style=2).buffer(-0.01, join_style=2).simplify(0.001)


def pix(rows, x0, w):
    n = len(rows[0])
    cw = w / n
    cells = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "#":
                y1 = GY0 + GRID - r * CELL
                cells.append(box(x0 + c * cw, y1 - CELL, x0 + (c + 1) * cw, y1))
    return unary_union(cells)


def row_band(r, x0, w):
    y1 = GY0 + GRID - r * CELL
    return box(x0, y1 - CELL, x0 + w, y1)


def legs(x0, w, top, sw):
    """ㅅ 모양 대각선 두 획: 꼭대기(top) 가운데에서 아래 양 모서리로."""
    cx = x0 + w / 2
    out = []
    for ex in (x0 + sw / 2, x0 + w - sw / 2):
        dx, dy = ex - cx, GY0 - top
        k = sw / (dx * dx + dy * dy) ** 0.5
        ln = LineString([(cx - dx * k, top - dy * k), (ex + dx * k, GY0 + dy * k)])
        out.append(ln.buffer(sw / 2, cap_style=2, join_style=2))
    return unary_union(out).intersection(box(x0, GY0, x0 + w, top))


def ellipse_hole(x0, w):
    """ㅎ 아래 동그라미: 가운데를 떨어뜨린 꽉 찬 타원 (3~5행 전체)."""
    top = GY0 + 3 * CELL - HGAP
    cy, ry = (top + GY0) / 2, (top - GY0) / 2
    return sscale(Point(x0 + w / 2, cy).buffer(1, 64), w / 2, ry)


def consonant(name, x0, w, mini=False):
    n = 3 if mini else 5
    cw = w / n
    if name in ("ㅅ", "ㅈ", "ㅊ", "ㅎ"):
        parts = []
        top = GY0 + GRID
        if name in ("ㅊ", "ㅎ"):
            parts.append(box(x0 + w / 2 - cw / 2, GY0 + 4 * CELL, x0 + w / 2 + cw / 2, GY0 + GRID))   # 꼭지
            parts.append(row_band(1, x0, w))
            top = GY0 + 3 * CELL
        elif name == "ㅈ":
            parts.append(row_band(0, x0, w))
            top = GY0 + 4 * CELL
        if name == "ㅎ":
            parts.append(ellipse_hole(x0, w))
        else:
            # 가로획 아래면 꼭대기를 가로획 안까지 올려 이어지게
            parts.append(legs(x0, w, top + (0 if name == "ㅅ" else CELL * 0.5), cw))
        return clean(unary_union(parts))
    if mini and name == "ㅍ":
        lw = MINI_LW
        parts = [row_band(0, x0, w), row_band(4, x0, w)]
        for fx in (0.24, 0.76):
            parts.append(box(x0 + w * fx - lw / 2, GY0 + CELL, x0 + w * fx + lw / 2, GY0 + 4 * CELL))
        return clean(unary_union(parts))
    return clean(pix((MINI if mini else PIX)[name], x0, w))


def glyph(name):
    if name == "ㅇ":
        o = Point(CX, CY).buffer(GRID / 2, 64)
        return o.difference(Point(CX, CY).buffer(GRID / 2 - CELL, 64))
    if name in GYEOP:
        a, b = GYEOP[name]
        hw = GRID / 2
        parts = [consonant(a, GX0, hw, True), consonant(b, CX, hw, True)]
        if name == "ㄶ":                      # ㄴ 받침획을 ㅎ 타원 밑까지 늘려 잇기
            parts.append(box(CX - 0.5, GY0, CX + hw / 2, GY0 + CELL))
        return clean(unary_union(parts))
    if name in ("ㅅ", "ㅈ", "ㅊ", "ㅎ"):
        return consonant(name, GX0, GRID)
    return clean(pix(PIX[name], GX0, GRID))


# 판 이름, 글자, 끼우는 방법(뒤집기)
CHOSEONG = [("ㄱ", "ㄱ / ㄴ", "180° 돌리면 ㄴ"), ("ㄷ", "ㄷ", ""), ("ㄹ", "ㄹ", ""), ("ㅁ", "ㅁ", ""),
            ("ㅂ", "ㅂ", ""), ("ㅅ", "ㅅ", ""), ("ㅇ", "ㅇ", ""), ("ㅈ", "ㅈ", ""), ("ㅊ", "ㅊ", ""),
            ("ㅋ", "ㅋ", ""), ("ㅌ", "ㅌ", ""), ("ㅍ", "ㅍ", ""), ("ㅎ", "ㅎ", "")]
JUNGSEONG = [("ㅏ", "ㅏ / ㅓ", "앞뒤로 돌리면 ㅓ"), ("ㅑ", "ㅑ / ㅕ", "앞뒤로 돌리면 ㅕ"),
             ("ㅗ", "ㅗ / ㅜ", "위아래 뒤집으면 ㅜ"), ("ㅛ", "ㅛ / ㅠ", "위아래 뒤집으면 ㅠ"),
             ("ㅡ", "ㅡ", ""), ("ㅣ", "ㅣ", ""),
             ("ㅐ", "ㅐ", ""), ("ㅒ", "ㅒ", ""), ("ㅔ", "ㅔ", ""), ("ㅖ", "ㅖ", ""),
             ("ㅘ", "ㅘ", ""), ("ㅙ", "ㅙ", ""), ("ㅚ", "ㅚ", ""), ("ㅝ", "ㅝ", ""),
             ("ㅞ", "ㅞ", ""), ("ㅟ", "ㅟ", ""), ("ㅢ", "ㅢ", "")]
GYEOPBATCHIM = [(k, k, "") for k in GYEOP]


def _polys(g):
    return list(g.geoms) if g.geom_type in ("MultiPolygon", "GeometryCollection") else [g]


def plate(blank_pts, name):
    """판 = 외곽 - 글자구멍. (외곽 좌표, [구멍 좌표...], 다리 여부). 떨어지는 조각이 있으면 예외."""
    blank = Polygon(blank_pts)
    g = glyph(name)
    divs = [GX0 + k * CELL for k in DIV.get(name, [])] + ([CX] if name in GYEOP and name not in GYEOP_JOIN else [])
    cuts = [box(x - BRIDGE / 2, GY0 - 1, x + BRIDGE / 2, GY0 + GRID + 1) for x in divs]
    for side, k, r0, r1 in SLITS.get(name, []):
        x = GX0 + k * CELL
        x0, x1 = (x - BRIDGE, x) if side == "L" else (x, x + BRIDGE)
        cuts.append(box(x0, GY0 + GRID - r1 * CELL, x1, GY0 + GRID - r0 * CELL))
    if cuts:
        g = g.difference(unary_union(cuts))
    bridges = []
    for p in _polys(g):
        for ring in p.interiors:                       # 획에 갇힌 재료 = 떨어질 섬
            x = Polygon(ring).centroid.x
            bridges.append(box(x - BRIDGE / 2, p.bounds[1] - 1, x + BRIDGE / 2, p.bounds[3] + 1))
    if bridges:
        g = g.difference(unary_union(bridges))
    solid = blank.difference(g)
    if solid.geom_type != "Polygon" or any(len(p.interiors) for p in _polys(g)):
        raise ValueError("%s: 떨어지는 조각이 남음" % name)
    outer = [tuple(p) for p in list(solid.exterior.coords)[:-1]]
    holes = [[tuple(p) for p in list(h.coords)[:-1]] for h in solid.interiors]
    return outer, holes, bool(bridges)
