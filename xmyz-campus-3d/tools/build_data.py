#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把人工判读得到的建筑轮廓、量测得到的运动场地、OSM 要素与自动采样的树木
汇总成一份场景数据 data/campus.json（本地米制坐标：原点 24.4611N 118.0934E，+X 东，+Y 北）。

用法:  python3 tools/build_data.py
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import proj

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')

# ---------------------------------------------------------------- helpers
def rect(cx, cy, L, W, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    pts = [(-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2)]
    return [[round(cx + x * c - y * s, 1), round(cy + x * s + y * c, 1)] for x, y in pts]

def box(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]

B = []
def add(id, name, style, h, roof, poly, label=None, roof_type='flat', **kw):
    e = dict(id=id, name=name, style=style, h=h, roof=roof, roofType=roof_type, poly=poly)
    if label:
        e['label'] = label
    e.update(kw)
    B.append(e)

# ---------------------------------------------------------------- 高中部 · 教学核心区
add('xingmin', '行敏楼', 'brick', 22, '#6f665f',
    [[24.8, 129.4], [79.2, 165.5], [79.4, 146.4], [35.4, 127.0], [25.0, 122.5]], label='行敏楼')
add('xingmin_e', '', 'brick', 14, '#77726c', box(79.4, 146.4, 90.5, 154.3))

add('keqin', '恪勤楼', 'brick', 20, '#465255', box(37.9, 86.5, 72.1, 119.8), label='恪勤楼')
add('keqin_c', '', 'brick', 24, '#556064', box(44, 89.9, 60.6, 115.1))
add('keqin_e5', '', 'white', 17, '#d2ccbf', box(72.1, 85.6, 81.4, 104.3))
add('keqin_e1', '', 'white', 14, '#dcd7cc', box(67.8, 97.8, 76.4, 102.9))
add('keqin_e4', '', 'white', 22, '#e4dfd4', box(78.9, 106.5, 86.1, 112.2))
add('keqin_e2', '', 'redbrick', 17, '#c59a88', box(69.5, 85.6, 72.1, 90.7))

add('hongyi', '弘毅楼', 'brick', 19, '#73675e', box(28.2, 72.0, 82.2, 84.3), label='弘毅楼')
add('hongyi_t', '', 'redbrick', 23, '#8c4d3e', box(26.0, 78.0, 36.9, 85.0))
add('hongyi_s', '', 'brick', 11, '#7a6658', box(25.2, 72.4, 37.3, 78.0))

add('xingjian1', '行健楼', 'white', 17, '#8d8f8c', box(29.6, 30.2, 50.3, 49.7), label='行健楼')
add('xingjian2', '', 'white', 17, '#7f807c', box(50.3, 23.6, 84.0, 40.0))

# ---------------------------------------------------------------- 图书馆 / 中庭 / 景行楼 / 公寓
add('lib', '捷中图书馆', 'brick', 15, '#5a5c5e', box(7, -0.5, 34.5, 19.5), label='捷中图书馆', roof_type='hip')
add('lib_w', '', 'redbrick', 22, '#6a625d', box(-0.5, 0, 7, 21.5))
add('lib_e', '', 'redbrick', 22, '#6a625d', box(34.5, 4, 40, 20))
add('lib_wing', '', 'brick', 11, '#8f8f8b', box(-43.5, 0, 0.3, 17.5))
add('atrium', '', 'white', 13, 'waffle', box(-42, 18.5, -14, 36.5), roof_type='waffle')

add('jingxing', '景行楼', 'white', 24, 'stripe', rect(-14.6, 92.6, 44, 13.5, 35.5), label='景行楼', roof_type='stripe')
add('jingxing_r', '', 'redbrick', 13, '#c9806a', rect(-35.8, 80.3, 17.5, 10.5, 35.5))
add('pool_house', '', 'brick', 5, '#8a6f5f', box(-22.8, 49.7, -11.5, 57.5))
add('pool_house2', '', 'redbrick', 5, '#9a6a58', box(-0.2, 47.9, 6.8, 55.8))

add('dorm', '学生公寓', 'dorm', 45, '#5d6162', rect(-64.5, 51.7, 54.5, 9.5, 13.3), label='学生公寓（日新楼）')
add('dorm_podium', '', 'white', 18, '#e6e2d8',
    [[-96.5, 50.9], [-68.5, 63.0], [-67.5, 58.5], [-92.0, 47.0]])
add('dorm_s', '', 'brick', 17, '#7a6658', [[-90.5, 43.2], [-74.0, 46.9], [-75.5, 36.0], [-90.0, 31.9]])

# 环岛西侧扇形建筑
_fan = [[-104.0, 6.0]]
for _a in range(122, 189, 6):
    _fan.append([round(-104.0 + 23.5 * math.cos(math.radians(_a)), 1),
                 round(6.0 + 23.5 * math.sin(math.radians(_a)), 1)])
_fan.append([-123.5, 3.0])
add('fan', '', 'white', 10, '#cfc8ba', _fan)
add('fan_annex', '', 'white', 7, '#d8d2c6', box(-113, 2.5, -102.6, 8.5))

# 西南片区（环岛以南）
add('sw1', '', 'brick', 13, '#8a8378', box(-120.5, -58.2, -57.1, -39.7))
add('sw3c', '', 'white', 14, '#8f908c', box(-95.7, -125.5, -74.1, -113.3))
add('sw3d', '穹顶', 'white', 9, 'dome', [[-75.6, -119.7]], roof_type='dome', r=4.7)
add('sw3w', '', 'white', 12, '#8a8378', box(-107.3, -131.7, -95.7, -110.0))
add('sw3wr', '', 'redbrick', 13, '#b0624a', box(-106.5, -127.0, -101.1, -115.0))
add('sw3e', '', 'white', 14, '#9a9a96', box(-74.1, -144.0, -60.2, -112.5))
add('sw3s', '', 'white', 13, '#8f908c', box(-105.8, -154.8, -60.2, -142.5))
add('sw3sr', '', 'redbrick', 14, '#b0624a', box(-105.8, -153.2, -101.1, -141.6))
add('sw4', '', 'white', 10, '#e6e2d8', box(-55.5, -147.1, -45.0, -135.1))
add('sw4b', '', 'brick', 10, '#8a5a48', box(-45.0, -146.0, -37.0, -136.0))
add('sw5', '', 'brick', 11, '#b0624a',
    [[-98.8, -164.9], [-64.1, -165.7], [-63.3, -174.9], [-97.3, -179.6], [-101.1, -173.3]], roof_type='hip')
add('sw6', '', 'brick', 12, '#8a7a6c', box(-57.1, -173.4, -33.9, -159.5))
add('sw7', '', 'brick', 11, '#a85a42', box(-30.8, -167.2, -18.4, -151.7), roof_type='gable')
add('sw8', '', 'white', 10, '#e6e2d8', box(-20.0, -162.6, -10.7, -151.2))
add('sw9', '', 'white', 8, '#9a9c9a', box(-128.2, -38.9, -122.0, -29.7))

# ---------------------------------------------------------------- 田径场 / 体育馆 / 看台
add('stand', '西看台', 'white', 12, 'stand',
    [[62.5, 16], [65, 21.5], [71, 23.5], [78, 22], [82, 17], [82, -39], [92, -50],
     [83, -43], [75, -41.5], [66, -38], [62.5, -30]], roof_type='stand')
add('gym', '体育馆', 'white', 17, 'gym', [[181.5, 77.5], [211.7, 26.1], [181.5, -28.3]],
    label='体育馆', roof_type='gym')
add('gym_n', '', 'white', 8, '#b9b3a8',
    [[181.5, 77.5], [190, 63], [200, 46], [205, 37.5], [205, 58.5], [200, 63.5], [190, 73.5], [181.5, 82]])
add('gym_s', '', 'redbrick', 7, '#8d7465',
    [[181.5, -28.3], [190, -13], [201, 6.8], [201, -11.5], [181.5, -28.3]][:3] + [[201, -11.5], [181.5, -40]])

# ---------------------------------------------------------------- 北侧
add('sicheng', '思诚楼', 'white', 15, '#d8cfc0', box(99.9, 150.7, 141, 162.2), label='思诚楼')
add('sicheng_n', '', 'white', 19, '#9da09f', box(104.9, 162.2, 141, 171.2))
add('sicheng_r', '', 'redbrick', 19, '#b07a66', rect(100.6, 168.0, 9, 11.5, 10))
add('sicheng_w', '', 'white', 13, '#e8e4da', box(96.6, 151.4, 99.9, 164.8))
add('north_bar', '北楼', 'brick', 16, '#6f6259', box(71.6, 121, 173, 140), label='北楼')
add('pav1', '', 'white', 5, '#e9e6dd', box(83.8, 115.2, 96.2, 123.8))
add('pav2', '', 'white', 5, '#e9e6dd', rect(118, 117.6, 7, 7, 45))
add('east_b', '', 'white', 16, '#5e6263', box(231, 51, 260, 96))

# ---------------------------------------------------------------- 校门
add('gate', '校门', 'redbrick', 9, '#b98a78', rect(29, 125.5, 13, 8, 34), label='校门')
add('gate_canopy', '', 'white', 5, '#eeeae2', [[20.4, 140.6], [20.4, 131], [13, 134.9]])

# ---------------------------------------------------------------- 南片
add('s_a1a', '', 'brick', 14, '#7b7067', box(-14.3, -43.5, 0, -26.2))
add('s_a1b', '', 'brick', 14, '#8a7462', box(1.5, -43.5, 19.5, -26.2))
add('s_a2', '', 'brick', 17, '#8f7a66', rect(43.5, -36.5, 33, 16.5, 17))
add('s_a3a', '', 'white', 6, '#e6e2d8', box(17.2, -48.7, 24.7, -42.7))
add('s_a3b', '', 'white', 6, '#e6e2d8', box(16.5, -54.7, 24.0, -50.2))
add('s_a4', '', 'brick', 14, '#8a7a6c', box(-45, -58.5, -18, -42))
add('s_b1', '', 'brick', 14, '#9a6a58', rect(48, -61.5, 24, 19, 15))
add('s_b1w', '', 'white', 16, '#e4e0d6', box(49.5, -60, 59.2, -51.7))
add('s_b2a', '', 'white', 11, '#e8e4da', rect(80.5, -59, 13, 13, 20))
add('s_b2b', '', 'white', 14, '#dcd8ce', rect(84, -75, 27, 20, 20))
add('s_b2blue', '', 'white', 15, '#5a7fb0', rect(85.5, -74.5, 10.5, 10, 20))
add('s_c1a', '', 'brick', 11, '#a5563f', box(4, -86.5, 17, -71), roof_type='gable')
add('s_c1b', '', 'brick', 11, '#a5563f', box(23, -84, 37, -70.5), roof_type='gable')
add('s_c2', '', 'brick', 11, '#9a6a55', box(-45, -89.5, 3, -75.5))
add('s_d1', '', 'brick', 14, '#7d7268', box(2.5, -105, 42.5, -92.5))
add('s_e1', '', 'brick', 11, '#b0624a', box(-45, -119.5, -1, -104), roof_type='gable')
add('s_e2', '', 'brick', 14, '#8a6f60', box(3, -124, 27, -113.5))
add('s_e3', '', 'brick', 14, '#8f7868', box(31.5, -128.5, 65, -114.5))
add('s_e3w', '', 'white', 16, '#e4e0d6', box(57.7, -126.7, 65.2, -119.2))
add('s_f1', '', 'brick', 14, '#b07a6c', rect(83, -122.5, 20, 22, 30))
add('s_f2', '', 'brick', 11, '#9a9a96', box(-31.5, -142, 0, -127.5))
add('s_f2blue', '', 'white', 12, '#4f6fa8', box(-7.5, -138.7, 0, -127.5))
add('s_f3', '', 'brick', 14, '#8a7466', box(3, -150, 25.5, -135))
add('s_f4', '', 'brick', 14, '#7d6f62', box(26, -150, 39, -135))

add('courtb', '', 'white', 8, '#d9cdb8', [(210, 167.4), (218.4, 179.4), (208.8, 183), (201.2, 179.4)])
# ---------------------------------------------------------------- 初中部
add('r1', '', 'brick', 11, '#a85a42', box(-253, -27, -218, -13.5), roof_type='gable')
add('r1e', '', 'brick', 11, '#a85a42', box(-229, -31, -217, -14), roof_type='hip')
add('r6', '', 'brick', 11, '#a85a42', box(-188, -35, -163, -21), roof_type='gable')
add('r6w', '', 'white', 10, '#9a9c9a', box(-205, -34, -188, -22))
add('r2', '', 'brick', 11, '#a85a42', box(-304, -50, -258, -35.5), roof_type='gable')
add('r2e', '', 'brick', 11, '#a85a42', box(-259, -58.5, -222, -41.5), roof_type='hip')
add('r3', '', 'brick', 11, '#a85a42', box(-306, -93.5, -259, -78.5), roof_type='gable')
add('r3e', '', 'brick', 11, '#a85a42', box(-260, -93.5, -223, -76.5), roof_type='hip')
add('r7', '', 'brick', 11, '#b9a08c', box(-187, -90, -173, -47))
add('r4', '', 'brick', 11, '#a85a42', rect(-197.0, -132.3, 89, 16.5, -19), roof_type='gable')
add('r5', '', 'brick', 11, '#a85a42', box(-321, -170, -288, -138), roof_type='hip')
add('r10', '', 'white', 9, '#d8d4cc', box(-336, -200, -324, -170))
add('r8', '', 'brick', 11, '#a85a42', box(-213, -8, -189, 10), roof_type='hip')
add('r9', '', 'brick', 11, '#a85a42', box(-177, -18, -145, 10), roof_type='hip')

# ---------------------------------------------------------------- OSM 要素
osm = json.load(open(os.path.join(D, 'osm_bbox.json')))
def ll2m(lat, lon):
    return [round(proj.ll2m(lat, lon)[0], 1), round(proj.ll2m(lat, lon)[1], 1)]
nodes = {e['id']: (e['lat'], e['lon']) for e in osm['elements'] if e['type'] == 'node'}
ways = {e['id']: e for e in osm['elements'] if e['type'] == 'way'}
def way_pts(w):
    return [ll2m(g['lat'], g['lon']) for g in w.get('geometry', [])]

boundary = way_pts(ways[1155438876])
osm_buildings = []
for e in osm['elements']:
    if e['type'] == 'way' and 'building' in e.get('tags', {}):
        pts = way_pts(e)
        if len(pts) >= 4:
            osm_buildings.append(dict(id='osm_%d' % e['id'], name=e['tags'].get('name', ''),
                                      kind=e['tags'].get('building'), poly=pts))
roads = []
for e in osm['elements']:
    if e['type'] == 'way' and 'highway' in e.get('tags', {}):
        t = e['tags']
        if t.get('area') == 'yes':
            continue
        roads.append(dict(name=t.get('name', ''), kind=t['highway'], pts=way_pts(e)))

junior = way_pts(ways[391917631])
pitch_osm = way_pts(ways[1526382169])
bball_osm = way_pts(ways[1333506271])

# ---------------------------------------------------------------- 运动场地（像素级量测）
features = dict(
    track=dict(cx=132.4, cy=19.8, r_in=37.5, r_out=47.5, half=39.3),
    pitch=dict(cx=132.4, cy=19.8, w=68, l=104, r=9.15, pen_w=40.3, pen_d=16.5, ga_w=18.3, ga_d=5.5),
    pool=dict(poly=[[-29.8, 75], [6.8, 98.3], [6.8, 59.3], [-12.4, 53.2], [-29.8, 63.6], [-35.5, 70.5]]),
    courts=[dict(cx=188.2, cy=174.8, w=14, l=20, th=43.5, lines=True),
            dict(cx=119.0, cy=-95.0, w=15, l=30, th=-72.0, lines=False),
            dict(cx=104.5, cy=-100.0, w=15, l=30, th=-93.0, lines=False)],
    juniorTrack=[[-272, -140], [-162, -180], [-153, -190], [-150, -200], [-156, -212], [-172, -221],
                 [-268, -200], [-282, -188], [-286, -170], [-281, -152]],
    juniorPitch=[[-253, -151], [-176, -180], [-188, -202], [-266, -193]],
    juniorCenter=[-220, -181],
    osmPitch=pitch_osm,
    osmBBall=bball_osm,
    roundabout=dict(cx=-63.6, cy=18.5, r=4.6),
)

# ---------------------------------------------------------------- 树木自动采样
im = Image.open(os.path.join(D, 'arcgis_z19.jpg')).convert('RGB')
W, H = im.size
pix = im.load()
meta = json.load(open(os.path.join(D, 'arcgis_z19.meta.json')))

def in_poly(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c

def in_track(x, y):
    t = features['track']
    dx = abs(x - t['cx'])
    if dx <= t['r_out'] + 4:
        dy = abs(y - t['cy'])
        if dy <= t['half']:
            return dx <= t['r_out'] + 4
        return math.hypot(dx, dy - t['half']) <= t['r_out'] + 4
    return False

def in_junior(x, y):
    return in_poly(x, y, junior)

# 校园范围（用于决定哪里长树）：校界多边形 + 适度外扩
campus = boundary
def near_campus(x, y, margin=30):
    # 粗略：点到多边形边界的最小距离
    best = 1e9
    n = len(campus)
    for i in range(n):
        x1, y1 = campus[i]; x2, y2 = campus[(i + 1) % n]
        vx, vy = x2 - x1, y2 - y1
        L2 = vx * vx + vy * vy
        t = max(0, min(1, ((x - x1) * vx + (y - y1) * vy) / L2)) if L2 else 0
        d = math.hypot(x - (x1 + t * vx), y - (y1 + t * vy))
        best = min(best, d)
    return in_poly(x, y, campus) or best <= margin

def green(x, y):
    u, v = proj.m2px(x, y)
    u = int(u); v = int(v)
    if u < 0 or v < 0 or u >= W or v >= H:
        return None
    r, g, b = pix[u, v]
    # 取 3x3 均值，避免单像素噪声
    r2 = g2 = b2 = 0; n = 0
    for du in (-2, 0, 2):
        for dv in (-2, 0, 2):
            uu = min(W - 1, max(0, u + du)); vv = min(H - 1, max(0, v + dv))
            rr, gg, bb = pix[uu, vv]; r2 += rr; g2 += gg; b2 += bb; n += 1
    r, g, b = r2 / n, g2 / n, b2 / n
    return r, g, b

def is_tree(c):
    r, g, b = c
    if g < r + 4 or g < b + 2:
        return False
    if g > 140:      # 草地 / 亮绿（球场草皮）
        return False
    if r + g + b < 60:
        return False  # 纯阴影
    return True

FOREST = [[0, -360], [360, -360], [360, -40], [300, -30], [255, 5], [205, -25], [165, -95],
          [105, -155], [60, -188], [20, -200]]
random.seed(20261219)
trees = []
STEP = 5.6
xs = [x for x, y in boundary]; ys = [y for x, y in boundary]
x0 = min(xs) - 260; x1 = max(xs) + 260; y0 = min(ys) - 260; y1 = max(ys) + 260
nx = int((x1 - x0) / STEP); ny = int((y1 - y0) / STEP)
blocked = [b['poly'] for b in B] + [b['poly'] for b in osm_buildings]
for i in range(nx):
    for j in range(ny):
        x = x0 + (i + random.random()) * STEP
        y = y0 + (j + random.random()) * STEP
        inside = near_campus(x, y, 10)
        forest = in_poly(x, y, FOREST)
        if not inside and not forest:
            continue
        if in_track(x, y) or in_junior(x, y):
            continue
        if in_poly(x, y, features['pool']['poly']):
            continue
        if any(in_poly(x, y, p) for p in blocked):
            continue
        c = green(x, y)
        if c is None or not is_tree(c):
            continue
        if not inside and (c[1] < 58 or c[1] < c[0] + 9):
            continue   # 校外只保留成片林地，避免阴影误判
        # 树冠大小：颜色越暗越密 -> 略大
        dens = min(1.0, max(0.0, (130 - c[1]) / 80.0))
        s = 0.75 + 0.6 * random.random() + 0.35 * dens
        trees.append([round(x, 1), round(y, 1), round(s, 2)])

# ---------------------------------------------------------------- 输出
gx0, gy1 = proj.ll2m(proj.B['north'], proj.B['west'])
gx1, gy0 = proj.ll2m(proj.B['south'], proj.B['east'])
out = dict(
    origin=dict(lat=proj.LAT0, lon=proj.LON0),
    ground=dict(x0=round(gx0, 2), x1=round(gx1, 2), y0=round(gy0, 2), y1=round(gy1, 2)),
    campus=boundary,
    buildings=B,
    osmBuildings=osm_buildings,
    roads=roads,
    features=features,
    trees=trees,
)
json.dump(out, open(os.path.join(D, 'campus.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('buildings', len(B), 'osm buildings', len(osm_buildings), 'roads', len(roads), 'trees', len(trees))
print('boundary pts', len(boundary), 'junior track pts', len(junior))
