"""判读用：裁剪底图并叠加建筑多边形（洋红）与米制网格。用法: view.py out.jpg cx cy width_m [polys.json] [out_px] [grid_m]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj import *
from PIL import Image, ImageDraw, ImageFont
SRC = os.path.join(ROOT, 'data', 'arcgis_z19.jpg')
def font(sz):
    p = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    return ImageFont.truetype(p, sz) if os.path.exists(p) else ImageFont.load_default()
def main():
    out, cx, cy, wm = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    polys = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != '-' else None
    size = int(sys.argv[6]) if len(sys.argv) > 6 else 1000
    grid = float(sys.argv[7]) if len(sys.argv) > 7 else 10.0
    im = Image.open(SRC).convert('RGB')
    px, py = m2px(cx, cy); mpp = mpp_local(); half = wm / 2 / mpp
    box = (int(round(px - half)), int(round(py - half)), int(round(px + half)), int(round(py + half)))
    im = im.crop(box).resize((size, size), Image.LANCZOS)
    k = size / (box[2] - box[0])
    dr = ImageDraw.Draw(im, 'RGBA'); f = font(15)
    def P(x, y):
        qx, qy = m2px(x, y); return (qx - box[0]) * k, (qy - box[1]) * k
    x0 = cx - wm / 2; x1 = cx + wm / 2; y0 = cy - wm / 2; y1 = cy + wm / 2
    gx = int(x0 // grid) * grid
    while gx <= x1:
        a = P(gx, cy)[0]; major = abs(gx % (grid * 5)) < 1e-6
        dr.line([(a, 0), (a, size)], fill=(255, 255, 0, 120) if major else (255, 255, 255, 60), width=1)
        t = f'{int(gx)}'; w = dr.textlength(t, font=f)
        dr.rectangle([a - w / 2 - 2, 0, a + w / 2 + 2, 18], fill=(0, 0, 0, 170))
        dr.text((a - w / 2, 1), t, fill=(255, 255, 0, 255) if major else (255, 255, 255, 255), font=f)
        gx += grid
    gy = int(y0 // grid) * grid
    while gy <= y1:
        a = P(cx, gy)[1]; major = abs(gy % (grid * 5)) < 1e-6
        dr.line([(0, a), (size, a)], fill=(255, 255, 0, 120) if major else (255, 255, 255, 60), width=1)
        t = f'{int(gy)}'; w = dr.textlength(t, font=f)
        dr.rectangle([0, a - 9, w + 6, a + 9], fill=(0, 0, 0, 170))
        dr.text((3, a - 9), t, fill=(255, 255, 0, 255) if major else (255, 255, 255, 255), font=f)
        gy += grid
    if polys and os.path.exists(polys):
        for pl in json.load(open(polys)):
            pts = [P(*p) for p in pl['pts']]
            dr.line(pts + [pts[0]], fill=(255, 40, 220, 255), width=2)
            if pl.get('name'):
                cxp = sum(p[0] for p in pts) / len(pts); cyp = sum(p[1] for p in pts) / len(pts)
                t = pl['name']; w = dr.textlength(t, font=f)
                dr.rectangle([cxp - w / 2 - 2, cyp - 9, cxp + w / 2 + 2, cyp + 9], fill=(0, 0, 0, 150))
                dr.text((cxp - w / 2, cyp - 9), t, fill=(255, 255, 0, 255), font=f)
    im.save(out, quality=90); print(out, im.size, 'box', box, f'x[{x0:.1f},{x1:.1f}] y[{y0:.1f},{y1:.1f}]')
main()
