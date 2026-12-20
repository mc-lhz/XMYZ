"""裁剪底图并叠加米制网格（1:1 便于读坐标）。用法: crop.py out.jpg cx cy size_px [scale] [grid_m] [polys.json]"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj import *
SRC = os.path.join(ROOT, 'data', 'arcgis_z19.jpg')
def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()
def main():
    out, cx, cy, size = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
    scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
    grid = float(sys.argv[6]) if len(sys.argv) > 6 else 20.0
    polys = sys.argv[7] if len(sys.argv) > 7 else None
    im = Image.open(SRC).convert('RGB')
    px, py = m2px(cx, cy); half = size / 2 / scale
    box = (int(px - half), int(py - half), int(px + half), int(py + half))
    im = im.crop(box).resize((size, size), Image.LANCZOS)
    dr = ImageDraw.Draw(im, 'RGBA'); f = font(11)
    def P(x, y):
        qx, qy = m2px(x, y); return (qx - box[0]) * scale, (qy - box[1]) * scale
    if polys and os.path.exists(polys):
        for pl in json.load(open(polys)):
            pts = [P(*p) for p in pl['pts']]
            dr.line(pts + [pts[0]], fill=(255, 40, 220, 255), width=2)
            if pl.get('name'):
                dr.text((pts[0][0] + 3, pts[0][1] + 3), pl['name'], fill=(255, 255, 0, 255), font=f)
    mpp = mpp_local() / scale
    gx0 = int((cx - half * mpp) // grid) * grid; gx1 = cx + half * mpp
    gy0 = int((cy - half * mpp) // grid) * grid; gy1 = cy + half * mpp
    g = grid; major = grid * 5
    x = gx0
    while x <= gx1:
        a = P(x, cy); col = (255, 255, 0, 150) if abs(x % major) < 1e-6 else (255, 255, 255, 80)
        dr.line([(a[0], 0), (a[0], size)], fill=col, width=1)
        dr.text((a[0] + 2, 1), f'{int(x)}', fill=(255, 255, 0, 255) if abs(x % major) < 1e-6 else (255, 255, 255, 230), font=f)
        dr.text((a[0] + 2, size - 14), f'{int(x)}', fill=(255, 255, 0, 255) if abs(x % major) < 1e-6 else (255, 255, 255, 230), font=f)
        x += g
    y = gy0
    while y <= gy1:
        a = P(cx, y); col = (255, 255, 0, 150) if abs(y % major) < 1e-6 else (255, 255, 255, 80)
        dr.line([(0, a[1]), (size, a[1])], fill=col, width=1)
        dr.text((2, a[1] + 1), f'{int(y)}', fill=(255, 255, 0, 255) if abs(y % major) < 1e-6 else (255, 255, 255, 230), font=f)
        dr.text((size - 26, a[1] + 1), f'{int(y)}', fill=(255, 255, 0, 255) if abs(y % major) < 1e-6 else (255, 255, 255, 230), font=f)
        y += g
    dr.text((size - 150, size - 16), f'c=({cx:.0f},{cy:.0f}) {mpp:.3f}m/px', fill=(0, 255, 255, 255), font=f)
    im.save(out, quality=92); print(out, im.size, 'box', box)
main()
