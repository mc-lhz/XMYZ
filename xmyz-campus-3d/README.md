# 厦门一中思明校区 · 校园三维漫游

福建省厦门第一中学思明校区（文园路 75 号，含初中部）的自由视角三维校园。浏览器打开 `index.html` 即可浏览，只有浏览，没有人物和玩法。

- 场景全部由代码程序化生成，只依赖 three.js 核心库（r160，公共 CDN）。
- 鼠标 / 键盘 / 触屏自由飞行，9 个预设视点，12 个楼名与 4 个地点标注，三时段光照，自动漫游。
- 单文件页面：`index.html` 内联了样式、脚本和场景数据。

## 目录

| 路径 | 内容 |
|---|---|
| `index.html` | 最终单文件页面 |
| `src/index.src.html` | 页面源码模板（数据与地表贴图地址为占位符） |
| `data/campus.json` | 场景数据：建筑轮廓、道路、运动场、树木 |
| `data/osm_bbox.json` | 开放街图提取的周边建筑、道路与校界 |
| `assets/ground.jpg` | 调色后的地表卫星贴图（3584×2816） |
| `tools/build_html.py` | 把源码与数据合成 `index.html` |
| `tools/test_playwright.py` | Playwright 自动化测试（35 项） |
| `tests/report.json` | 最近一次测试结果 |
| `tools/` 其余脚本 | 坐标换算、影像获取、判读叠加、数据汇总 |

## 重新生成页面

```bash
python3 tools/build_html.py              # 地表贴图用 assets/ground.jpg
python3 tools/build_html.py <贴图地址>     # 地表贴图用托管地址
```

仓库里的 `index.html` 用的是托管地址，直接双击打开也能显示地表；改用 `assets/ground.jpg` 时需要通过 http 访问（例如在目录里运行 `python3 -m http.server`），否则浏览器会按跨域拦截，退回程序化地表。

`data/campus.json` 由 `tools/build_data.py` 汇总生成，`assets/ground.jpg` 由 `tools/make_ground.py` 生成；这两个脚本需要原始卫星影像拼接图 `data/arcgis_z19.jpg`，该文件没有随仓库上传，可用 `tools/fetch_imagery.py` 重新获取。

## 测试

```bash
python3 tools/test_playwright.py            # 需要 Python Playwright 与 Chromium
python3 tools/test_playwright.py --only desktop   # 只跑桌面端：desktop / mobile / fallback
```

覆盖加载、9 个视点、鼠标 / 键盘 / 滚轮 / 双击、标注、时段、漫游、楼名点击、手机竖屏的单指与双指手势、贴图失效兜底。结果写入 `tests/report.json`，截图在 `tests/shots/`（已忽略）。

## 操作

| 操作 | 桌面 | 触屏 |
|---|---|---|
| 旋转 | 左键拖动 | 单指滑动 |
| 前进 / 后退 | 滚轮，或 W / S | 双指张开 / 捏合 |
| 平移 | 右键拖动，或 A / D | 双指拖动 |
| 升降 | E / Q | — |
| 飞往某处 | 双击地面，或点楼名标注 | 点楼名标注 |
| 加速 | 按住 Shift | — |

## 数据来源与说明

- 建筑轮廓为卫星影像（ArcGIS World Imagery，z19）人工判读描摹，楼高为估值；部分楼名与体块用途未确认，东北侧地块在影像中处于施工期。
- 周边建筑、道路与校界来自开放街图：© OpenStreetMap contributors，ODbL 许可。
- 原始卫星影像拼接图、判读裁剪图与参考照片没有随仓库上传。
- 仅供参考，不作测绘依据。
