#!/usr/bin/env python3
"""下载 Web Mercator 卫星瓦片并拼接成带地理参考的底图。
用法: fetch_imagery.py <south> <west> <north> <east> <zoom> <out_prefix> [provider]
provider: arcgis(默认, WGS-84) | amap(GCJ-02)
输出: <out_prefix>.jpg  <out_prefix>.meta.json
"""
import sys, os, io, json, math, time
import concurrent.futures as cf
import requests
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import lon2x, lat2y, x2lon, y2lat, wgs2gcj, gcj2wgs, mpp

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'}
S = requests.Session(); S.headers.update(UA)

def tile_url(provider, z, x, y):
    if provider == 'amap':
        return f'https://webst0{(x+y)%4+1}.is.autonavi.com/appmaptile?style=6&x={x}&y={y}&z={z}', {'Referer': 'https://ditu.amap.com/'}
    return f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {}

def get_tile(provider, z, x, y, cache):
    p = os.path.join(cache, f'{provider}_{z}_{x}_{y}.jpg')
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return Image.open(p).convert('RGB')
    for attempt in range(5):
        try:
            u, h = tile_url(provider, z, x, y)
            r = S.get(u, headers=h, timeout=30)
            im = Image.open(io.BytesIO(r.content)).convert('RGB')
            if im.size != (256, 256): raise ValueError('bad size')
            im.save(p, quality=95)
            return im
        except Exception as e:
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f'tile failed {provider} {z}/{x}/{y}')

def main():
    s, w, n, e = map(float, sys.argv[1:5]); z = int(sys.argv[5]); out = sys.argv[6]
    provider = sys.argv[7] if len(sys.argv) > 7 else 'arcgis'
    if provider == 'amap':
        s, w = wgs2gcj(s, w); n, e = wgs2gcj(n, e)
    x0, x1 = math.floor(lon2x(w, z)), math.floor(lon2x(e, z))
    y0, y1 = math.floor(lat2y(n, z)), math.floor(lat2y(s, z))
    nx, ny = x1 - x0 + 1, y1 - y0 + 1
    cache = os.path.join(os.path.dirname(out) or '.', 'tilecache'); os.makedirs(cache, exist_ok=True)
    print(f'{provider} z{z}: tiles x[{x0}..{x1}] y[{y0}..{y1}] = {nx}x{ny}')
    mos = Image.new('RGB', (nx*256, ny*256))
    with cf.ThreadPoolExecutor(8) as ex:
        futs = {(dx, dy): ex.submit(get_tile, provider, z, x0+dx, y0+dy, cache) for dx in range(nx) for dy in range(ny)}
        for (dx, dy), f in futs.items():
            mos.paste(f.result(), (dx*256, dy*256))
    # 地理参考（该 provider 的坐标系）
    bounds = dict(north=y2lat(y0, z), south=y2lat(y1+1, z), west=x2lon(x0, z), east=x2lon(x1+1, z))
    if provider == 'amap':
        bn, bw = gcj2wgs(bounds['north'], bounds['west']); bs, be = gcj2wgs(bounds['south'], bounds['east'])
        wgs = dict(north=bn, south=bs, west=bw, east=be)
    else:
        wgs = bounds
    mos.save(out + '.jpg', quality=92)
    meta = dict(provider=provider, zoom=z, size=[mos.width, mos.height], bounds=bounds, bounds_wgs84=wgs,
                mpp=mpp((bounds['north']+bounds['south'])/2, z))
    json.dump(meta, open(out + '.meta.json', 'w'), indent=1)
    print('saved', out + '.jpg', mos.size, 'mpp', round(meta['mpp'], 4))

if __name__ == '__main__':
    main()
