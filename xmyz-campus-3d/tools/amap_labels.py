#!/usr/bin/env python3
"""下载高德标准地图瓦片（GCJ-02 索引）并拼接，输出以 WGS-84 本地米制坐标为参考的底图。
用法: amap_labels.py <zoom> <out_prefix> [style=7]
"""
import sys, os, io, json, math, time
import concurrent.futures as cf
import requests
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import lon2x, lat2y, wgs2gcj, mpp
from proj import LAT0, LON0, M_PER_DEG_LAT, M_PER_DEG_LON
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36', 'Referer': 'https://ditu.amap.com/'}
S = requests.Session(); S.headers.update(UA)
def get(z, x, y, style, cache):
    p = os.path.join(cache, f'amap{style}_{z}_{x}_{y}.png')
    if os.path.exists(p) and os.path.getsize(p) > 500:
        return Image.open(p).convert('RGB')
    for a in range(5):
        try:
            u = f'https://webst0{(x+y)%4+1}.is.autonavi.com/appmaptile?style={style}&x={x}&y={y}&z={z}'
            r = S.get(u, timeout=30)
            im = Image.open(io.BytesIO(r.content)).convert('RGB')
            if im.size != (256, 256): raise ValueError('size')
            im.save(p); return im
        except Exception:
            time.sleep(1.5*(a+1))
    raise RuntimeError(f'fail {z}/{x}/{y}')
def main():
    z = int(sys.argv[1]); out = sys.argv[2]; style = sys.argv[3] if len(sys.argv) > 3 else '7'
    glat, glon = wgs2gcj(LAT0, LON0)
    X0, Y0 = lon2x(glon, z), lat2y(glat, z)             # 原点在瓦片坐标中的位置
    cx, cy = math.floor(X0), math.floor(Y0)
    half = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    nx = ny = 2*half + 1
    cache = os.path.join(os.path.dirname(out) or '.', 'tilecache'); os.makedirs(cache, exist_ok=True)
    mos = Image.new('RGB', (nx*256, ny*256), (255, 0, 255))
    with cf.ThreadPoolExecutor(6) as ex:
        futs = {(dx, dy): ex.submit(get, z, cx+dx, cy+dy, style, cache) for dx in range(-half, half+1) for dy in range(-half, half+1)}
        for (dx, dy), f in futs.items():
            try: mos.paste(f.result(), ((dx+half)*256, (dy+half)*256))
            except Exception as e: print('skip', dx, dy, e)
    mos.save(out + '.png')
    meta = dict(zoom=z, style=style, size=[mos.width, mos.height], mpp=mpp(LAT0, z),
                origin_px=[(X0 - (cx-half))*256, (Y0 - (cy-half))*256])
    json.dump(meta, open(out + '.meta.json', 'w'))
    print('saved', out + '.png', mos.size, meta)
main()
