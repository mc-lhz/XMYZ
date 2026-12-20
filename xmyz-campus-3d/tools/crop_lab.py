"""裁剪高德标注底图并叠加米制网格。用法: crop_lab.py out.jpg cx cy size_px [scale] [grid_m]"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'ref', 'amap_lab19.png')
META = json.load(open(SRC.replace('.png', '.meta.json')))
OX, OY = META['origin_px']; MPP = META['mpp']
def font(sz):
    p = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    return ImageFont.truetype(p, sz) if os.path.exists(p) else ImageFont.load_default()
def main():
    out, cx, cy, size = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
    scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
    grid = float(sys.argv[6]) if len(sys.argv) > 6 else 20.0
    im = Image.open(SRC).convert('RGB')
    px, py = OX + cx / MPP, OY - cy / MPP; half = size / 2 / scale
    box = (int(px - half), int(py - half), int(px + half), int(py + half))
    im = im.crop(box).resize((size, size), Image.LANCZOS)
    dr = ImageDraw.Draw(im, 'RGBA'); f = font(11)
    def P(x, y): return ((OX + x / MPP) - box[0]) * scale, ((OY - y / MPP) - box[1]) * scale
    mpp = MPP / scale; major = grid * 5
    x = int((cx - half * mpp) // grid) * grid
    while x <= cx + half * mpp:
        a = P(x, cy); mj = abs(x % major) < 1e-6
        dr.line([(a[0], 0), (a[0], size)], fill=(255, 0, 0, 170) if mj else (0, 0, 255, 70), width=1)
        if mj: dr.text((a[0] + 2, 1), f'x{int(x)}', fill=(255, 0, 0, 255), font=f)
        x += grid
    y = int((cy - half * mpp) // grid) * grid
    while y <= cy + half * mpp:
        a = P(cx, y); mj = abs(y % major) < 1e-6
        dr.line([(0, a[1]), (size, a[1])], fill=(255, 0, 0, 170) if mj else (0, 0, 255, 70), width=1)
        if mj: dr.text((2, a[1] + 1), f'y{int(y)}', fill=(255, 0, 0, 255), font=f)
        y += grid
    dr.text((size - 150, size - 16), f'c=({cx:.0f},{cy:.0f}) {mpp:.3f}m/px', fill=(0, 120, 0, 255), font=f)
    im.save(out, quality=92); print(out, im.size, 'box', box)
main()
