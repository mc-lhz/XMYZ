"""沿水平/竖直扫描线输出底图颜色分段，用于精确判读边界。用法: scan.py x0 y0 x1 y1 [tol]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj import *
import numpy as np
from PIL import Image
im = np.asarray(Image.open(os.path.join(ROOT, 'data', 'arcgis_z19.jpg')).convert('RGB')).astype(int)
def scan(x0, y0, x1, y1, tol=22):
    if abs(x1 - x0) < 1e-6:
        px, py0 = m2px(x0, max(y0, y1)); _, py1 = m2px(x0, min(y0, y1))
        px = int(round(px)); py0 = int(round(py0)); py1 = int(round(py1))
        vals = im[py0:py1 + 1, px]; pos = [px2m(px, p)[1] for p in range(py0, py1 + 1)]
    else:
        px0, py = m2px(min(x0, x1), y0); px1, _ = m2px(max(x0, x1), y0)
        px0 = int(round(px0)); px1 = int(round(px1)); py = int(round(py))
        vals = im[py, px0:px1 + 1]; pos = [px2m(p, py)[0] for p in range(px0, px1 + 1)]
    runs = []; s = 0
    for i in range(1, len(vals) + 1):
        if i == len(vals) or np.abs(vals[i] - vals[s]).max() > tol or i - s > 60:
            runs.append((pos[s], pos[i - 1], vals[s:i].mean(0).round(0).astype(int).tolist(), i - s))
            s = i
    step = pos[1] - pos[0] if len(pos) > 1 else 0
    for a, b, c, n in runs:
        print(f'  {a:8.1f} -> {b:8.1f}  ({abs(b-a):5.1f} m)  rgb={c}')
    return step
if __name__ == '__main__':
    a = [float(v) for v in sys.argv[1:5]]
    scan(*a, tol=float(sys.argv[5]) if len(sys.argv) > 5 else 22)
