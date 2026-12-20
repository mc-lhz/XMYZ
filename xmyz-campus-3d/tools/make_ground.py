#!/usr/bin/env python3
"""把 ArcGIS 卫星拼接底图做轻度调色（提亮暗部、略增饱和），输出 assets/ground.jpg。
用法: python3 tools/make_ground.py
"""
import os
from PIL import Image, ImageEnhance, ImageStat
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = Image.open(os.path.join(ROOT, 'data', 'arcgis_z19.jpg')).convert('RGB')
im = ImageEnhance.Color(src).enhance(1.18)
im = ImageEnhance.Contrast(im).enhance(1.06)
im = ImageEnhance.Brightness(im).enhance(1.10)
lut = [min(255, int(255 * ((i / 255.0) ** 0.86) + 2)) for i in range(256)]
im = im.point(lut * 3)
out = os.path.join(ROOT, 'assets', 'ground.jpg')
im.save(out, quality=86, optimize=True, progressive=True)
st = ImageStat.Stat(im.resize((64, 64)))
print(out, im.size, os.path.getsize(out) // 1024, 'KB', 'mean', [round(v) for v in st.mean])
