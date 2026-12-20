"""地理工具：GCJ-02 偏移、Web Mercator 瓦片换算（纯标准算法，自行实现）。"""
import math

R = 6378137.0
EE = 0.00669342162296594323

def _tlat(x, y):
    r = -100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*math.sqrt(abs(x))
    r += (20.0*math.sin(6.0*x*math.pi) + 20.0*math.sin(2.0*x*math.pi))*2.0/3.0
    r += (20.0*math.sin(y*math.pi) + 40.0*math.sin(y/3.0*math.pi))*2.0/3.0
    r += (160.0*math.sin(y/12.0*math.pi) + 320*math.sin(y*math.pi/30.0))*2.0/3.0
    return r

def _tLon(x, y):
    r = 300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*math.sqrt(abs(x))
    r += (20.0*math.sin(6.0*x*math.pi) + 20.0*math.sin(2.0*x*math.pi))*2.0/3.0
    r += (20.0*math.sin(x*math.pi) + 40.0*math.sin(x/3.0*math.pi))*2.0/3.0
    r += (150.0*math.sin(x/12.0*math.pi) + 300.0*math.sin(x/30.0*math.pi))*2.0/3.0
    return r

def wgs2gcj(lat, lon):
    dlat = _tlat(lon - 105.0, lat - 35.0)
    dlon = _tLon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = math.sin(radlat)
    magic = 1 - EE * magic * magic
    sq = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((R * (1 - EE)) / (magic * sq) * math.pi)
    dlon = (dlon * 180.0) / (R / sq * math.cos(radlat) * math.pi)
    return lat + dlat, lon + dlon

def gcj2wgs(lat, lon):
    # 迭代反解
    wlat, wlon = lat, lon
    for _ in range(6):
        glat, glon = wgs2gcj(wlat, wlon)
        wlat += lat - glat
        wlon += lon - glon
    return wlat, wlon

def lon2x(lon, z): return (lon + 180.0) / 360.0 * (1 << z)
def lat2y(lat, z):
    s = math.sin(lat * math.pi / 180.0)
    return (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * (1 << z)
def x2lon(x, z): return x / (1 << z) * 360.0 - 180.0
def y2lat(y, z):
    n = math.pi - 2 * math.pi * y / (1 << z)
    return math.degrees(math.atan(0.5 * (math.exp(n) - math.exp(-n))))
def mpp(lat, z): return math.cos(lat*math.pi/180.0) * 2 * math.pi * R / (256 * (1 << z))

if __name__ == "__main__":
    lat, lon = 24.4611, 118.0934
    g = wgs2gcj(lat, lon)
    print("gcj", g, "back", gcj2wgs(*g))
    for z in (17, 18, 19, 20):
        print(z, "mpp", round(mpp(lat, z), 4), "tile", int(lon2x(g[1], z)), int(lat2y(g[0], z)))
