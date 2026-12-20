"""在底图上叠加 OSM 要素与米制网格，输出预览图。用法: overlay.py out.jpg [scale] [cx cy half]"""
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from proj import *
def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'):
        if os.path.exists(p):
            try: return ImageFont.truetype(p, sz)
            except Exception: pass
    return ImageFont.load_default()
def main():
    out = sys.argv[1]; scale = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    im = Image.open(os.path.join(ROOT, 'data', 'arcgis_z19.jpg')).convert('RGB')
    if len(sys.argv) > 5:
        cx, cy, half = map(float, sys.argv[3:6])
        x0, y0 = ll2px(*m2ll(cx - half, cy + half)); x1, y1 = ll2px(*m2ll(cx + half, cy - half))
        im = im.crop((int(x0), int(y0), int(x1), int(y1)))
    im = im.resize((int(im.width*scale), int(im.height*scale)), Image.LANCZOS)
    dr = ImageDraw.Draw(im, 'RGBA')
    d = json.load(open(os.path.join(ROOT, 'data', 'osm_bbox.json')))
    def P(x, y):
        px, py = ll2px(*m2ll(x, y)); return px*scale, py*scale
    for e in d['elements']:
        t = e.get('tags', {}); g = e.get('geometry')
        if not g: continue
        pts = [ll2m(p['lat'], p['lon']) for p in g]
        if t.get('amenity') == 'school':
            dr.line([P(*p) for p in pts], fill=(255, 60, 60, 255), width=3)
        elif t.get('leisure') in ('pitch', 'swimming_pool'):
            dr.line([P(*p) for p in pts], fill=(60, 200, 255, 255), width=2)
        elif t.get('highway'):
            dr.line([P(*p) for p in pts], fill=(255, 230, 80, 160), width=1)
        elif t.get('building'):
            dr.line([P(*p) for p in pts], fill=(255, 0, 255, 255), width=2)
    # 米制网格
    step = 100 if scale < 0.8 else 20
    f = font(13)
    for gx in range(-600, 601, step):
        a = P(gx, -600); b = P(gx, 600)
        dr.line([a, b], fill=(255, 255, 255, 70), width=1)
        dr.text((a[0]+2, 2), f'{gx}', fill=(255, 255, 0, 255), font=f)
    for gy in range(-600, 601, step):
        a = P(-600, gy); b = P(600, gy)
        dr.line([a, b], fill=(255, 255, 255, 70), width=1)
        dr.text((2, a[1]+2), f'{gy}', fill=(255, 255, 0, 255), font=f)
    im.save(out, quality=90); print(out, im.size)
main()
