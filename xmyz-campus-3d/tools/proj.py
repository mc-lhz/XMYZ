"""投影工具：WGS-84 经纬度 <-> 底图像素 <-> 本地米制坐标（+X 东, +Y 北）。"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
META = json.load(open(os.path.join(ROOT, 'data', 'arcgis_z19.meta.json')))
B = META['bounds']; W, H = META['size']
LAT0 = 24.4611; LON0 = 118.0934          # 本地坐标原点（校区中心附近）
M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0 * math.cos(math.radians(LAT0))

def ll2px(lat, lon):
    x = (lon - B['west']) / (B['east'] - B['west']) * W
    y = (B['north'] - lat) / (B['north'] - B['south']) * H
    return x, y

def px2ll(x, y):
    lon = B['west'] + x / W * (B['east'] - B['west'])
    lat = B['north'] - y / H * (B['north'] - B['south'])
    return lat, lon

def ll2m(lat, lon):
    return (lon - LON0) * M_PER_DEG_LON, (lat - LAT0) * M_PER_DEG_LAT

def m2ll(x, y):
    return LAT0 + y / M_PER_DEG_LAT, LON0 + x / M_PER_DEG_LON

def px2m(px, py):
    return ll2m(*px2ll(px, py))

def m2px(x, y):
    return ll2px(*m2ll(x, y))

def mpp_local():
    return META['mpp']
