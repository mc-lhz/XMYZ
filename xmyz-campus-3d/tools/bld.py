"""建筑轮廓数据（本地米制，+X 东 +Y 北）。rect: [cx, cy, L, W, theta_deg]；poly: [[x,y],...]"""
import json, math, os
def rect(cx, cy, L, W, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    pts = []
    for dx, dy in ((-L/2, -W/2), (L/2, -W/2), (L/2, W/2), (-L/2, W/2)):
        pts.append([round(cx + dx * c - dy * s, 1), round(cy + dx * s + dy * c, 1)])
    return pts
B = []   # (id, name, kind, height, roof, geometry)
def R(id, name, kind, h, roof, cx, cy, L, W, th=0):
    B.append({'id': id, 'name': name, 'kind': kind, 'h': h, 'roof': roof, 'pts': rect(cx, cy, L, W, th)})
def P(id, name, kind, h, roof, pts):
    B.append({'id': id, 'name': name, 'kind': kind, 'h': h, 'roof': roof, 'pts': [[round(x, 1), round(y, 1)] for x, y in pts]})

# ---- 高中部核心 ----
R('xingmin', '行敏楼', 'teach', 21, 'hip', 56, 141.2, 78, 12.5, 33.8)
R('keqin', '恪勤楼', 'teach', 21, 'flat', 47.5, 102.2, 37, 23.5, 0)
R('keqin_e', '恪勤楼(东)', 'teach', 21, 'flat', 81, 93.2, 30, 9.5, 0)
R('hongyi', '弘毅楼', 'teach', 21, 'hip', 52.5, 79.5, 51, 12.4, 0)
R('xingjian1', '行健楼', 'dorm', 21, 'flat', 40, 40, 20.7, 19.5, 0)
R('xingjian2', '行健楼', 'dorm', 21, 'flat', 67, 31.8, 34, 16.3, 0)
R('canopy', '西看台', 'stand', 14, 'shell', 74.5, -16, 25, 77, 0)
R('lib', '捷中图书馆', 'lib', 20, 'hip', 23.7, 10, 31.5, 18.5, 0)
R('lib_w', '图书馆西塔', 'lib', 24, 'flat', 3, 10.6, 7.6, 21.7, 0)
R('lib_e', '图书馆东塔', 'lib', 24, 'flat', 36.7, 12.2, 5.4, 16.3, 0)
R('lib_pod', '图书馆裙楼', 'lib', 12, 'flat', -18.8, 6.4, 38, 12.8, 0)
R('lib_atr', '图书馆中庭', 'lib', 8, 'grid', -28, 27.7, 28.2, 20.7, 0)
R('jingxing', '景行楼', 'admin', 42, 'hip', -13.6, 92.3, 45.8, 13.1, 41.7)
R('dorm', '学生公寓', 'dorm', 50, 'flat', -63.9, 51.6, 56.1, 17.6, 14.6)
R('north_w', '北楼(西翼)', 'teach', 21, 'hip', 75, 154, 30, 22, 0)
R('north_e', '北楼(东翼)', 'teach', 21, 'flat', 119, 158.5, 44, 13, 0)
R('sicheng', '思诚楼', 'teach', 18, 'flat', 123.5, 130.5, 99, 19, 0)
P('gym', '体育馆', 'gym', 16, 'fan', [(181, 70), (204, 18), (181, -35)])

if __name__ == '__main__':
    json.dump(B, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'buildings.json'), 'w'), ensure_ascii=False, indent=1)
    print(len(B), 'buildings')
