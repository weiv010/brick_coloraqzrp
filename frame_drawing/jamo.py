"""컬러 아크릴 자모 판: 5x5 칸 글자를 판에 뚫는다(스텐실).

- 글자 획 = 내부 커팅(구멍). 빛이 글자 모양으로 통과한다.
- 가운데가 떨어져 나가는 글자(ㅁ ㅂ ㅇ ㅍ ㅎ)는 가운데 세로 다리(BRIDGE mm)로 갈라 떨어지지 않게 한다.
- 판 외곽은 위아래·좌우 대칭이라 앞뒤로 돌리거나(좌우 뒤집기) 위아래로 뒤집어 끼울 수 있다.
"""
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union

CELL = 5.8                 # 한 칸 (5칸 = 29mm, 창 34mm 안)
GRID = 5 * CELL
CX = CY = 25.0             # 판(=창) 중심
GX0, GY0 = CX - GRID / 2, CY - GRID / 2
BRIDGE = 2.0               # 가운데 세로 다리 폭 (2mm 이상)

# 위 행부터. '#' = 획(구멍)
PIX = {
    "ㄱ": ["#####", "....#", "....#", "....#", "....#"],
    "ㄷ": ["#####", "#....", "#....", "#....", "#####"],
    "ㄹ": ["#####", "....#", "#####", "#....", "#####"],
    "ㅁ": ["#####", "#...#", "#...#", "#...#", "#####"],
    "ㅂ": ["#...#", "#...#", "#####", "#...#", "#####"],
    "ㅅ": ["..#..", "..#..", ".###.", ".#.#.", "##.##"],
    "ㅈ": ["#####", "..#..", ".###.", ".#.#.", "##.##"],
    "ㅊ": ["..#..", "#####", "..#..", ".###.", "##.##"],
    "ㅋ": ["#####", "....#", ".####", "....#", "....#"],
    "ㅌ": ["#####", "#....", "#####", "#....", "#####"],
    "ㅍ": ["#####", ".#.#.", ".#.#.", ".#.#.", "#####"],
    "ㅏ": [".#...", ".#...", ".###.", ".#...", ".#..."],
    "ㅑ": [".#...", ".###.", ".#...", ".###.", ".#..."],
    "ㅗ": [".....", "..#..", "..#..", "#####", "....."],
    "ㅛ": [".....", ".#.#.", ".#.#.", "#####", "....."],
    "ㅡ": [".....", ".....", "#####", ".....", "....."],
    "ㅣ": ["..#..", "..#..", "..#..", "..#..", "..#.."],
}


def cell(r, c):
    x0 = GX0 + c * CELL
    y1 = GY0 + GRID - r * CELL
    return box(x0, y1 - CELL, x0 + CELL, y1)


def clean(g):
    """칸 사이 미세한 틈을 없애 한 덩어리로."""
    return g.buffer(0.01, join_style=2).buffer(-0.01, join_style=2).simplify(0.001)


def from_pix(rows):
    return clean(unary_union([cell(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"]))


def ring(cx, cy, ro, ri):
    return Point(cx, cy).buffer(ro, 32).difference(Point(cx, cy).buffer(ri, 32))


def glyph(name):
    if name == "ㅇ":
        return ring(CX, CY, GRID / 2, GRID / 2 - CELL)
    if name == "ㅎ":
        top = unary_union([cell(0, 2), box(GX0, GY0 + 3 * CELL, GX0 + GRID, GY0 + 4 * CELL)])
        cy = GY0 + 1.5 * CELL
        return clean(unary_union([top, ring(CX, cy, 1.5 * CELL + 0.4, 1.5 * CELL - CELL + 0.1)]))
    return from_pix(PIX[name])


# 판 이름, 글자, 끼우는 방법(뒤집기)
CHOSEONG = [("ㄱ", "ㄱ / ㄴ", "180° 돌리면 ㄴ"), ("ㄷ", "ㄷ", ""), ("ㄹ", "ㄹ", ""), ("ㅁ", "ㅁ", ""),
            ("ㅂ", "ㅂ", ""), ("ㅅ", "ㅅ", ""), ("ㅇ", "ㅇ", ""), ("ㅈ", "ㅈ", ""), ("ㅊ", "ㅊ", ""),
            ("ㅋ", "ㅋ", ""), ("ㅌ", "ㅌ", ""), ("ㅍ", "ㅍ", ""), ("ㅎ", "ㅎ", "")]
JUNGSEONG = [("ㅏ", "ㅏ / ㅓ", "앞뒤로 돌리면 ㅓ"), ("ㅑ", "ㅑ / ㅕ", "앞뒤로 돌리면 ㅕ"),
             ("ㅗ", "ㅗ / ㅜ", "위아래 뒤집으면 ㅜ"), ("ㅛ", "ㅛ / ㅠ", "위아래 뒤집으면 ㅠ"),
             ("ㅡ", "ㅡ", ""), ("ㅣ", "ㅣ", "")]


def plate(blank_pts, name):
    """판 = 외곽 - 글자구멍. (외곽 좌표, [구멍 좌표...], 다리 여부) 반환. 떨어지는 조각이 있으면 예외."""
    blank = Polygon(blank_pts)
    g = glyph(name)
    bridged = False
    if _has_island(blank, g):
        g = g.difference(box(CX - BRIDGE / 2, GY0 - 1, CX + BRIDGE / 2, GY0 + GRID + 1))
        bridged = True
    solid = blank.difference(g)
    if solid.geom_type != "Polygon" or _has_island(blank, g):
        raise ValueError("%s: 떨어지는 조각이 남음" % name)
    outer = [tuple(p) for p in list(solid.exterior.coords)[:-1]]
    holes = [[tuple(p) for p in list(h.coords)[:-1]] for h in solid.interiors]
    return outer, holes, bridged


def _holes(g):
    return list(g.geoms) if g.geom_type == "MultiPolygon" else [g]


def _has_island(blank, g):
    """구멍(글자 획) 안쪽에 갇힌 재료가 있는지: 각 획 조각의 안쪽 고리(interior)가 있으면 섬."""
    return any(len(p.interiors) for p in _holes(g))
