#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Playwright 对 index.html 跑一轮自动化测试（无头 Chromium + 软件渲染 WebGL）。

用法:
    python3 tools/test_playwright.py                 # 自动起本地静态服务并测试 index.html
    python3 tools/test_playwright.py --url <地址>    # 测试指定页面（默认测本地文件）

输出:
    tests/report.json   每一项检查的结果与实测值
    tests/shots/*.png   关键画面截图（仅供排查，不是交付物）

说明:
    - 无头环境没有显卡，WebGL 走 SwiftShader 软件渲染，帧率很低，所以所有等待都按
      “条件成立”而不是固定时长来写；帧率数字只作参考，不代表真实设备。
    - three.js 走公共 CDN，测试里把 jsDelivr 的请求用本地缓存副本应答，避免网络抖动。
"""
import argparse, json, math, os, re, socket, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
from PIL import Image, ImageStat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME_BIN', '/usr/local/bin/chromium')
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl']
PORT = 8765
THREE_CACHE = '/tmp/three-0.160.0.module.min.js'
THREE_CDN = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/0.160.0/three.module.min.js'
SHOT_DIR = os.path.join(ROOT, 'tests', 'shots')
RESULTS = []


def check(name, ok, detail=''):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ''), flush=True)


# ------------------------------------------------------------------ 环境
def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(('127.0.0.1', port)) == 0


def ensure_server():
    if port_open(PORT):
        return None
    p = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        if port_open(PORT):
            return p
        time.sleep(0.2)
    p.kill()
    raise RuntimeError('本地静态服务未能启动')


def ensure_three():
    if not os.path.exists(THREE_CACHE):
        urllib.request.urlretrieve(THREE_CDN, THREE_CACHE)
    return THREE_CACHE


def parse_views():
    """从源码里取出预设视点，保证测试与页面同源。"""
    src = open(os.path.join(ROOT, 'src', 'index.src.html'), encoding='utf-8').read()
    m = re.search(r'const VIEWS = \[(.*?)\n\];', src, re.S)
    pat = r"\{\s*n:\s*'([^']+)',\s*p:\s*\[([^\]]+)\],\s*l:\s*\[([^\]]+)\]\s*\}"
    views = [{'n': n, 'p': [float(x) for x in p.split(',')], 'l': [float(x) for x in l.split(',')]}
             for n, p, l in re.findall(pat, m.group(1))]
    m2 = re.search(r"const PORTRAIT_BIRD = \{ p: \[([^\]]+)\], l: \[([^\]]+)\] \};", src)
    portrait = {'p': [float(x) for x in m2.group(1).split(',')], 'l': [float(x) for x in m2.group(2).split(',')]}
    built = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    assert len(re.findall(pat, built)) == len(views), 'index.html 与 src/index.src.html 的视点不一致，请先重新生成'
    return views, portrait


# ------------------------------------------------------------------ 页面辅助
def new_page(ctx, errors):
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(f'console.error: {m.text}') if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    return pg


def route_three(pg):
    path = ensure_three()
    pg.route('**/fastly.jsdelivr.net/npm/three@0.160.0/**', lambda r: r.fulfill(
        status=200, path=path, headers={'access-control-allow-origin': '*', 'content-type': 'text/javascript'}))


def wait_loaded(pg, errors=None, timeout=150000):
    try:
        pg.wait_for_function("document.querySelector('#loading').classList.contains('done')", timeout=timeout)
    except Exception:
        st = pg.evaluate("""() => { const i = document.querySelector('#groundImg'), e = document.querySelector('#err');
            return {done: document.querySelector('#loading').classList.contains('done'), err: e.hidden ? '' : e.textContent, hook: !!window.__xmyz,
                    img: [i.complete, i.naturalWidth], visibility: document.visibilityState, now: Math.round(performance.now())}; }""")
        print('加载超时诊断：', json.dumps(st, ensure_ascii=False), '；最近消息：', (errors or [])[-8:], flush=True)
        raise


def settle(pg, timeout=120000):
    pg.wait_for_function("window.__xmyz && !window.__xmyz.isFlying() && !window.__xmyz.isTouring()", timeout=timeout)


def frames(pg, n=3):
    pg.evaluate("""(n) => new Promise(res => { let k = n; const f = () => (--k <= 0 ? res(true) : requestAnimationFrame(f)); requestAnimationFrame(f); })""", n)


def cam_state(pg):
    return pg.evaluate("() => { const c = window.__xmyz.cam; return {x: c.pos.x, y: c.pos.y, z: c.pos.z, yaw: c.yaw, pitch: c.pitch}; }")


def forward(s):
    cp = math.cos(s['pitch'])
    return (-math.sin(s['yaw']) * cp, math.sin(s['pitch']), -math.cos(s['yaw']) * cp)


def move_vec(a, b):
    return (b['x'] - a['x'], b['y'] - a['y'], b['z'] - a['z'])


def dist(a, b):
    return math.sqrt(sum(c * c for c in move_vec(a, b)))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def rest(pg, tries=60):
    """等相机完全停稳（键盘松手后还有一段余速衰减）。"""
    prev = cam_state(pg)
    for _ in range(tries):
        frames(pg, 2)
        cur = cam_state(pg)
        if dist(prev, cur) < 1e-6 and abs(cur['yaw'] - prev['yaw']) < 1e-9 and abs(cur['pitch'] - prev['pitch']) < 1e-9:
            return
        prev = cur


def world(p):
    return (p[0], p[2], -p[1])


def angles(p, l):
    P, L = world(p), world(l)
    d = (L[0] - P[0], L[1] - P[1], L[2] - P[2])
    return math.atan2(-d[0], -d[2]), math.atan2(d[1], math.hypot(d[0], d[2]))


def shot_stats(path):
    im = Image.open(path).convert('RGB').resize((192, 120))
    lum = ImageStat.Stat(im.convert('L'))
    return {'mean': [round(v, 1) for v in ImageStat.Stat(im).mean], 'std': round(lum.stddev[0], 1), 'colors': len(im.getcolors(maxcolors=192 * 120) or [])}


def nonblank(st):
    return st['std'] > 12 and st['colors'] > 300


def clear_point(pg, cx, cy, w, h, span=0):
    """在 (cx, cy) 附近找一个落在画布上的点；span>0 时要求左右各 span 像素处也在画布上。"""
    return pg.evaluate("""([cx, cy, w, h, span]) => { const on = (x, y) => x > 8 && y > 8 && x < w - 8 && y < h - 8 && (document.elementFromPoint(x, y) || {}).id === 'gl';
        const ok = (x, y) => on(x, y) && (!span || (on(x - span, y) && on(x + span, y)));
        for (let r = 0; r < 300; r += 15) for (let a = 0; a < 6.28; a += 0.524) {
          const x = Math.round(cx + r * Math.cos(a)), y = Math.round(cy + r * Math.sin(a)); if (ok(x, y)) return [x, y]; } return null; }""",
                        [cx, cy, w, h, span])


def ray_dir(s, x, y, w, h):
    """屏幕像素 (x, y) 对应的视线方向（与 three.js 的 Raycaster.setFromCamera 一致）。"""
    f, yaw = forward(s), s['yaw']
    r = (math.cos(yaw), 0.0, -math.sin(yaw))
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    t = math.tan(math.radians(55 if w >= h else 68) / 2)
    nx, ny = (x / w) * 2 - 1, 1 - (y / h) * 2
    d = [f[i] + r[i] * nx * t * (w / h) + u[i] * ny * t for i in range(3)]
    l = math.sqrt(sum(c * c for c in d))
    return [c / l for c in d]


# ------------------------------------------------------------------ 桌面端
def desktop_tests(browser, base, views, data):
    ctx = browser.new_context(viewport={'width': 960, 'height': 600}, device_scale_factor=1)
    errors = []
    pg = new_page(ctx, errors)
    route_three(pg)
    t0 = time.time()
    pg.goto(base + '/index.html', wait_until='load', timeout=150000)
    wait_loaded(pg, errors)
    load_s = time.time() - t0
    check('页面加载完成（遮罩消失）', True, f'{load_s:.1f}s')
    check('加载阶段无脚本错误', not errors, '; '.join(errors)[:200])
    frames(pg, 3)

    info = pg.evaluate("""() => { const c = document.querySelector('#gl'); const i = document.querySelector('#groundImg');
        return {w: c.width, h: c.height, iw: innerWidth, ih: innerHeight, imgW: i.naturalWidth, imgH: i.naturalHeight, imgOk: i.complete && i.naturalWidth > 0,
                labels: document.querySelectorAll('.lb').length, chips: [...document.querySelectorAll('#views button')].map(b => b.textContent),
                title: document.querySelector('#title b').textContent}; }""")
    check('WebGL 画布尺寸与窗口一致', info['w'] == info['iw'] and info['h'] == info['ih'], f"{info['w']}×{info['h']}")
    check('地表卫星贴图已加载', info['imgOk'] and info['imgW'] == 3584, f"{info['imgW']}×{info['imgH']}")
    named = [b for b in data['buildings'] if b.get('name') and b['name'] != '穹顶']
    check('标注数量 = 有名建筑 + 4 个地点', info['labels'] == len(named) + 4, f"{info['labels']} 个（建筑 {len(named)}）")
    check('视点按钮齐全', info['chips'] == [v['n'] for v in views], '、'.join(info['chips']))
    check('页面标题', info['title'] == '厦门一中', info['title'])

    pg.screenshot(path=f'{SHOT_DIR}/desktop_bird.png')
    st = shot_stats(f'{SHOT_DIR}/desktop_bird.png')
    check('鸟瞰画面非空', nonblank(st), f"亮度标准差 {st['std']}，颜色数 {st['colors']}")
    s = cam_state(pg)
    check('初始机位为横屏鸟瞰', dist(s, dict(zip('xyz', world(views[0]['p'])))) < 0.5, f"({s['x']:.1f}, {s['y']:.1f}, {s['z']:.1f})")

    # 预设视点：逐个点击，飞行结束后核对机位与朝向
    bad = []
    for i, v in enumerate(views):
        pg.eval_on_selector_all('#views button', '(bs, i) => bs[i].click()', i)
        settle(pg)
        s = cam_state(pg)
        ey, ep = angles(v['p'], v['l'])
        d = dist(s, dict(zip('xyz', world(v['p']))))
        dy = abs(math.atan2(math.sin(s['yaw'] - ey), math.cos(s['yaw'] - ey)))
        on = pg.eval_on_selector_all('#views button', '(bs, i) => bs[i].classList.contains("on")', i)
        if d > 0.5 or dy > 0.01 or abs(s['pitch'] - ep) > 0.01 or not on:
            bad.append(f"{v['n']}(位置差 {d:.2f}m, 朝向差 {dy:.3f})")
        if i in (2, 5, 6, 8):
            pg.screenshot(path=f'{SHOT_DIR}/desktop_view{i}.png')
    check(f'{len(views)} 个预设视点飞行到位', not bad, '; '.join(bad) or '位置差 < 0.5m，朝向一致')

    # 回到教学区做交互测试
    pg.eval_on_selector_all('#views button', '(bs) => bs[2].click()')
    settle(pg)

    W, H = 960, 600
    s0 = cam_state(pg)
    pt = clear_point(pg, 480, 300, W, H)
    pg.mouse.move(pt[0], pt[1])
    pg.mouse.down()
    pg.mouse.move(pt[0] + 100, pt[1], steps=5)
    pg.mouse.move(pt[0] + 200, pt[1] + 40, steps=5)
    pg.mouse.up()
    frames(pg, 2)
    s1 = cam_state(pg)
    dyaw, dpitch = s1['yaw'] - s0['yaw'], s1['pitch'] - s0['pitch']
    check('左键拖动旋转视角', abs(dyaw - 200 * 0.0032) < 0.02 and abs(dpitch - 40 * 0.0032) < 0.02 and dist(s0, s1) < 0.01,
          f'偏航 {dyaw:+.3f}（期望 +0.640），俯仰 {dpitch:+.3f}（期望 +0.128）')

    s0 = cam_state(pg)
    f0 = forward(s0)
    pt = clear_point(pg, 480, 300, W, H)
    pg.mouse.move(pt[0], pt[1])
    pg.mouse.wheel(0, -300)
    frames(pg, 2)
    s1 = cam_state(pg)
    mv = move_vec(s0, s1)
    exp = 300 * 0.0016 * (s0['y'] + 30)
    check('滚轮沿视线前进', abs(dot(mv, f0) - exp) < exp * 0.05, f'前进 {dot(mv, f0):.1f}m（期望 {exp:.1f}m）')

    s0 = cam_state(pg)
    pt = clear_point(pg, 480, 300, W, H)
    pg.mouse.move(pt[0], pt[1])
    pg.mouse.down(button='right')
    pg.mouse.move(pt[0] + 100, pt[1], steps=5)
    pg.mouse.up(button='right')
    frames(pg, 2)
    s1 = cam_state(pg)
    check('右键拖动平移（不改变朝向）', dist(s0, s1) > 3 and abs(s1['yaw'] - s0['yaw']) < 1e-6 and abs(s1['pitch'] - s0['pitch']) < 1e-6,
          f'平移 {dist(s0, s1):.1f}m')

    s0 = cam_state(pg)
    f0 = forward(s0)
    pg.keyboard.down('KeyW')
    frames(pg, 6)
    pg.keyboard.up('KeyW')
    frames(pg, 2)
    s1 = cam_state(pg)
    check('键盘 W 前进', dot(move_vec(s0, s1), f0) > 3, f"前进 {dot(move_vec(s0, s1), f0):.1f}m")
    s0 = cam_state(pg)
    pg.keyboard.down('KeyE')
    frames(pg, 4)
    pg.keyboard.up('KeyE')
    frames(pg, 2)
    s1 = cam_state(pg)
    check('键盘 E 上升', s1['y'] - s0['y'] > 1, f"升高 {s1['y'] - s0['y']:.1f}m")

    # 双击飞往：同一像素的视线落点应保持一致，机位落在目标后方 70m、上方 46m
    rest(pg)
    s0 = cam_state(pg)
    pt = clear_point(pg, 480, 300, W, H)
    d0 = ray_dir(s0, pt[0], pt[1], W, H)
    t = (0 - s0['y']) / d0[1]   # 页面取视线与地面的交点，再把目标高度抬到 4m
    T = (s0['x'] + d0[0] * t, 4, s0['z'] + d0[2] * t)
    pg.mouse.dblclick(pt[0], pt[1])
    flying = pg.evaluate('() => window.__xmyz.isFlying()')
    settle(pg)
    s1 = cam_state(pg)
    f1 = forward(s1)
    t1 = (4 - s1['y']) / f1[1]
    T1 = (s1['x'] + f1[0] * t1, 4, s1['z'] + f1[2] * t1)
    e = math.dist(T, T1)
    d = math.dist(T1, (s1['x'], s1['y'], s1['z']))
    check('双击地面飞往该处', flying and e < 1.0 and abs(d - math.hypot(70, 46)) < 1.0, f'落点偏差 {e:.2f}m，距离 {d:.1f}m（期望 83.8m）')

    # 标注开关
    pg.click('#btnLabel')
    off = pg.evaluate("() => document.querySelector('#labels').classList.contains('off') && getComputedStyle(document.querySelector('.lb')).display === 'none'")
    pg.click('#btnLabel')
    on = pg.evaluate("() => !document.querySelector('#labels').classList.contains('off') && getComputedStyle(document.querySelector('.lb')).display !== 'none'")
    check('标注开关', off and on, '关闭后隐藏，再点恢复')

    # 时段切换：固定一个能看到大片天空的低机位，并做一次“同档位不变化”的对照
    pg.evaluate("() => { const c = window.__xmyz.cam; c.pos.set(60, 40, 330); c.yaw = 0; c.pitch = -0.08; }")
    frames(pg, 3)

    def snap_time(tag):
        for _ in range(4):
            if pg.eval_on_selector('#btnTime', 'e => e.textContent') == tag:
                break
            pg.click('#btnTime')
            frames(pg, 18)
        else:
            check('时段按钮文字', False, f'切不到 {tag}')
        pg.screenshot(path=f'{SHOT_DIR}/desktop_time_{tag}.png')
        return shot_stats(f'{SHOT_DIR}/desktop_time_{tag}.png')['mean']

    m1, m2, m3, m4 = snap_time('上午'), snap_time('正午'), snap_time('傍晚'), snap_time('上午')
    warm = lambda m: m[0] - m[2]
    lum = lambda m: 0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]
    check('时段切换改变画面', warm(m3) > warm(m1) + 8 and lum(m2) > lum(m3) + 5 and max(abs(a - b) for a, b in zip(m1, m4)) < 1.5,
          f"上午 {m1}，正午 {m2}，傍晚 {m3}，回到上午 {m4}")

    # 自动漫游
    pg.click('#btnTour')
    touring = pg.evaluate('() => window.__xmyz.isTouring()')
    txt = pg.eval_on_selector('#btnTour', 'e => e.textContent')
    s0 = cam_state(pg)
    frames(pg, 8)
    s1 = cam_state(pg)
    pg.click('#btnTour')
    stopped = not pg.evaluate('() => window.__xmyz.isTouring()')
    check('自动漫游开始/停止', touring and txt == '停止' and dist(s0, s1) > 1 and stopped, f'8 帧内移动 {dist(s0, s1):.1f}m')

    # 点击楼名标注飞往该楼
    pg.eval_on_selector_all('#views button', '(bs) => bs[2].click()')
    settle(pg)
    vis = pg.evaluate("""() => [...document.querySelectorAll('.lb')].filter(e => e.style.opacity === '1' && e.style.pointerEvents === 'auto')
        .map(e => { const r = e.getBoundingClientRect(); return {t: e.textContent, x: r.x + r.width / 2, y: r.y + r.height / 2}; })""")
    by_name = {b['name']: b for b in named}
    target = next((v for v in vis if v['t'] in by_name and 80 < v['x'] < 880 and 80 < v['y'] < 500), None)
    if not target:
        check('点击楼名标注飞往该楼', False, f'当前视点没有可点的楼名标注：{[v["t"] for v in vis]}')
    else:
        b = by_name[target['t']]
        cx = sum(p[0] for p in b['poly']) / len(b['poly'])
        cy = sum(p[1] for p in b['poly']) / len(b['poly'])
        top = b['h'] + 3
        pg.mouse.click(target['x'], target['y'])
        flying = pg.evaluate('() => window.__xmyz.isFlying()')
        settle(pg)
        s = cam_state(pg)
        d = dist(s, {'x': cx + 46, 'y': top + 34, 'z': -(cy - 62)})
        check('点击楼名标注飞往该楼', flying and d < 0.5, f"{target['t']}：到位偏差 {d:.2f}m")

    # 帮助面板 / 指北针 / 窗口缩放
    pg.click('#btnHelp')
    shown = pg.evaluate("() => !document.querySelector('#help').hidden")
    pg.keyboard.press('Escape')
    hidden = pg.evaluate("() => document.querySelector('#help').hidden")
    check('帮助面板打开与关闭', shown and hidden)
    pg.click('#compass')
    settle(pg)
    s = cam_state(pg)
    check('指北针回到鸟瞰', dist(s, dict(zip('xyz', world(views[0]['p'])))) < 0.5)
    pg.set_viewport_size({'width': 700, 'height': 500})
    frames(pg, 3)
    sz = pg.evaluate("() => { const c = document.querySelector('#gl'), r = c.getBoundingClientRect(); return {w: c.width, h: c.height, cw: r.width, ch: r.height, iw: innerWidth, ih: innerHeight}; }")
    check('窗口缩放后画布跟随', sz['cw'] == 700 and sz['ch'] == 500 and abs(sz['w'] / sz['h'] - 700 / 500) < 0.01, f"画布 {sz['w']}×{sz['h']}")

    fps = pg.evaluate("() => new Promise(res => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 > 3000) res(n / 3); else requestAnimationFrame(f); }; requestAnimationFrame(f); })")
    check('全程无脚本错误（桌面端）', not errors, '; '.join(errors)[:300] or f'软件渲染帧率约 {fps:.1f} fps（仅供参考）')
    ctx.close()


# ------------------------------------------------------------------ 手机竖屏
def mobile_tests(browser, base, portrait):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    errors = []
    pg = new_page(ctx, errors)
    route_three(pg)
    pg.goto(base + '/index.html', wait_until='load', timeout=150000)
    wait_loaded(pg, errors)
    frames(pg, 3)
    s = cam_state(pg)
    check('竖屏初始机位', dist(s, dict(zip('xyz', world(portrait['p'])))) < 0.5, f"({s['x']:.1f}, {s['y']:.1f}, {s['z']:.1f})")
    lay = pg.evaluate("""() => { const t = document.querySelector('#tools').getBoundingClientRect(), ti = document.querySelector('#title').getBoundingClientRect(),
        v = document.querySelector('#views'); return {tr: t.right, tl: ti.left, sw: document.documentElement.scrollWidth, iw: innerWidth, vs: v.scrollWidth, vc: v.clientWidth,
        hint: document.querySelector('#hint').textContent}; }""")
    check('竖屏布局不溢出', lay['tr'] <= lay['iw'] and lay['tl'] >= 0 and lay['sw'] <= lay['iw'] and lay['vs'] > lay['vc'],
          f"工具栏右缘 {lay['tr']:.0f}px，视点栏可横向滚动 {lay['vs']}px > {lay['vc']}px")
    check('触屏提示文案', '单指' in lay['hint'] and '双指' in lay['hint'], lay['hint'])
    pg.screenshot(path=f'{SHOT_DIR}/mobile_bird.png')
    check('竖屏画面非空', nonblank(shot_stats(f'{SHOT_DIR}/mobile_bird.png')))

    cdp = ctx.new_cdp_session(pg)

    def touch(kind, pts):
        cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})

    s0 = cam_state(pg)
    pt = clear_point(pg, 195, 420, 390, 844)
    touch('touchStart', [pt])
    for k in range(1, 6):
        touch('touchMove', [(pt[0] + 30 * k, pt[1] + 10 * k)])
    touch('touchEnd', [])
    frames(pg, 2)
    s1 = cam_state(pg)
    dyaw, dpitch = s1['yaw'] - s0['yaw'], s1['pitch'] - s0['pitch']
    check('单指滑动旋转', abs(dyaw - 150 * 0.0032) < 0.02 and abs(dpitch - 50 * 0.0032) < 0.02 and dist(s0, s1) < 0.01,
          f'偏航 {dyaw:+.3f}（期望 +0.480），俯仰 {dpitch:+.3f}（期望 +0.160）')

    s0 = cam_state(pg)
    f0 = forward(s0)
    pt = clear_point(pg, 195, 420, 390, 844, span=45)
    touch('touchStart', [(pt[0] - 45, pt[1]), (pt[0] + 45, pt[1])])
    for k in range(1, 7):
        touch('touchMove', [(pt[0] - 45 - 8 * k, pt[1]), (pt[0] + 45 + 8 * k, pt[1])])
    touch('touchEnd', [])
    frames(pg, 2)
    s1 = cam_state(pg)
    d = dot(move_vec(s0, s1), f0)
    check('双指张开沿视线前进', 100 < d < 320 and abs(s1['yaw'] - s0['yaw']) < 0.01, f'前进 {d:.1f}m，朝向不变')

    pg.tap('#btnHelp')
    shown = pg.evaluate("() => !document.querySelector('#help').hidden")
    pg.tap('#btnClose')
    hidden = pg.evaluate("() => document.querySelector('#help').hidden")
    check('触屏打开/关闭帮助', shown and hidden)
    pg.tap('#btnTour')
    touring = pg.evaluate('() => window.__xmyz.isTouring()')
    pg.tap('#btnTour')
    check('触屏启动/停止漫游', touring and not pg.evaluate('() => window.__xmyz.isTouring()'))
    check('全程无脚本错误（手机端）', not errors, '; '.join(errors)[:300])
    ctx.close()


# ------------------------------------------------------------------ 兜底与本地文件
def fallback_tests(browser, base):
    ctx = browser.new_context(viewport={'width': 960, 'height': 600}, device_scale_factor=1)
    errors = []
    pg = new_page(ctx, errors)
    route_three(pg)
    pg.route('**/all_by_mount_point/**', lambda r: r.abort())
    pg.goto(base + '/index.html', wait_until='load', timeout=150000)
    wait_loaded(pg, errors)
    frames(pg, 3)
    imgw = pg.evaluate("() => document.querySelector('#groundImg').naturalWidth")
    pg.screenshot(path=f'{SHOT_DIR}/fallback_ground.png')
    st = shot_stats(f'{SHOT_DIR}/fallback_ground.png')
    check('贴图失效时退回程序化地表', imgw == 0 and nonblank(st) and not [e for e in errors if 'ERR_FAILED' not in e],
          f"贴图宽 {imgw}，亮度标准差 {st['std']}，颜色数 {st['colors']}")
    ctx.close()

    ctx = browser.new_context(viewport={'width': 960, 'height': 600}, device_scale_factor=1)
    errors = []
    pg = new_page(ctx, errors)
    route_three(pg)
    pg.goto('file://' + os.path.join(ROOT, 'index.html'), wait_until='load', timeout=150000)
    wait_loaded(pg, errors)
    frames(pg, 3)
    imgw = pg.evaluate("() => document.querySelector('#groundImg').naturalWidth")
    check('直接双击打开本地文件可用', imgw == 3584 and not errors, f"贴图宽 {imgw}；" + ('; '.join(errors)[:200] or '无错误'))
    ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', help='测试指定地址；默认起本地服务测 index.html')
    ap.add_argument('--only', choices=['desktop', 'mobile', 'fallback'], help='只跑其中一组')
    args = ap.parse_args()
    os.makedirs(SHOT_DIR, exist_ok=True)
    views, portrait = parse_views()
    data = json.load(open(os.path.join(ROOT, 'data', 'campus.json'), encoding='utf-8'))
    server = None
    base = args.url
    if not base:
        server = ensure_server()
        base = f'http://127.0.0.1:{PORT}'
    t0 = time.time()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME, headless=True, args=ARGS)
            try:
                if args.only in (None, 'desktop'):
                    desktop_tests(browser, base, views, data)
                if args.only in (None, 'mobile'):
                    mobile_tests(browser, base, portrait)
                if args.only in (None, 'fallback'):
                    fallback_tests(browser, base)
            finally:
                browser.close()
    finally:
        if server:
            server.terminate()
    ok = sum(r['ok'] for r in RESULTS)
    report = {'url': base, 'passed': ok, 'failed': len(RESULTS) - ok, 'seconds': round(time.time() - t0, 1), 'results': RESULTS}
    with open(os.path.join(ROOT, 'tests', 'report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n共 {len(RESULTS)} 项：通过 {ok}，失败 {len(RESULTS) - ok}，用时 {report['seconds']}s")
    sys.exit(1 if report['failed'] else 0)


if __name__ == '__main__':
    main()
