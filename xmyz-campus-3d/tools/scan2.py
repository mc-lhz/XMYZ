"""任意方向扫描线颜色分段。用法: scan2.py "x0,y0,x1,y1" ["x0,y0,x1,y1" ...]  （坐标为本地米制）"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj import *
import numpy as np
from PIL import Image
im = np.asarray(Image.open(os.path.join(ROOT, 'data', 'arcgis_z19.jpg')).convert('RGB')).astype(float)
H, W = im.shape[:2]
def sample(x, y):
    px, py = m2px(x, y)
    px = min(max(px - 0.5, 0), W - 1.001); py = min(max(py - 0.5, 0), H - 1.001)
    x0 = int(px); y0 = int(py); fx = px - x0; fy = py - y0
    return (im[y0, x0] * (1 - fx) * (1 - fy) + im[y0, x0 + 1] * fx * (1 - fy) + im[y0 + 1, x0] * (1 - fx) * fy + im[y0 + 1, x0 + 1] * fx * fy)
def scan(x0, y0, x1, y1, step=0.5, tol=20):
    L = float(np.hypot(x1 - x0, y1 - y0)); n = int(L / step) + 1
    pts = [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1)) for i in range(n)]
    vals = np.array([sample(*p) for p in pts])
    runs = []; s = 0
    for i in range(1, n + 1):
        if i == n or np.abs(vals[i] - vals[s]).max() > tol or i - s > 80:
            if i - s >= 2: runs.append((pts[s], pts[i - 1], vals[s:i].mean(0).round(0).astype(int).tolist()))
            s = i
    print(f'== scan ({x0:.0f},{y0:.0f})->({x1:.0f},{y1:.0f}) L={L:.1f}')
    for a, b, c in runs:
        d = np.hypot(b[0] - a[0], b[1] - a[1])
        print(f'   ({a[0]:7.1f},{a[1]:7.1f}) -> ({b[0]:7.1f},{b[1]:7.1f})  {d:5.1f} m  rgb={c}')
if __name__ == '__main__':
    for spec in sys.argv[1:]:
        v = [float(t) for t in spec.split(',')]
        scan(*v)
