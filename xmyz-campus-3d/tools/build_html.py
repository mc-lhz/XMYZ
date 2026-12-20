#!/usr/bin/env python3
"""把 src/index.src.html + data/campus.json 合成单文件 index.html。
用法: python3 tools/build_html.py [地表贴图URL或相对路径，默认 assets/ground.jpg]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'src', 'index.src.html'), encoding='utf-8').read()
data = json.load(open(os.path.join(ROOT, 'data', 'campus.json'), encoding='utf-8'))
ground = sys.argv[1] if len(sys.argv) > 1 else 'assets/ground.jpg'
js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
assert '/*__DATA__*/null' in src and '__GROUND_URL__' in src
out = src.replace('/*__DATA__*/null', js).replace('__GROUND_URL__', ground)
dst = os.path.join(ROOT, 'index.html')
open(dst, 'w', encoding='utf-8').write(out)
print(dst, len(out) // 1024, 'KB')
